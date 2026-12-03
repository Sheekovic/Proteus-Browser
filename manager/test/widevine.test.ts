import assert from 'node:assert/strict';
import { mkdir, mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { findInstalledModule, modulePath, provideWidevine } from '../src/widevine.ts';

/** A browser's WidevineCdm folder for 64-bit Windows, stating `version`. */
async function moduleFolder(folder: string, version: string): Promise<void> {
  const inside = modulePath('win32', 'x64')!;
  await mkdir(join(folder, dirname(inside)), { recursive: true });
  await writeFile(join(folder, 'manifest.json'), JSON.stringify({ name: 'WidevineCdm', version }));
  await writeFile(join(folder, inside), 'module ' + version);
  await writeFile(join(folder, 'LICENSE'), 'licence');
}

test('the Widevine module is found in an installed browser and put beside the kernel', async () => {
  const root = await mkdtemp(join(tmpdir(), 'proteus-widevine-'));
  try {
    const env = { PROGRAMFILES: join(root, 'pf'), 'PROGRAMFILES(X86)': join(root, 'pf86'), LOCALAPPDATA: join(root, 'local') };
    const kernel = join(root, 'kernel', 'chrome.exe');
    await mkdir(dirname(kernel), { recursive: true });
    const beside = join(root, 'kernel', 'WidevineCdm');
    const inside = modulePath('win32', 'x64')!;

    // No browser installed: nothing is found, nothing is put there.
    assert.equal(await findInstalledModule('win32', env, 'x64'), undefined);
    assert.equal(await provideWidevine(kernel, 'win32', env, 'x64'), 'none');

    // Chrome carries one under its version; Edge keeps a newer one it fetched.
    await moduleFolder(join(env.PROGRAMFILES, 'Google', 'Chrome', 'Application', '158.0.8127.89', 'WidevineCdm'), '4.10.2891.0');
    await moduleFolder(join(env.LOCALAPPDATA, 'Microsoft', 'Edge', 'User Data', 'WidevineCdm', '4.10.3112.0'), '4.10.3112.0');
    // A folder without the module for this system is not one.
    await mkdir(join(env['PROGRAMFILES(X86)'], 'Microsoft', 'Edge', 'Application', '158.0.1.2', 'WidevineCdm'), { recursive: true });
    await writeFile(join(env['PROGRAMFILES(X86)'], 'Microsoft', 'Edge', 'Application', '158.0.1.2', 'WidevineCdm', 'manifest.json'), JSON.stringify({ version: '9.9.9.9' }));

    assert.equal((await findInstalledModule('win32', env, 'x64'))?.version, '4.10.3112.0', 'the newest whole one');
    assert.equal(await provideWidevine(kernel, 'win32', env, 'x64'), 'copied');
    assert.equal(JSON.parse(await readFile(join(beside, 'manifest.json'), 'utf8')).version, '4.10.3112.0');
    assert.equal(await readFile(join(beside, inside), 'utf8'), 'module 4.10.3112.0');
    assert.equal(await readFile(join(beside, 'LICENSE'), 'utf8'), 'licence');

    // Already the newest: left as it is. Still there when the browsers are gone.
    assert.equal(await provideWidevine(kernel, 'win32', env, 'x64'), 'there');
    await rm(env.LOCALAPPDATA, { recursive: true });
    assert.equal(await provideWidevine(kernel, 'win32', env, 'x64'), 'there', 'an older installed one does not replace it');
    assert.equal(JSON.parse(await readFile(join(beside, 'manifest.json'), 'utf8')).version, '4.10.3112.0');

    // Systems and processors without a module to look for.
    assert.equal(modulePath('darwin', 'arm64'), undefined);
    assert.equal(modulePath('win32', 'ia32'), undefined);
    assert.equal(await provideWidevine(kernel, 'darwin', env, 'arm64'), 'none');
  } finally {
    await rm(root, { recursive: true, force: true });
  }
});
