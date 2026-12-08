// A loopback UDP port that passes a profile's WebRTC and HTTP/3 datagrams through its
// SOCKS5 proxy.
//
// SOCKS5 relays UDP as well as TCP (RFC 1928, UDP ASSOCIATE): the client keeps a TCP
// connection to the proxy open, and sends each datagram, with a short header naming
// where it is for, to the UDP port the proxy gave it. Chromium's proxy code knows
// only CONNECT, so the kernel sends its WebRTC datagrams (patch 0071) and its QUIC ones
// (patch 0073, which name the site by its name, for the proxy to find), already with
// that header, to this relay instead, and this relay holds the association: one per
// kernel socket, since a proxy relays for one client address each. What comes back
// carries the header too and is handed to the kernel socket as it is.
//
// The kernel never sends that UDP anywhere else while a relay port is set, so a
// datagram this relay cannot pass on is simply lost, never sent directly.

import { createSocket, type RemoteInfo, type Socket as UdpSocket } from 'node:dgram';
import { isIPv6 } from 'node:net';
import type { Socket } from 'node:net';
import { networkInterfaces } from 'node:os';

import type { ProxySettings } from './profile.ts';
import { established, openSocket, Reader } from './proxyRelay.ts';

/** An association that carried nothing for this long is given up. */
const IDLE_MS = 60_000;
/** Datagrams kept while an association is being set up; more are dropped. */
const QUEUE_LIMIT = 64;
/**
 * At most this many kernel sockets are relayed at once: each QUIC connection has one
 * (each a TCP connection to the proxy), and a busy browser holds dozens.
 */
const ASSOCIATIONS_LIMIT = 160;

export interface UdpRelay {
  /** The relay's port on 127.0.0.1, for the kernel config's webRtcUdpRelayPort and quicUdpRelayPort. */
  port: number;
  close(): Promise<void>;
}

interface Association {
  control?: Socket;
  upstream?: UdpSocket;
  target?: { host: string; port: number };
  queue: Buffer[];
  idle?: NodeJS.Timeout;
  closed: boolean;
}

/**
 * Logs in to `proxy` and asks it to relay UDP. Resolves to the open control
 * connection (the association lasts as long as it does) and the address to send to.
 */
export async function socks5Associate(proxy: ProxySettings): Promise<{ control: Socket; host: string; port: number }> {
  const control = await openSocket(proxy.host, proxy.port);
  const reader = new Reader(control);
  try {
    control.write(Buffer.from([5, 2, 0, 2]));  // Offer "no login" and "user name/password".
    const [version, method] = await reader.bytes(2);
    if (version !== 5) throw new Error('the proxy does not speak SOCKS5');
    if (method === 2) {
      const user = Buffer.from(proxy.username ?? ''), pass = Buffer.from(proxy.password ?? '');
      control.write(Buffer.concat([Buffer.from([1, user.length]), user, Buffer.from([pass.length]), pass]));
      const [, result] = await reader.bytes(2);
      if (result !== 0) throw new Error('the proxy rejected the user name or password');
    } else if (method !== 0) {
      throw new Error('the proxy accepts no login method this relay supports');
    }
    // UDP ASSOCIATE, the client's own address left open (0.0.0.0:0).
    control.write(Buffer.from([5, 3, 0, 1, 0, 0, 0, 0, 0, 0]));
    const [, reply, , addressType] = await reader.bytes(4);
    if (reply !== 0) throw new Error(`the proxy does not relay UDP (SOCKS reply ${reply})`);
    let host: string;
    if (addressType === 1) {
      host = [...await reader.bytes(4)].join('.');
    } else if (addressType === 4) {
      const raw = await reader.bytes(16);
      host = Array.from({ length: 8 }, (_, i) => raw.readUInt16BE(i * 2).toString(16)).join(':');
    } else if (addressType === 3) {
      host = (await reader.bytes((await reader.bytes(1))[0])).toString('latin1');
    } else {
      throw new Error('the proxy answered with an address of an unknown kind');
    }
    const port = (await reader.bytes(2)).readUInt16BE(0);
    // An unspecified address means "where you reached me".
    if (host === '0.0.0.0' || /^0(:0){7}$/.test(host)) host = proxy.host;
    if (port === 0) throw new Error('the proxy gave no port to relay UDP at');
    reader.release();
    established(control);
    return { control, host, port };
  } catch (error) {
    control.destroy();
    throw error;
  }
}

