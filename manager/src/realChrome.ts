// Bringing what the user has in their own Google Chrome into a profile: its cookies,
// its history and its bookmarks, when they ask for it.
//
// History and bookmarks are files that are not encrypted, and the kernel is the same
// Chrome underneath, so they are copied as they are. Cookies are encrypted with a key
// only that Chrome can open (on Windows, since Chrome 127, one bound to Google Chrome's
// own program by its elevation service). So the user's Chrome reads them itself: a
// copy of the chosen Chrome profile is opened by that Chrome, without a window, and
// asked for its cookies over its DevTools protocol. The copy is deleted afterwards and
// the user's own Chrome folder is only read. Chrome locks these files while it runs,
// so it has to be closed first; the error says so.

import { spawn } from 'node:child_process';
import { existsSync } from 'node:fs';
import { copyFile, mkdir, mkdtemp, readFile, rm } from 'node:fs/promises';
import { homedir, tmpdir } from 'node:os';
import { join } from 'node:path';

import { type Cookie, getCookies } from './browserControl.ts';

export class RealChromeError extends Error {}

/** What may be brought from the user's Chrome. */
export interface CopyChoice {
  cookies: boolean;
  history: boolean;
  bookmarks: boolean;
}

export interface ChromeProfile {
  /** Its folder in Chrome's user data folder ("Default", "Profile 1", ...). */
  dir: string;
  /** The name Chrome shows for it. */
  name: string;
}

/** Google Chrome's user data folder on this system, or undefined when there is none. */
export function chromeUserDataDir(platform: NodeJS.Platform = process.platform, env: NodeJS.ProcessEnv = process.env): string | undefined {
  const home = env.HOME ?? env.USERPROFILE ?? homedir();
  const candidates = platform === 'win32' ? [env.LOCALAPPDATA ? join(env.LOCALAPPDATA, 'Google', 'Chrome', 'User Data') : '']
    : platform === 'darwin' ? [join(home, 'Library', 'Application Support', 'Google', 'Chrome')]
    : [join(env.XDG_CONFIG_HOME ?? join(home, '.config'), 'google-chrome')];
  return candidates.find((dir) => dir !== '' && existsSync(join(dir, 'Local State')));
}

/** Google Chrome's program on this system, or undefined. */
export function chromeExecutable(platform: NodeJS.Platform = process.platform, env: NodeJS.ProcessEnv = process.env): string | undefined {
  const candidates = platform === 'win32'
    ? [env.PROGRAMFILES, env['PROGRAMFILES(X86)'], env.LOCALAPPDATA].filter((dir): dir is string => !!dir)
        .map((dir) => join(dir, 'Google', 'Chrome', 'Application', 'chrome.exe'))
    : platform === 'darwin' ? ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome']
    : ['/opt/google/chrome/chrome', '/usr/bin/google-chrome-stable', '/usr/bin/google-chrome'];
  return candidates.find((path) => existsSync(path));
}

/** The profiles of the user's Chrome, as its Local State lists them. */
export async function listChromeProfiles(userDataDir = chromeUserDataDir()): Promise<ChromeProfile[]> {
  if (userDataDir === undefined) return [];
  let state: { profile?: { info_cache?: Record<string, { name?: unknown }> } };
  try {
    state = JSON.parse(await readFile(join(userDataDir, 'Local State'), 'utf8'));
  } catch {
    return [];
  }
  return Object.entries(state.profile?.info_cache ?? {})
    .filter(([dir]) => isProfileDir(dir) && existsSync(join(userDataDir, dir)))
    .map(([dir, info]) => ({ dir, name: typeof info.name === 'string' && info.name !== '' ? info.name : dir }))
    .sort((a, b) => (a.dir === 'Default' ? -1 : b.dir === 'Default' ? 1 : a.dir.localeCompare(b.dir, 'en', { numeric: true })));
}

/** A Chrome profile folder's name, and nothing that could leave the user data folder. */
export function isProfileDir(dir: unknown): dir is string {
  return typeof dir === 'string' && /^(Default|Profile \d+)$/.test(dir);
}

/** Copies a file, saying plainly when Chrome holds it. false when there is no such file. */
async function copyIfThere(from: string, to: string): Promise<boolean> {
  if (!existsSync(from)) return false;
  await mkdir(join(to, '..'), { recursive: true });
  try {
    await copyFile(from, to);
  } catch (error) {
    const code = (error as NodeJS.ErrnoException).code;
    if (code === 'EBUSY' || code === 'EPERM' || code === 'EACCES') {
      throw new RealChromeError('Google Chrome is open and holds its files. Close every Chrome window (and Chrome in the tray), then try again.');
    }
    throw error;
  }
  return true;
}

