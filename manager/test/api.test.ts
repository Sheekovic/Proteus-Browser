import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { mkdir, mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import type { Server } from 'node:http';
import { request as httpRequest } from 'node:http';
import type { AddressInfo } from 'node:net';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { after, before, test } from 'node:test';
import { fileURLToPath } from 'node:url';

import { Launcher } from '../src/launcher.ts';
import { createApiServer } from '../src/server.ts';
import { Store } from '../src/store.ts';

const here = dirname(fileURLToPath(import.meta.url));
const stubKernel = join(here, 'stub-kernel.mjs');

let dir: string;
let store: Store;
let launcher: Launcher;
let server: Server;
let base: string;
let port: number;

before(async () => {
  dir = await mkdtemp(join(tmpdir(), 'proteus-api-'));
  store = new Store(dir);
  // Run the stand-in kernel with Node instead of a real browser binary.
  launcher = new Launcher(store, (_kernelPath, args) =>
    spawn(process.execPath, [stubKernel, ...args], { stdio: 'ignore' }));
  await writeFile(join(dir, 'kernel-placeholder'), '');
  // No lookup service: these tests must not talk to the network.
  await store.updateSettings({ kernelPath: join(dir, 'kernel-placeholder'), exitLookupUrl: '' });

  server = createApiServer({ store, launcher, uiDir: join(here, '..', 'ui') });
  await new Promise<void>((resolve) => server.listen(0, '127.0.0.1', resolve));
  port = (server.address() as AddressInfo).port;
  base = `http://127.0.0.1:${port}`;
});

after(async () => {
  await launcher.stopAll();
  await new Promise((resolve) => server.close(resolve));
  await rm(dir, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 });
});

async function api(method: string, path: string, body?: unknown) {
  const response = await fetch(base + path, {
    method,
    headers: body === undefined ? {} : { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const text = await response.text();
  return { status: response.status, body: text ? JSON.parse(text) : undefined };
}

/** A raw request, for headers fetch() will not let a caller set (Host, Origin). */
function raw(method: string, path: string, headers: Record<string, string>, body = ''): Promise<number> {
  return new Promise((resolve, reject) => {
    const request = httpRequest({ host: '127.0.0.1', port, method, path, headers }, (response) => {
      response.resume();
      response.on('end', () => resolve(response.statusCode ?? 0));
    });
    request.on('error', reject);
    request.end(body);
  });
}

test('health and the web UI are served', async () => {
  const health = (await api('GET', '/api/health')).body;
  assert.equal(health.ok, true);
  assert.equal(health.name, 'proteus-manager');
  // The version of this Proteus, which the window shows: none outside a release folder.
  assert.ok('version' in health);
  const page = await fetch(base + '/');
  assert.equal(page.status, 200);
  assert.match(await page.text(), /Proteus/);
});

test('a link is handed to the user\'s browser only when it is a web page', async () => {
  // This server was made without a way to open one.
  assert.equal((await api('POST', '/api/open', { url: 'https://github.com/' })).status, 409);
  assert.equal((await api('POST', '/api/open', { url: 'file:///C:/Windows/System32/calc.exe' })).status, 400);
  assert.equal((await api('POST', '/api/open', { url: 'javascript:alert(1)' })).status, 400);
  assert.equal((await api('POST', '/api/open', { url: 42 })).status, 400);

  const opened: string[] = [];
  const other = createApiServer({ store, launcher, uiDir: join(here, '..', 'ui'), openExternal: (url) => opened.push(url) });
  await new Promise<void>((resolve) => other.listen(0, '127.0.0.1', resolve));
  try {
    const answer = await fetch(`http://127.0.0.1:${(other.address() as AddressInfo).port}/api/open`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ url: 'https://github.com/Sheekovic' }),
    });
    assert.equal(answer.status, 200);
    assert.deepEqual(opened, ['https://github.com/Sheekovic']);
  } finally {
    await new Promise((resolve) => other.close(resolve));
  }
});

test('an update is not put in over running profiles unless asked to close them', async () => {
  const profile = (await api('POST', '/api/profiles', { name: 'Open while updating', os: 'windows' })).body;
  assert.equal((await api('POST', `/api/profiles/${profile.id}/start`)).status, 200);
  try {
    const refused = await api('POST', '/api/update/apply', {});
    assert.equal(refused.status, 409);
    assert.match(refused.body.error, /1 profile\(s\) are running.*force/);
    // Asked to close them, this server still has no way to restart, and says so first:
    // nothing is closed for an update that cannot happen.
    const forced = await api('POST', '/api/update/apply', { force: true });
    assert.equal(forced.status, 409);
    assert.match(forced.body.error, /cannot be restarted/);
    assert.equal((await api('GET', `/api/profiles/${profile.id}/status`)).body.state, 'running');
  } finally {
    await api('POST', `/api/profiles/${profile.id}/stop`);
    await api('DELETE', `/api/profiles/${profile.id}`);
  }
});

