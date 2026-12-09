// A profile's DevTools protocol through the manager (cdpPassthrough.ts), with a
// stand-in for the browser's DevTools server on the port the stand-in kernel announces.
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdtemp, rm, writeFile } from 'node:fs/promises';
import { createServer, request as httpRequest, type Server } from 'node:http';
import type { AddressInfo } from 'node:net';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import type { Duplex } from 'node:stream';
import { after, before, test } from 'node:test';
import { fileURLToPath } from 'node:url';

import { FrameReader } from '../src/cdpHand.ts';
import { Launcher } from '../src/launcher.ts';
import { createApiServer } from '../src/server.ts';
import { Store } from '../src/store.ts';

const here = dirname(fileURLToPath(import.meta.url));
const BROWSER_PORT = 45678; // what stub-kernel.mjs writes to DevToolsActivePort
const ENDPOINT = '/devtools/browser/0123abcd-0000-4000-8000-000000000001';
const TAB = '/devtools/page/0123456789ABCDEF0123456789ABCDEF';

let dir: string;
let store: Store;
let launcher: Launcher;
let server: Server;
let browser: Server;
let host: string;
const sockets = new Set<Duplex>();
/** What the stand-in browser was sent, with when, by the connection's path. */
const received: { path: string; at: number; message: { id: number; method: string; params: Record<string, unknown> } }[] = [];

/** One unmasked text frame, as a server sends it. */
function frame(text: string): Buffer {
  const payload = Buffer.from(text);
  assert.ok(payload.length < 126);
  return Buffer.concat([Buffer.from([0x81, payload.length]), payload]);
}

before(async () => {
  // The browser: its listings, and endpoints that say how they were reached.
  browser = createServer((request, response) => {
    const at = `127.0.0.1:${BROWSER_PORT}`;
    const body = request.url === '/json/version'
      ? { Browser: 'Chrome/158.0.8127.108', webSocketDebuggerUrl: `ws://${at}${ENDPOINT}` }
      : request.url === '/json/list' ? [{ id: TAB.slice(15), type: 'page', title: '', url: 'about:blank', webSocketDebuggerUrl: `ws://${at}${TAB}` }]
      : null;
    response.writeHead(body ? 200 : 404, { 'Content-Type': 'application/json' });
    response.end(JSON.stringify(body));
  });
  browser.on('upgrade', (request, socket) => {
    const accept = createHash('sha1').update(`${request.headers['sec-websocket-key']}258EAFA5-E914-47DA-95CA-C5AB0DC85B11`).digest('base64');
    socket.write(`HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: ${accept}\r\n\r\n`);
    socket.write(frame(JSON.stringify({ path: request.url, host: request.headers.host, origin: request.headers.origin ?? null })));
    socket.on('error', () => {});
    sockets.add(socket);
    // Every command is answered at once, as the browser answers an input event.
    const reader = new FrameReader((_opcode, payload) => {
      const message = JSON.parse(payload.toString('utf8'));
      received.push({ path: request.url ?? '', at: Date.now(), message });
      socket.write(frame(JSON.stringify({ id: message.id, result: {} })));
    }, () => {});
    socket.on('data', (chunk: Buffer) => reader.push(chunk));
  });
  await new Promise<void>((resolve) => browser.listen(BROWSER_PORT, '127.0.0.1', resolve));

  dir = await mkdtemp(join(tmpdir(), 'proteus-cdp-'));
  store = new Store(dir);
  launcher = new Launcher(store, (_kernelPath, args) =>
    spawn(process.execPath, [join(here, 'stub-kernel.mjs'), ...args], { stdio: 'ignore' }));
  await writeFile(join(dir, 'kernel-placeholder'), '');
  await store.updateSettings({ kernelPath: join(dir, 'kernel-placeholder'), exitLookupUrl: '' });
  server = createApiServer({ store, launcher, uiDir: join(here, '..', 'ui') });
  await new Promise<void>((resolve) => server.listen(0, '127.0.0.1', resolve));
  host = `127.0.0.1:${(server.address() as AddressInfo).port}`;
});

after(async () => {
  await launcher.stopAll();
  server.closeAllConnections();
  browser.closeAllConnections();
  for (const socket of sockets) socket.destroy();
  await new Promise((resolve) => server.close(resolve));
  await new Promise((resolve) => browser.close(resolve));
  await rm(dir, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 });
});

