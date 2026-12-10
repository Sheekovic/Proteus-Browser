// Reads docs/reading.html in Google Chrome and in a Proteus profile on this computer and
// lists where the two differ: the names a page finds, what the browser can play, what
// it is allowed, and the headers it sends. A difference is either the profile's device
// (meant), the two versions of Chrome (passing), or something that tells a Proteus
// kernel from Chrome: those are what this is for.
//
// Both browsers get a new, empty folder of their own; the manager runs on a spare port
// with data of its own. Nothing of yours is read or changed.
//
// usage: node compare-chrome.mjs <kernel folder or chrome.exe of Proteus> <output folder> [path to Google Chrome]
import { spawn } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { createServer } from 'node:http';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { setTimeout as delay } from 'node:timers/promises';
import { fileURLToPath } from 'node:url';
import { differences } from './compare-readings.mjs';

const here = dirname(fileURLToPath(import.meta.url));
let [kernel, outDir, chromePath] = process.argv.slice(2);
if (!kernel || !outDir) { console.error('usage: node compare-chrome.mjs <Proteus kernel> <output folder> [Google Chrome]'); process.exit(2); }
if (statSync(kernel).isDirectory()) kernel = join(kernel, process.platform === 'win32' ? 'chrome.exe' : 'chrome');
chromePath ??= [process.env.PROGRAMFILES + '\\Google\\Chrome\\Application\\chrome.exe', process.env['PROGRAMFILES(X86)'] + '\\Google\\Chrome\\Application\\chrome.exe',
  (process.env.LOCALAPPDATA ?? '') + '\\Google\\Chrome\\Application\\chrome.exe', '/usr/bin/google-chrome', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'].find((path) => existsSync(path));
if (!chromePath) { console.error('Google Chrome was not found; give its path.'); process.exit(2); }
mkdirSync(outDir, { recursive: true });

// The page, and a record of the headers each kind of request arrives with. The reply
// to the page asks for every client hint, so the requests after it carry them.
const page = readFileSync(join(here, '..', '..', 'docs', 'reading.html'));
const HINTS = 'Sec-CH-UA-Arch, Sec-CH-UA-Bitness, Sec-CH-UA-Full-Version-List, Sec-CH-UA-Model, Sec-CH-UA-Platform-Version, Sec-CH-UA-WoW64, Sec-CH-UA-Form-Factors, ' +
  'Sec-CH-Device-Memory, Sec-CH-DPR, Sec-CH-Viewport-Width, Sec-CH-Viewport-Height, Sec-CH-Prefers-Color-Scheme, Sec-CH-Prefers-Reduced-Motion, Device-Memory, DPR, Viewport-Width, RTT, Downlink, ECT, Save-Data';
let sent = {};
const pages = createServer((request, response) => {
  const path = request.url.split('?')[0];
  const headers = [];
  for (let i = 0; i < request.rawHeaders.length; i += 2) headers.push(request.rawHeaders[i] + ': ' + request.rawHeaders[i + 1].replace(/127\.0\.0\.1:\d+/g, 'HOST'));
  if (path === '/sent') { sent.fetch = headers; response.writeHead(200, { 'Content-Type': 'application/json' }); return response.end(JSON.stringify(sent)); }
  if (path === '/') { sent[sent.page ? 'pageAgain' : 'page'] = headers; response.writeHead(200, { 'Content-Type': 'text/html', 'Accept-CH': HINTS, 'Critical-CH': 'Sec-CH-UA-Full-Version-List' }); return response.end(page); }
  if (path === '/pixel.png') { sent.image = headers; response.writeHead(200, { 'Content-Type': 'image/png' }); return response.end(Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==', 'base64')); }
  if (path === '/script.js') { sent.script = headers; response.writeHead(200, { 'Content-Type': 'text/javascript' }); return response.end(''); }
  if (path === '/style.css') { sent.style = headers; response.writeHead(200, { 'Content-Type': 'text/css' }); return response.end(''); }
  sent['other ' + path] = headers; response.writeHead(404); response.end();
});
await new Promise((ok) => pages.listen(0, '127.0.0.1', ok));
const url = `http://127.0.0.1:${pages.address().port}/`;

async function readChrome() {
  sent = {};
  const dir = mkdtempSync(join(tmpdir(), 'compare-chrome-'));
  const port = 9561;
  const child = spawn(chromePath, [`--user-data-dir=${dir}`, `--remote-debugging-port=${port}`, '--no-first-run', '--no-default-browser-check', '--window-size=1200,800', 'about:blank'], { stdio: 'ignore' });
  try {
    let target;
    for (let i = 0; i < 80 && !target; i++) { await delay(250); try { target = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((t) => t.type === 'page'); } catch { /* not yet */ } }
    if (!target) throw new Error('Google Chrome gave no page to drive');
    const socket = new WebSocket(target.webSocketDebuggerUrl);
    await new Promise((ok, no) => { socket.onopen = ok; socket.onerror = () => no(new Error('socket refused')); });
    let next = 0; const waiting = new Map();
    socket.onmessage = (event) => { const message = JSON.parse(event.data); if (waiting.has(message.id)) { waiting.get(message.id)(message); waiting.delete(message.id); } };
    const call = (method, params = {}) => new Promise((ok) => { const id = ++next; waiting.set(id, ok); socket.send(JSON.stringify({ id, method, params })); });
    await call('Page.navigate', { url });
    await delay(4000);
    const reply = await call('Runtime.evaluate', { expression: 'window.read()', awaitPromise: true, returnByValue: true });
    socket.close();
    if (typeof reply.result?.result?.value !== 'string') throw new Error('Google Chrome: ' + JSON.stringify(reply).slice(0, 400));
    return JSON.parse(reply.result.result.value);
  } finally {
    if (process.platform === 'win32') spawn('taskkill', ['/PID', String(child.pid), '/T', '/F'], { stdio: 'ignore' }); else child.kill('SIGKILL');
    await delay(2500);
    rmSync(dir, { recursive: true, force: true, maxRetries: 10, retryDelay: 300 });
  }
}

async function readProteus() {
  sent = {};
  const dataDir = mkdtempSync(join(tmpdir(), 'compare-proteus-'));
  const base = 'http://127.0.0.1:5347';
  const api = async (method, path, body) => { const response = await fetch(base + path, { method, headers: body ? { 'Content-Type': 'application/json' } : {}, body: body ? JSON.stringify(body) : undefined });
    const text = await response.text(); if (!response.ok) throw new Error(`${method} ${path}: ${text}`); return text ? JSON.parse(text) : null; };
  // The fonts that come with Proteus, from the release the kernel is part of: without
  // them a profile of another system draws with this machine's fonts (bundled.ts).
  const fonts = resolve(process.env.PROTEUS_FONTS ?? join(dirname(kernel), '..', 'fonts'));
  const manager = spawn(process.execPath, [join(here, '..', 'src', 'main.ts'), '--port', '5347'],
    { env: { ...process.env, PROTEUS_HOME: dataDir, ...(existsSync(fonts) ? { PROTEUS_FONTS: fonts } : {}) }, stdio: 'ignore' });
  try {
    for (let i = 0; i < 80; i++) { try { await api('GET', '/api/health'); break; } catch { await delay(150); } }
    await api('PUT', '/api/settings', { kernelPath: kernel, autoUpdateCheck: false, exitLookupUrl: '', extraArgs: (process.env.PROTEUS_ARGS ?? '').split(' ').filter(Boolean) });
    // PROTEUS_OS: a profile of another system, to set beside a reading of that system's
    // Chrome given in CHROME_READING.
    const os = process.env.PROTEUS_OS ?? (process.platform === 'win32' ? 'windows' : process.platform === 'darwin' ? 'macos' : 'linux');
    // PROTEUS_PRESET: a ready-made setup, to set a profile of one phone beside that
    // phone's reading (galaxy-z-fold7, …).
    const preset = process.env.PROTEUS_PRESET ? { preset: process.env.PROTEUS_PRESET } : {};
    const profile = await api('POST', '/api/profiles', { name: 'compare', os, languages: ['en-US', 'en'], ...preset });
    // PROTEUS_PROFILE: fields to change on that profile before it starts, as JSON (a
    // Mac profile with the screen of the Mac that was read: {"screen": {...}}).
    if (process.env.PROTEUS_PROFILE) await api('PATCH', `/api/profiles/${profile.id}`, JSON.parse(process.env.PROTEUS_PROFILE));
    await api('POST', `/api/profiles/${profile.id}/start`);
    const tab = await api('POST', `/api/profiles/${profile.id}/tabs`, { url });
    await delay(4000);
    const reply = await api('POST', `/api/profiles/${profile.id}/tabs/${tab.id}/evaluate`, { expression: 'window.read()' });
    await api('POST', `/api/profiles/${profile.id}/stop`).catch(() => {});
    if (typeof reply.value !== 'string') throw new Error('Proteus: ' + JSON.stringify(reply).slice(0, 400));
    return JSON.parse(reply.value);
  } finally {
    await delay(1500);
    manager.kill('SIGTERM');
    await delay(1500);
    rmSync(dataDir, { recursive: true, force: true, maxRetries: 10, retryDelay: 300 });
  }
}

const chrome = process.env.CHROME_READING ? JSON.parse(readFileSync(process.env.CHROME_READING, 'utf8')) : await readChrome();
const proteus = await readProteus();
pages.close();
writeFileSync(join(outDir, 'chrome.json'), JSON.stringify(chrome, null, 1));
writeFileSync(join(outDir, 'proteus.json'), JSON.stringify(proteus, null, 1));

// The device a profile claims is meant to differ from this machine's: left out here.
const found = differences(chrome, proteus, 'Chrome', 'Proteus', (path) => path.startsWith('/machine/') || path.startsWith('/speed/'));
const report = [`Google Chrome: ${chrome.navigator?.userAgent}`, `Proteus:       ${proteus.navigator?.userAgent}`, found.text].join('\n');
writeFileSync(join(outDir, 'differences.txt'), report);
console.log(`${found.same} readings are the same, ${found.differ} differ: ${join(outDir, 'differences.txt')}`);