test('bringing from Chrome waits for a stopped profile and takes only a Chrome profile\'s name', async () => {
  const profile = (await api('POST', '/api/profiles', { name: 'From Chrome', os: 'windows' })).body;
  try {
    const odd = await api('POST', `/api/profiles/${profile.id}/from-chrome`, { chromeProfile: '../../Windows', cookies: false });
    assert.equal(odd.status, 409);
    assert.match(odd.body.error, /not a Chrome profile/);
    assert.equal((await api('POST', `/api/profiles/${profile.id}/start`)).status, 200);
    const running = await api('POST', `/api/profiles/${profile.id}/from-chrome`, { chromeProfile: 'Default' });
    assert.equal(running.status, 409);
    assert.match(running.body.error, /Stop the profile first/);
  } finally {
    await api('POST', `/api/profiles/${profile.id}/stop`);
    await api('DELETE', `/api/profiles/${profile.id}`);
  }
});

test('the fingerprinting reads the browser kept are listed per site and can be forgotten', async () => {
  const profile = (await api('POST', '/api/profiles', { name: 'Reads', os: 'windows' })).body;
  try {
    assert.deepEqual((await api('GET', `/api/profiles/${profile.id}/reads`)).body, { sites: [] });
    const file = join(store.profileDir(profile.id), 'browser', 'Default', 'Proteus Reads.jsonl');
    await mkdir(dirname(file), { recursive: true });
    await writeFile(file, JSON.stringify({ t: 5, site: 'https://a.example', frame: 'https://a.example', reads: ['canvas.toDataURL'] }) + '\n');
    const { body } = await api('GET', `/api/profiles/${profile.id}/reads`);
    assert.equal(body.sites.length, 1);
    assert.deepEqual(body.sites[0].reads, { 'canvas.toDataURL': 1 });
    assert.equal((await api('DELETE', `/api/profiles/${profile.id}/reads`)).status, 200);
    assert.deepEqual((await api('GET', `/api/profiles/${profile.id}/reads`)).body, { sites: [] });
  } finally {
    await api('DELETE', `/api/profiles/${profile.id}`);
  }
});

test('a profile is exported in one file and imported as a new profile with its browser data', async () => {
  const profile = (await api('POST', '/api/profiles', { name: 'Shop: main', os: 'macos', launchArgs: ['--mute-audio'],
    proxy: { type: 'socks5', host: '127.0.0.1', port: 1080, username: 'u', password: 'secret-pw' } })).body;
  let copyId = '';
  try {
    const cookies = join(store.profileDir(profile.id), 'browser', 'Default', 'Cookies');
    await mkdir(join(cookies, '..'), { recursive: true });
    await writeFile(cookies, 'cookie database');
    const exported = await fetch(`${base}/api/profiles/${profile.id}/export`);
    assert.equal(exported.status, 200);
    assert.match(exported.headers.get('content-disposition') ?? '', /filename="Shop_ main\.proteus"/);
    const file = Buffer.from(await exported.arrayBuffer());

    // Not as JSON, nor as a form: a type only a script of this page sends.
    const wrongType = await fetch(`${base}/api/profiles/import`, { method: 'POST', headers: { 'Content-Type': 'text/plain' }, body: file });
    assert.equal(wrongType.status, 415);
    const imported = await fetch(`${base}/api/profiles/import`, { method: 'POST', headers: { 'Content-Type': 'application/x-proteus-profile' }, body: file });
    assert.equal(imported.status, 201);
    const copy = await imported.json();
    copyId = copy.id;
    assert.notEqual(copy.id, profile.id);
    for (const key of ['name', 'seed', 'userAgent', 'screen', 'webgl', 'fonts', 'launchArgs']) assert.deepEqual(copy[key], profile[key], key);
    // The password travels readable in the file, and the new profile seals it again with this folder's key.
    assert.equal(copy.proxy.password, 'secret-pw');
    assert.ok(!(await readFile(join(store.profileDir(copy.id), 'profile.json'), 'utf8')).includes('secret-pw'));
    assert.equal(await readFile(join(store.profileDir(copy.id), 'browser', 'Default', 'Cookies'), 'utf8'), 'cookie database');

    const junk = await fetch(`${base}/api/profiles/import`, { method: 'POST', headers: { 'Content-Type': 'application/x-proteus-profile' }, body: 'junk' });
    assert.equal(junk.status, 400);
  } finally {
    await api('DELETE', `/api/profiles/${profile.id}`);
    if (copyId) await api('DELETE', `/api/profiles/${copyId}`);
  }
});