async function newProfile(): Promise<string> {
  const response = await fetch(`http://${host}/api/profiles`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name: 'cdp', os: 'windows' }),
  });
  return ((await response.json()) as { id: string }).id;
}

/** What the stand-in browser says of the connection that reached it. */
function connected(path: string): Promise<{ path: string; host: string; origin: string | null }> {
  return new Promise((resolve, reject) => {
    const socket = new WebSocket(`ws://${host}${path}`);
    socket.addEventListener('message', (event) => {
      resolve(JSON.parse(String(event.data)));
      socket.close();
    });
    socket.addEventListener('error', () => reject(new Error(`no connection to ${path}`)));
  });
}

/** The status an attempt to connect is refused with. */
function refused(path: string, headers: Record<string, string> = {}): Promise<{ status: number; error: string }> {
  return new Promise((resolve, reject) => {
    const request = httpRequest({
      host: '127.0.0.1', port: Number(host.split(':')[1]), path,
      headers: { Connection: 'Upgrade', Upgrade: 'websocket', 'Sec-WebSocket-Version': '13', 'Sec-WebSocket-Key': 'dGhlIHNhbXBsZSBub25jZQ==', ...headers },
    });
    request.on('response', (response) => {
      let text = '';
      response.on('data', (chunk) => { text += chunk; });
      response.on('end', () => resolve({ status: response.statusCode ?? 0, error: (JSON.parse(text) as { error: string }).error }));
    });
    request.on('upgrade', () => reject(new Error('it was let through')));
    request.on('error', reject);
    request.end();
  });
}

test('a stopped profile is not connected to, and says how to be', async () => {
  const id = await newProfile();
  const answer = await refused(`/api/profiles/${id}/cdp`);
  assert.equal(answer.status, 409);
  assert.match(answer.error, /start=1/);
  assert.equal((await fetch(`http://${host}/api/profiles/${id}/cdp/json/version`)).status, 409);
  assert.equal((await refused('/api/profiles/nobody/cdp')).status, 404);
});

test('?start=1 starts the profile, and the connection reaches the browser endpoint', async () => {
  const id = await newProfile();
  const seen = await connected(`/api/profiles/${id}/cdp?start=1`);
  assert.deepEqual(seen, { path: ENDPOINT, host: `127.0.0.1:${BROWSER_PORT}`, origin: null });
  assert.equal(launcher.isRunning(id), true);
  // A running one needs no word, and a tab's endpoint is reached by its own path.
  assert.equal((await connected(`/api/profiles/${id}/cdp`)).path, ENDPOINT);
  assert.equal((await connected(`/api/profiles/${id}/cdp${TAB}`)).path, TAB);
});

test("the browser's listings name this route, not the browser's port", async () => {
  const id = await newProfile();
  await fetch(`http://${host}/api/profiles/${id}/start`, { method: 'POST' });
  const here = `ws://${host}/api/profiles/${id}/cdp`;
  for (const path of ['/cdp', '/cdp/json/version', '/cdp/json/version/']) {
    const version = (await (await fetch(`http://${host}/api/profiles/${id}${path}`)).json()) as { webSocketDebuggerUrl: string };
    assert.equal(version.webSocketDebuggerUrl, here + ENDPOINT, path);
  }
  const list = (await (await fetch(`http://${host}/api/profiles/${id}/cdp/json/list`)).json()) as { webSocketDebuggerUrl: string }[];
  assert.equal(list[0].webSocketDebuggerUrl, here + TAB);
  // What a listing names can be connected to.
  assert.equal((await connected(new URL(list[0].webSocketDebuggerUrl).pathname)).path, TAB);
  assert.equal((await fetch(`http://${host}/api/profiles/${id}/cdp/json/new`)).status, 404);
  assert.equal((await fetch(`http://${host}/api/profiles/${id}/cdp/json/version`, { method: 'PUT' })).status, 405);
});

test('a web page cannot connect: its Origin and a foreign Host are refused', async () => {
  const id = await newProfile();
  await fetch(`http://${host}/api/profiles/${id}/start`, { method: 'POST' });
  assert.equal((await refused(`/api/profiles/${id}/cdp`, { Origin: 'https://example.com' })).status, 403);
  assert.equal((await refused(`/api/profiles/${id}/cdp`, { Host: 'evil.example:80' })).status, 403);
  assert.equal((await refused(`/api/profiles/${id}/cdp/devtools/other/0123456789abcdef`)).status, 404);
  assert.equal((await refused('/api/health')).status, 404);
});

