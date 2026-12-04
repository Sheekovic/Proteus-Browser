// The Widevine module, put beside the kernel.
//
// Google Chrome answers a page that asks for the Widevine key system
// (navigator.requestMediaKeySystemAccess('com.widevine.alpha', ...)); a Chromium build
// without the module says there is none, and that is one of the first things asked by
// a page that tells Chrome from Chromium. The kernel has the key system (patch 0046)
// and looks for the module in a folder WidevineCdm beside itself, laid out as Chrome's:
//
//   WidevineCdm/manifest.json
//   WidevineCdm/_platform_specific/win_x64/widevinecdm.dll     (linux_x64/libwidevinecdm.so)
//
// The module is Google's and is not Proteus's to pass on, so it does not come with a
// release. Google Chrome and Microsoft Edge both carry it, and nearly every Windows
// machine has one of them: the folder is copied from there before a profile starts.
// Where neither is installed nothing is copied and the kernel answers as before.
//
// What it gives: the key system is there, as in Chrome. What it does not: services
// that only play to a browser Google has signed (most paid video) still refuse.

import { cp, mkdir, readdir, readFile, rename, rm, stat } from 'node:fs/promises';
import { dirname, join } from 'node:path';

const FOLDER = 'WidevineCdm';

/** Where the module lies inside a WidevineCdm folder, for this system. */
export function modulePath(platform: NodeJS.Platform = process.platform, arch: string = process.arch): string | undefined {
  const cpu = arch === 'x64' ? 'x64' : arch === 'arm64' ? 'arm64' : undefined;
  if (cpu === undefined) return undefined;
  if (platform === 'win32') return join('_platform_specific', `win_${cpu}`, 'widevinecdm.dll');
  if (platform === 'linux') return join('_platform_specific', `linux_${cpu}`, 'libwidevinecdm.so');
  return undefined;
}

/** A dotted version as numbers, for comparing; a name that is no version sorts first. */
function versionKey(name: string): number[] {
  return /^\d+(\.\d+)*$/.test(name) ? name.split('.').map(Number) : [-1];
}
function newer(a: string, b: string): number {
  const x = versionKey(a), y = versionKey(b);
  for (let i = 0; i < Math.max(x.length, y.length); i++) if ((x[i] ?? 0) !== (y[i] ?? 0)) return (x[i] ?? 0) - (y[i] ?? 0);
  return 0;
}

/**
 * Folders that may hold a browser's Widevine module on this system: under each
 * version of an installed Chrome or Edge, and where those browsers keep a newer one
 * they fetched. Only folders named here are ever looked into.
 */
export function browserFolders(platform: NodeJS.Platform = process.platform, env: NodeJS.ProcessEnv = process.env): string[] {
  if (platform === 'win32') {
    const roots = [env.PROGRAMFILES, env['PROGRAMFILES(X86)'], env.LOCALAPPDATA].filter((root): root is string => typeof root === 'string' && root !== '');
    const folders: string[] = [];
    for (const root of roots) {
      folders.push(join(root, 'Google', 'Chrome', 'Application'), join(root, 'Microsoft', 'Edge', 'Application'));
    }
    if (env.LOCALAPPDATA) {
      folders.push(join(env.LOCALAPPDATA, 'Google', 'Chrome', 'User Data', FOLDER), join(env.LOCALAPPDATA, 'Microsoft', 'Edge', 'User Data', FOLDER));
    }
    return folders;
  }
  if (platform === 'linux') {
    const folders = ['/opt/google/chrome', '/opt/microsoft/msedge'];
    if (env.HOME) folders.push(join(env.HOME, '.config', 'google-chrome', FOLDER), join(env.HOME, '.config', 'microsoft-edge', FOLDER));
    return folders;
  }
  return [];
}

/** A WidevineCdm folder that holds a module for this system, with the version its manifest states. */
export interface FoundModule { folder: string; version: string }

async function readModule(folder: string, inside: string): Promise<FoundModule | undefined> {
  try {
    const manifest = JSON.parse(await readFile(join(folder, 'manifest.json'), 'utf8')) as { version?: unknown };
    if (typeof manifest.version !== 'string' || !/^\d+(\.\d+)*$/.test(manifest.version)) return undefined;
    if (!(await stat(join(folder, inside))).isFile()) return undefined;
    return { folder, version: manifest.version };
  } catch {
    return undefined;
  }
}

/**
 * The newest Widevine module an installed browser has, or undefined. A browser's
 * folder holds either the module's folder itself, or one folder for each version of
 * the browser (or of the module) with it inside.
 */
export async function findInstalledModule(platform: NodeJS.Platform = process.platform, env: NodeJS.ProcessEnv = process.env,
                                          arch: string = process.arch): Promise<FoundModule | undefined> {
  const inside = modulePath(platform, arch);
  if (inside === undefined) return undefined;
  const found: FoundModule[] = [];
  for (const root of browserFolders(platform, env)) {
    const candidates = [root, join(root, FOLDER)];
    try {
      for (const entry of await readdir(root, { withFileTypes: true })) {
        if (entry.isDirectory() && /^\d+(\.\d+)*$/.test(entry.name)) candidates.push(join(root, entry.name), join(root, entry.name, FOLDER));
      }
    } catch { /* not installed here */ }
    for (const candidate of candidates) {
      const module = await readModule(candidate, inside);
      if (module) found.push(module);
    }
  }
  found.sort((a, b) => newer(a.version, b.version));
  return found.at(-1);
}

/**
 * Sees to it that the kernel at `kernelPath` has a Widevine module beside it, copied
 * from an installed browser when it has none or an older one. Tells what it did;
 * never throws: a kernel without the module starts as it always did.
 */
export async function provideWidevine(kernelPath: string, platform: NodeJS.Platform = process.platform, env: NodeJS.ProcessEnv = process.env,
                                      arch: string = process.arch): Promise<'there' | 'copied' | 'none'> {
  const inside = modulePath(platform, arch);
  if (inside === undefined) return 'none';
  const target = join(dirname(kernelPath), FOLDER);
  try {
    const have = await readModule(target, inside);
    const installed = await findInstalledModule(platform, env, arch);
    if (!installed || (have && newer(installed.version, have.version) <= 0)) return have ? 'there' : 'none';
    // Into a folder of its own first, so that a copy cut short leaves the old one whole.
    const fresh = target + '.new';
    await rm(fresh, { recursive: true, force: true });
    await mkdir(join(fresh, dirname(inside)), { recursive: true });
    await cp(join(installed.folder, 'manifest.json'), join(fresh, 'manifest.json'));
    await cp(join(installed.folder, inside), join(fresh, inside));
    for (const extra of ['LICENSE', inside + '.sig']) await cp(join(installed.folder, extra), join(fresh, extra)).catch(() => {});
    // The old one is moved away whole and not deleted file by file: while a running
    // kernel has the module open the move fails, and the old folder stays as it was.
    const old = target + '.old';
    await rm(old, { recursive: true, force: true });
    if (have) await rename(target, old); else await rm(target, { recursive: true, force: true });
    await rename(fresh, target);
    await rm(old, { recursive: true, force: true }).catch(() => {});
    return 'copied';
  } catch {
    return (await readModule(target, inside)) ? 'there' : 'none';
  }
}

const asked = new Map<string, Promise<'there' | 'copied' | 'none'>>();

/** The same, once for each kernel while the manager runs. */
export function widevineFor(kernelPath: string): Promise<'there' | 'copied' | 'none'> {
  let answer = asked.get(kernelPath);
  if (!answer) { answer = provideWidevine(kernelPath); asked.set(kernelPath, answer); }
  return answer;
}