test('a profile can be created, started, inspected, stopped and deleted', async () => {
  const created = await api('POST', '/api/profiles', {
    name: 'Automation', os: 'windows', languages: ['en-GB', 'en'], timezone: 'Europe/London',
    unknownField: 'must not be stored',
  });
  assert.equal(created.status, 201);
  const id = created.body.id as string;
  assert.equal(created.body.status.state, 'stopped');
  assert.ok(!('unknownField' in created.body));

  const started = await api('POST', `/api/profiles/${id}/start`);
  assert.equal(started.status, 200);
  assert.equal(started.body.state, 'running');
  assert.equal(started.body.debuggerUrl, 'http://127.0.0.1:45678');
  assert.ok(started.body.pid > 0);

  // The kernel was started with this profile's own data directory and config file ...
  const profileDir = join(dir, 'profiles', id);
  const kernelArgs: string[] = JSON.parse(await readFile(join(profileDir, 'browser', 'stub-args.json'), 'utf8'));
  assert.ok(kernelArgs.includes(`--user-data-dir=${join(profileDir, 'browser')}`));
  assert.ok(kernelArgs.includes(`--proteus-config=${join(profileDir, 'kernel.json')}`));
  assert.ok(kernelArgs.includes('--lang=en-GB'));

  // ... and that config file describes the profile.
  const config = JSON.parse(await readFile(join(profileDir, 'kernel.json'), 'utf8'));
  assert.equal(config.seed, created.body.seed);
  assert.equal(config.platform, 'Win32');
  assert.equal(config.timezone, 'Europe/London');
  assert.deepEqual(config.languages, ['en-GB', 'en']);

  // Starting twice does not launch a second browser.
  assert.equal((await api('POST', `/api/profiles/${id}/start`)).body.pid, started.body.pid);
  assert.equal((await api('GET', `/api/profiles/${id}`)).body.status.state, 'running');

  // A running profile cannot be deleted or given a new identity.
  assert.equal((await api('DELETE', `/api/profiles/${id}`)).status, 409);
  assert.equal((await api('POST', `/api/profiles/${id}/regenerate`)).status, 409);

  const stopped = await api('POST', `/api/profiles/${id}/stop`);
  assert.equal(stopped.body.state, 'stopped');
  assert.equal((await api('GET', `/api/profiles/${id}/status`)).body.state, 'stopped');

  const regenerated = await api('POST', `/api/profiles/${id}/regenerate`);
  assert.notEqual(regenerated.body.seed, created.body.seed);
  assert.equal(regenerated.body.name, 'Automation');
  assert.equal(regenerated.body.timezone, 'Europe/London');

  assert.equal((await api('DELETE', `/api/profiles/${id}`)).status, 204);
  assert.equal((await api('GET', `/api/profiles/${id}`)).status, 404);
});

test('a kernel that exits immediately is reported as a failed start', async () => {
  await store.updateSettings({ extraArgs: ['--stub-exit-now'] });
  try {
    const { body } = await api('POST', '/api/profiles', { name: 'Crashes' });
    const started = await api('POST', `/api/profiles/${body.id}/start`);
    assert.equal(started.status, 502);
    assert.match(started.body.error, /exited right after starting \(exit code 7\)/);
    assert.equal((await api('GET', `/api/profiles/${body.id}/status`)).body.state, 'stopped');
  } finally {
    await store.updateSettings({ extraArgs: [] });
  }
});

test('starting without a configured kernel gives a clear error', async () => {
  const original = (await store.getSettings()).kernelPath;
  const { body } = await api('POST', '/api/profiles', { name: 'No kernel' });
  try {
    await store.updateSettings({ kernelPath: '' });
    let started = await api('POST', `/api/profiles/${body.id}/start`);
    assert.equal(started.status, 502);
    assert.match(started.body.error, /No kernel is configured/);

    await store.updateSettings({ kernelPath: join(dir, 'does-not-exist') });
    started = await api('POST', `/api/profiles/${body.id}/start`);
    assert.equal(started.status, 502);
    assert.match(started.body.error, /Kernel not found/);
  } finally {
    await store.updateSettings({ kernelPath: original });
  }
});