/** The addresses of this machine, which the kernel's sockets send from. */
function localAddresses(): Set<string> {
  const found = new Set<string>(['127.0.0.1', '::1']);
  for (const list of Object.values(networkInterfaces())) {
    for (const entry of list ?? []) found.add(entry.address);
  }
  return found;
}

/**
 * Starts a relay for `proxy`, after making sure the proxy relays UDP at all (one
 * association, set up and given up again). Rejects when it does not: the profile
 * then keeps WebRTC without UDP, as before.
 */
export async function startUdpRelay(proxy: ProxySettings): Promise<UdpRelay> {
  if (proxy.type !== 'socks5') throw new Error('only a SOCKS5 proxy relays UDP');
  const probe = await socks5Associate(proxy);
  probe.control.destroy();

  const local = createSocket('udp4');
  const associations = new Map<string, Association>();
  let senders = localAddresses();
  let closing = false;

  const drop = (key: string, association: Association): void => {
    if (association.closed) return;
    association.closed = true;
    clearTimeout(association.idle);
    association.control?.destroy();
    association.upstream?.close();
    if (associations.get(key) === association) associations.delete(key);
  };
  const touch = (key: string, association: Association): void => {
    clearTimeout(association.idle);
    association.idle = setTimeout(() => drop(key, association), IDLE_MS);
    association.idle.unref();
  };
  const send = (association: Association, datagram: Buffer): void => {
    if (association.upstream && association.target) {
      association.upstream.send(datagram, association.target.port, association.target.host);
    } else if (association.queue.length < QUEUE_LIMIT) {
      association.queue.push(datagram);
    }
  };

  const open = (key: string, from: RemoteInfo): Association => {
    const association: Association = { queue: [], closed: false };
    associations.set(key, association);
    touch(key, association);
    void socks5Associate(proxy).then(({ control, host, port }) => {
      if (association.closed || closing) {
        control.destroy();
        return;
      }
      association.control = control;
      control.on('close', () => drop(key, association));
      control.on('error', () => drop(key, association));
      control.on('data', () => {});  // The proxy says nothing more here; read it anyway.
      const upstream = createSocket(isIPv6(host) ? 'udp6' : 'udp4');
      upstream.on('error', () => drop(key, association));
      upstream.on('message', (reply) => {
        // From the proxy's relay only, and as it is: the header names the sender.
        if (association.closed) return;
        touch(key, association);
        local.send(reply, from.port, from.address);
      });
      association.upstream = upstream;
      association.target = { host, port };
      for (const datagram of association.queue.splice(0)) send(association, datagram);
    }, () => drop(key, association));
    return association;
  };

  local.on('message', (datagram, from) => {
    // A kernel socket of this machine; anything else is not the profile's.
    if (!senders.has(from.address)) {
      senders = localAddresses();
      if (!senders.has(from.address)) return;
    }
    const key = `${from.address}:${from.port}`;
    let association = associations.get(key);
    if (association === undefined) {
      if (associations.size >= ASSOCIATIONS_LIMIT) return;
      association = open(key, from);
    }
    touch(key, association);
    send(association, datagram);
  });

  await new Promise<void>((resolve, reject) => {
    local.once('error', reject);
    local.bind(0, '127.0.0.1', () => { local.off('error', reject); resolve(); });
  });
  local.on('error', () => {});
  return {
    port: local.address().port,
    async close() {
      closing = true;
      for (const [key, association] of associations) drop(key, association);
      await new Promise<void>((resolve) => local.close(() => resolve()));
    },
  };
}