/** Sends commands one after another, as a library does, each when the one before is answered. */
async function drive(path: string, commands: { method: string; params: Record<string, unknown> }[]): Promise<number[]> {
  const socket = new WebSocket(`ws://${host}${path}`);
  const answered: number[] = [];
  let next: (() => void) | undefined;
  socket.addEventListener('message', (event) => {
    const message = JSON.parse(String(event.data)) as { id?: number };
    if (typeof message.id === 'number') {
      answered.push(message.id);
      next?.();
    }
  });
  await new Promise((resolve, reject) => {
    socket.addEventListener('open', resolve);
    socket.addEventListener('error', reject);
  });
  for (let i = 0; i < commands.length; i++) {
    const done = new Promise<void>((resolve) => { next = resolve; });
    socket.send(JSON.stringify({ id: i + 1, sessionId: 'S1', ...commands[i] }));
    await done;
  }
  socket.close();
  return answered;
}

const CLICK_AND_TYPE = [
  { method: 'Input.dispatchMouseEvent', params: { type: 'mouseMoved', x: 500, y: 300, button: 'none', buttons: 0 } },
  { method: 'Input.dispatchMouseEvent', params: { type: 'mousePressed', x: 500, y: 300, button: 'left', buttons: 1, clickCount: 1 } },
  { method: 'Input.dispatchMouseEvent', params: { type: 'mouseReleased', x: 500, y: 300, button: 'left', buttons: 0, clickCount: 1 } },
  { method: 'Runtime.evaluate', params: { expression: '1' } },
  { method: 'Input.insertText', params: { text: 'Hié' } },
];

test("a script's click and typing reach the browser a hand's way, and only its own answers come back", async () => {
  const id = await newProfile();
  await fetch(`http://${host}/api/profiles/${id}/start`, { method: 'POST' });
  received.length = 0;
  const answered = await drive(`/api/profiles/${id}/cdp`, CLICK_AND_TYPE);
  assert.deepEqual(answered, [1, 2, 3, 4, 5]);
  const sent = received.filter((entry) => entry.path === ENDPOINT).map((entry) => ({ ...entry.message, at: entry.at }));
  // The pointer travelled: many moves before the script's own, which ends the way.
  const moves = sent.filter((m) => m.params.type === 'mouseMoved');
  assert.ok(moves.length >= 4, `${moves.length} moves`);
  assert.equal(moves.at(-1)!.id, 1);
  assert.deepEqual([moves.at(-1)!.params.x, moves.at(-1)!.params.y], [500, 300]);
  assert.ok(moves.every((m) => (m as unknown as { sessionId: string }).sessionId === 'S1'));
  // The button was held, and nothing came out of its turn.
  const pressed = sent.find((m) => m.id === 2)!, released = sent.find((m) => m.id === 3)!;
  assert.ok(released.at - pressed.at >= 30, `held ${released.at - pressed.at} ms`);
  assert.deepEqual(sent.filter((m) => m.id <= 5).map((m) => m.id), [1, 2, 3, 4, 5]);
  // The text was typed: H with Shift, i, and the e with an accent put in alone, last,
  // under the script's own number.
  const typed = sent.filter((m) => sent.indexOf(m) > sent.findIndex((x) => x.id === 4));
  assert.deepEqual(typed.filter((m) => m.params.type === 'keyDown').map((m) => m.params.key), ['H', 'i']);
  assert.deepEqual(typed.filter((m) => m.params.key === 'Shift').map((m) => m.params.type), ['rawKeyDown', 'keyUp']);
  assert.deepEqual(typed.at(-1), { ...typed.at(-1)!, id: 5, method: 'Input.insertText', params: { text: 'é' } });
});

test('?hand=0 joins the two ends unread', async () => {
  const id = await newProfile();
  await fetch(`http://${host}/api/profiles/${id}/start`, { method: 'POST' });
  received.length = 0;
  assert.deepEqual(await drive(`/api/profiles/${id}/cdp?hand=0`, CLICK_AND_TYPE), [1, 2, 3, 4, 5]);
  assert.deepEqual(received.filter((entry) => entry.path === ENDPOINT).map((entry) => entry.message.id), [1, 2, 3, 4, 5]);
});