test('bad input and unknown routes get proper errors', async () => {
  assert.equal((await api('POST', '/api/profiles', { timezone: 'Nowhere/Land' })).status, 400);
  assert.equal((await api('GET', '/api/profiles/not-a-uuid')).status, 404);
  assert.equal((await api('GET', '/api/profiles/..%2F..%2Fsettings.json')).status, 404);
  assert.equal((await api('GET', '/api/nope')).status, 404);
  assert.equal((await api('PUT', '/api/profiles')).status, 404);
});

test('other websites cannot drive the API', async () => {
  const json = { 'Content-Type': 'application/json' };
  const host = `127.0.0.1:${port}`;
  const before = (await store.listProfiles()).length;

  // A page on another site calling the API directly.
  assert.equal(await raw('POST', '/api/profiles', { ...json, Host: host, Origin: 'https://evil.example' }, '{}'), 403);
  // DNS rebinding: an attacker's name pointed at 127.0.0.1.
  assert.equal(await raw('GET', '/api/profiles', { Host: 'evil.example' }), 403);
  // A plain HTML form post, which browsers send without a CORS preflight.
  assert.equal(await raw('POST', '/api/profiles', { Host: host, 'Content-Type': 'text/plain' }, '{}'), 415);
  // The manager's own page is allowed.
  assert.equal(await raw('GET', '/api/profiles', { Host: host, Origin: `http://${host}` }), 200);

  assert.equal((await store.listProfiles()).length, before, 'no blocked request created a profile');
});

test('device fingerprints are imported, listed, used for a profile and removed over the API', async () => {
  const page = await fetch(base + '/collect');
  assert.equal(page.status, 200);
  assert.match(await page.text(), /Proteus fingerprint collector/);

  const reading = {
    format: 'proteus-fingerprint', version: 1, collectedAt: '2026-11-16T12:00:00.000Z', label: 'Test phone',
    secureContext: true,
    userAgent: 'Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Mobile Safari/537.36',
    platform: 'Linux armv81', vendor: 'Google Inc.',
    uaData: { brands: [{ brand: 'Chromium', version: '141' }], fullVersionList: [], mobile: true, platform: 'Android',
              platformVersion: '16.0.0', architecture: '', bitness: '', model: 'Pixel 9', uaFullVersion: '141.0.7390.70', wow64: false },
    hardwareConcurrency: 8, deviceMemory: 8, maxTouchPoints: 5,
    screen: { width: 412, height: 923, availWidth: 412, availHeight: 923, colorDepth: 24 },
    devicePixelRatio: 2.625, innerWidth: 412, innerHeight: 785,
    webgl: { vendor: 'Google Inc. (ARM)', renderer: 'ANGLE (ARM, Mali-G715, OpenGL ES 3.2)' },
    webgpu: null, voices: [], fonts: [],
  };
  const added = await api('POST', '/api/fingerprints', reading);
  assert.equal(added.status, 201);
  assert.equal(added.body.os, 'android');
  assert.equal(added.body.label, 'Test phone');
  assert.match(added.body.device, /Pixel 9/);

  const listed = await api('GET', '/api/fingerprints');
  assert.equal(listed.body.length, 1);
  assert.ok(!('collected' in listed.body[0]), 'lists carry a summary, not every value');
  assert.equal((await api('GET', `/api/fingerprints/${added.body.id}`)).body.collected.uaData.model, 'Pixel 9');

  const profile = await api('POST', '/api/profiles', { name: 'From a real phone', fingerprintId: added.body.id });
  assert.equal(profile.status, 201);
  assert.equal(profile.body.uaData.model, 'Pixel 9');
  assert.equal(profile.body.mobile.viewHeight, 785);
  assert.ok(!('fingerprintId' in profile.body));

  assert.equal((await api('POST', '/api/fingerprints', { format: 'nope' })).status, 400);
  assert.equal((await api('POST', '/api/profiles', { fingerprintId: 7 })).status, 400);
  assert.equal((await api('POST', '/api/profiles', { fingerprintId: '00000000-0000-4000-8000-000000000000' })).status, 404);
  // Another site's page cannot plant a fingerprint.
  assert.equal(await raw('POST', '/api/fingerprints',
      { Host: `127.0.0.1:${port}`, Origin: 'https://evil.example', 'Content-Type': 'application/json' }, JSON.stringify(reading)), 403);

  assert.equal((await api('DELETE', `/api/fingerprints/${added.body.id}`)).status, 204);
  assert.equal((await api('GET', '/api/fingerprints')).body.length, 0);
  await api('DELETE', `/api/profiles/${profile.body.id}`);
});
