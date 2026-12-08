import assert from 'node:assert/strict';
import { createSocket, type Socket as UdpSocket } from 'node:dgram';
import { createServer, type Server, type Socket } from 'node:net';
import { spawn } from 'node:child_process';
import { mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';

import { Launcher } from '../src/launcher.ts';
import { Store } from '../src/store.ts';

import { startUdpRelay } from '../src/udpRelay.ts';

/** The SOCKS5 UDP header for 127.0.0.1:port. */
function header(port: number): Buffer {
  return Buffer.from([0, 0, 0, 1, 127, 0, 0, 1, port >> 8, port & 0xff]);
}

/**
 * A SOCKS5 proxy of the test's own: it wants user "u" / "p", and relays UDP when
 * `relays` (unwrapping what the client sends, wrapping what comes back), or refuses.
 */
async function fakeProxy(relays: boolean): Promise<{ server: Server; port: number; associations: () => number; close: () => Promise<void> }> {
  let count = 0;
  const sockets: UdpSocket[] = [];
  const clients: Socket[] = [];
  const server = createServer((client) => {
    clients.push(client);
    let stage = 0;
    client.on('error', () => {});
    client.on('data', (data) => {
      if (stage === 0) {
        assert.deepEqual([...data], [5, 2, 0, 2]);
        client.write(Buffer.from([5, 2]));
        stage = 1;
      } else if (stage === 1) {
        const user = data.subarray(2, 2 + data[1]).toString();
        const pass = data.subarray(3 + data[1]).toString();
        client.write(Buffer.from([1, user === 'u' && pass === 'p' ? 0 : 1]));
        stage = 2;
      } else if (stage === 2) {
        assert.equal(data[1], 3, 'UDP ASSOCIATE');
        if (!relays) {
          client.end(Buffer.from([5, 7, 0, 1, 0, 0, 0, 0, 0, 0]));
          return;
        }
        count++;
        const relay = createSocket('udp4');
        sockets.push(relay);
        let clientAddress: { address: string; port: number } | undefined;
        relay.on('message', (datagram, from) => {
          if (from.address === '127.0.0.1' && datagram.length > 10 && datagram[3] === 1 && clientAddress === undefined) {
            clientAddress = { address: from.address, port: from.port };
          }
          if (clientAddress && from.port === clientAddress.port) {
            const port = datagram.readUInt16BE(8);
            relay.send(datagram.subarray(10), port, `${datagram[4]}.${datagram[5]}.${datagram[6]}.${datagram[7]}`);
          } else {
            if (clientAddress) relay.send(Buffer.concat([header(from.port), datagram]), clientAddress.port, clientAddress.address);
          }
        });
        relay.bind(0, '127.0.0.1', () => {
          const port = relay.address().port;
          client.write(Buffer.from([5, 0, 0, 1, 0, 0, 0, 0, port >> 8, port & 0xff]));
        });
        client.on('close', () => { try { relay.close(); } catch { /* already */ } });
        stage = 3;
      }
    });
  });
  await new Promise<void>((resolve) => server.listen(0, '127.0.0.1', resolve));
  const port = (server.address() as { port: number }).port;
  return {
    server, port, associations: () => count,
    close: async () => {
      for (const client of clients) client.destroy();
      for (const socket of sockets) try { socket.close(); } catch { /* already */ }
      await new Promise((resolve) => server.close(resolve));
    },
  };
}

test('datagrams go through the proxy\'s UDP relay and come back with their sender named', async () => {
  const proxy = await fakeProxy(true);
  const echo = createSocket('udp4');
  echo.on('message', (datagram, from) => echo.send(Buffer.concat([Buffer.from('echo:'), datagram]), from.port, from.address));
  await new Promise<void>((resolve) => echo.bind(0, '127.0.0.1', resolve));
  const echoPort = echo.address().port;
  const relay = await startUdpRelay({ type: 'socks5', host: '127.0.0.1', port: proxy.port, username: 'u', password: 'p' });
  const kernel = createSocket('udp4');
  try {
    await new Promise<void>((resolve) => kernel.bind(0, '127.0.0.1', resolve));
    const reply = new Promise<Buffer>((resolve) => kernel.once('message', resolve));
    kernel.send(Buffer.concat([header(echoPort), Buffer.from('stun')]), relay.port, '127.0.0.1');
    const got = await reply;
    assert.deepEqual(got.subarray(0, 10), header(echoPort), 'the header names the sender');
    assert.equal(got.subarray(10).toString(), 'echo:stun');
    // The probe and this socket's own association.
    assert.equal(proxy.associations(), 2);
  } finally {
    kernel.close();
    await relay.close();
    echo.close();
    await proxy.close();
  }
});

test('a proxy that does not relay UDP, or refuses the login, gives no relay', async () => {
  const refusing = await fakeProxy(false);
  try {
    await assert.rejects(startUdpRelay({ type: 'socks5', host: '127.0.0.1', port: refusing.port, username: 'u', password: 'p' }),
                         /does not relay UDP/);
  } finally {
    await refusing.close();
  }
  const relaying = await fakeProxy(true);
  try {
    await assert.rejects(startUdpRelay({ type: 'socks5', host: '127.0.0.1', port: relaying.port, username: 'u', password: 'wrong' }),
                         /rejected the user name or password/);
  } finally {
    await relaying.close();
  }
  await assert.rejects(startUdpRelay({ type: 'http', host: '127.0.0.1', port: 1 }), /only a SOCKS5 proxy/);
});

test('a SOCKS5 profile is given the relay for HTTP/3, and for WebRTC when it keeps WebRTC to the proxy', async () => {
  const relaying = await fakeProxy(true);
  const refusing = await fakeProxy(false);
  const dataDir = await mkdtemp(join(tmpdir(), 'proteus-udp-launch-'));
  const stub = join(dirname(fileURLToPath(import.meta.url)), 'stub-kernel.mjs');
  const store = new Store(dataDir);
  const launcher = new Launcher(store, (_path, args) => spawn(process.execPath, [stub, ...args], { stdio: 'ignore' }));
  const configOf = async (id: string) => JSON.parse(await readFile(join(store.profileDir(id), 'kernel.json'), 'utf8'));
  try {
    await writeFile(join(dataDir, 'kernel-placeholder'), '');
    await store.updateSettings({ kernelPath: join(dataDir, 'kernel-placeholder') });
    const proxy = { type: 'socks5' as const, host: '127.0.0.1', port: relaying.port, username: 'u', password: 'p' };

    // WebRTC shown as the machine's: the relay is HTTP/3's alone.
    const real = await store.createProfile({ os: 'windows', proxy, webrtc: 'real', matchProxy: false });
    await launcher.start(real);
    const realConfig = await configOf(real.id);
    assert.equal(typeof realConfig.quicUdpRelayPort, 'number');
    assert.ok(!('webRtcUdpRelayPort' in realConfig));

    const both = await store.createProfile({ os: 'windows', proxy, webrtc: 'proxyOnly', matchProxy: false });
    await launcher.start(both);
    const bothConfig = await configOf(both.id);
    assert.equal(bothConfig.webRtcUdpRelayPort, bothConfig.quicUdpRelayPort);

    // Safari has no QUIC: its relay is WebRTC's alone.
    const safari = await store.createProfile({ os: 'ios', proxy, webrtc: 'proxyOnly', matchProxy: false });
    await launcher.start(safari);
    const safariConfig = await configOf(safari.id);
    assert.equal(typeof safariConfig.webRtcUdpRelayPort, 'number');
    assert.ok(!('quicUdpRelayPort' in safariConfig));

    // A proxy that does not relay UDP: neither, and the profile starts all the same.
    const without = await store.createProfile({ os: 'windows', proxy: { ...proxy, port: refusing.port }, webrtc: 'proxyOnly', matchProxy: false });
    await launcher.start(without);
    const withoutConfig = await configOf(without.id);
    assert.ok(!('quicUdpRelayPort' in withoutConfig) && !('webRtcUdpRelayPort' in withoutConfig));
  } finally {
    await launcher.stopAll();
    await relaying.close();
    await refusing.close();
    await rm(dataDir, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 });
  }
});
