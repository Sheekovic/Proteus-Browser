import assert from 'node:assert/strict';
import { createSocket, type Socket as UdpSocket } from 'node:dgram';
import { createServer, type Server, type Socket } from 'node:net';
import { test } from 'node:test';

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