export interface CopyResult {
  cookies: Cookie[];
  history: boolean;
  bookmarks: boolean;
}

/**
 * Reads what was chosen from one profile of the user's Chrome. History and bookmarks
 * are written into `targetUserDataDir` (a profile's browser folder, while it is not
 * running); the cookies are returned, for the profile's browser to take in.
 */
export async function copyFromChrome(sourceProfile: string, targetUserDataDir: string, choice: CopyChoice, options: {
  userDataDir?: string; executable?: string; timeoutMs?: number;
} = {}): Promise<CopyResult> {
  if (!isProfileDir(sourceProfile)) throw new RealChromeError(`"${String(sourceProfile)}" is not a Chrome profile`);
  const userDataDir = options.userDataDir ?? chromeUserDataDir();
  if (userDataDir === undefined) throw new RealChromeError('Google Chrome was not found on this computer.');
  const source = join(userDataDir, sourceProfile);
  if (!existsSync(source)) throw new RealChromeError(`Chrome has no profile "${sourceProfile}".`);

  const result: CopyResult = { cookies: [], history: false, bookmarks: false };
  const target = join(targetUserDataDir, 'Default');
  if (choice.history) {
    result.history = await copyIfThere(join(source, 'History'), join(target, 'History'));
    // A journal left from the profile's own last run belongs to its old history.
    await rm(join(target, 'History-journal'), { force: true });
  }
  if (choice.bookmarks) result.bookmarks = await copyIfThere(join(source, 'Bookmarks'), join(target, 'Bookmarks'));
  if (choice.cookies) result.cookies = await readChromeCookies(userDataDir, sourceProfile, options);
  return result;
}

/** The cookies of a Chrome profile, as that Chrome decrypts them, read from a copy of it. */
async function readChromeCookies(userDataDir: string, profile: string, options: { executable?: string; timeoutMs?: number }): Promise<Cookie[]> {
  const executable = options.executable ?? chromeExecutable();
  if (executable === undefined) throw new RealChromeError('Google Chrome was not found on this computer.');
  const cookieFile = [join(userDataDir, profile, 'Network', 'Cookies'), join(userDataDir, profile, 'Cookies')].find((path) => existsSync(path));
  if (cookieFile === undefined) return [];

  const copy = await mkdtemp(join(tmpdir(), 'proteus-chrome-'));
  try {
    // The key the cookies are encrypted with is in Local State.
    await copyIfThere(join(userDataDir, 'Local State'), join(copy, 'Local State'));
    await copyIfThere(cookieFile, join(copy, profile, 'Network', 'Cookies'));
    await copyIfThere(join(userDataDir, profile, 'Preferences'), join(copy, profile, 'Preferences'));
    const child = spawn(executable, [
      '--headless=new', `--user-data-dir=${copy}`, `--profile-directory=${profile}`, '--remote-debugging-port=0',
      '--no-first-run', '--no-default-browser-check', '--disable-sync', '--disable-background-networking',
      '--disable-component-update', '--disable-extensions', 'about:blank',
    ], { stdio: 'ignore', windowsHide: true });
    const exited = new Promise<void>((done) => child.once('exit', () => done()));
    child.once('error', () => {});
    try {
      const port = await waitForPort(join(copy, 'DevToolsActivePort'), options.timeoutMs ?? 20000, exited);
      return await getCookies(`http://127.0.0.1:${port}`);
    } finally {
      child.kill();
      await Promise.race([exited, new Promise((done) => setTimeout(done, 5000))]);
    }
  } finally {
    await rm(copy, { recursive: true, force: true, maxRetries: 10, retryDelay: 300 }).catch(() => {});
  }
}

async function waitForPort(file: string, timeoutMs: number, exited: Promise<void>): Promise<number> {
  let gone = false;
  void exited.then(() => { gone = true; });
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline && !gone) {
    try {
      const port = Number((await readFile(file, 'utf8')).split('\n')[0]);
      if (Number.isInteger(port) && port > 0) return port;
    } catch {
      // Not written yet.
    }
    await new Promise((done) => setTimeout(done, 150));
  }
  throw new RealChromeError(gone ? 'Google Chrome ended before its cookies could be read.' : 'Google Chrome did not answer in time.');
}
