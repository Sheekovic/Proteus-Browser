import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { existsSync } from 'node:fs';
import { mkdir, mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';

import { setCookies } from '../src/browserControl.ts';
import { chromeExecutable, chromeUserDataDir, copyFromChrome, isProfileDir, listChromeProfiles, RealChromeError } from '../src/realChrome.ts';

test('only a Chrome profile folder\'s name is taken, nothing that could leave the folder', () => {
  for (const dir of ['Default', 'Profile 1', 'Profile 12']) assert.ok(isProfileDir(dir), dir);
  for (const dir of ['..', '../Default', 'Default/..', 'Profile 1\\..', 'System Profile', 'Guest Profile', '', 3, null]) {
    assert.ok(!isProfileDir(dir), String(dir));
  }
});

test('Chrome\'s profiles are listed from its Local State, the default one first', async () => {
  const dir = await mkdtemp(join(tmpdir(), 'proteus-chrome-list-'));
  try {
    await writeFile(join(dir, 'Local State'), JSON.stringify({ profile: { info_cache: {
      'Profile 2': { name: 'Work' }, Default: { name: 'Person 1' }, 'Profile 1': { name: '' }, Gone: { name: 'x' }, 'Profile 9': { name: 'No folder' },
    } } }));
    for (const name of ['Default', 'Profile 1', 'Profile 2', 'Gone']) await mkdir(join(dir, name));
    assert.deepEqual(await listChromeProfiles(dir), [
      { dir: 'Default', name: 'Person 1' }, { dir: 'Profile 1', name: 'Profile 1' }, { dir: 'Profile 2', name: 'Work' },
    ]);
    assert.deepEqual(await listChromeProfiles(join(dir, 'nothing')), []);
  } finally {
    await rm(dir, { recursive: true, force: true });
  }
});

test('Chrome\'s folder is looked for where each system keeps it', () => {
  assert.equal(chromeUserDataDir('win32', { LOCALAPPDATA: join(tmpdir(), 'no-such-folder-here') }), undefined);
  assert.equal(chromeUserDataDir('linux', { HOME: join(tmpdir(), 'no-such-home') }), undefined);
});

test('a profile that is not Chrome\'s is refused before anything is read', async () => {
  await assert.rejects(copyFromChrome('../x', tmpdir(), { cookies: true, history: true, bookmarks: true }, { userDataDir: tmpdir() }), RealChromeError);
  await assert.rejects(copyFromChrome('Profile 77', tmpdir(), { cookies: false, history: true, bookmarks: false }, { userDataDir: tmpdir() }),
      /no profile "Profile 77"/);
});

// With Google Chrome on this machine: a throwaway Chrome profile (never the user's
// own) is given a cookie and a page, and they are brought into a profile's folder.
test('cookies, history and bookmarks come from a Chrome profile, the cookies as Chrome decrypts them', { skip: chromeExecutable() === undefined && 'Google Chrome is not installed here' }, async () => {
  const executable = chromeExecutable() as string;
  const chrome = await mkdtemp(join(tmpdir(), 'proteus-fake-chrome-'));
  const target = await mkdtemp(join(tmpdir(), 'proteus-fake-profile-'));
  try {
    const child = spawn(executable, ['--headless=new', `--user-data-dir=${chrome}`, '--remote-debugging-port=0', '--no-first-run', 'about:blank'], { stdio: 'ignore' });
    const exited = new Promise((done) => child.once('exit', done));
    let port = 0;
    for (let i = 0; i < 150 && !port; i++) {
      try { port = Number((await readFile(join(chrome, 'DevToolsActivePort'), 'utf8')).split('\n')[0]); } catch { await new Promise((done) => setTimeout(done, 150)); }
    }
    assert.ok(port > 0, 'the throwaway Chrome answers');
    await setCookies(`http://127.0.0.1:${port}`, [{ name: 'brought', value: 'yes', domain: 'example.com', path: '/', secure: true, httpOnly: true,
      expires: Math.floor(Date.now() / 1000) + 86400 }]);
    await writeFile(join(chrome, 'Default', 'Bookmarks'), JSON.stringify({ roots: {}, version: 1 }));
    const { webSocketDebuggerUrl } = await (await fetch(`http://127.0.0.1:${port}/json/version`)).json() as { webSocketDebuggerUrl: string };
    const socket = new WebSocket(webSocketDebuggerUrl);
    await new Promise((done) => socket.addEventListener('open', done));
    socket.send(JSON.stringify({ id: 1, method: 'Browser.close' }));  // As a user closes it: the cookies are written.
    await exited;

    const result = await copyFromChrome('Default', target, { cookies: true, history: true, bookmarks: true }, { userDataDir: chrome, executable });
    assert.deepEqual(result.cookies.filter((cookie) => cookie.name === 'brought').map((cookie) => [cookie.value, cookie.domain, cookie.httpOnly]),
        [['yes', 'example.com', true]]);
    assert.equal(result.bookmarks, true);
    assert.ok(existsSync(join(target, 'Default', 'Bookmarks')));
    assert.equal(result.history, existsSync(join(target, 'Default', 'History')));
  } finally {
    await rm(chrome, { recursive: true, force: true, maxRetries: 10, retryDelay: 300 });
    await rm(target, { recursive: true, force: true, maxRetries: 10, retryDelay: 300 });
  }
});
