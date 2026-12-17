import assert from 'node:assert/strict';
import { mkdtemp, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { after, before, test } from 'node:test';
import { buildKernelArgs, buildKernelConfig, CHROME_ONLY_FEATURES, CHROMIUM_ONLY_FEATURES, FINE_CLOCK, mergeFeatureSwitches, NO_REDUCED_MOTION } from '../src/kernelConfig.ts';
import { Store } from '../src/store.ts';

let dir: string;
let store: Store;
before(async () => {
  dir = await mkdtemp(join(tmpdir(), 'proteus-switches-'));
  store = new Store(dir);
});
after(async () => { await rm(dir, { recursive: true, force: true }); });

const all = (args: readonly string[], name: string) => args.filter((arg) => arg.startsWith(`${name}=`));
const list = (args: readonly string[], name: string) => all(args, name)[0]?.slice(name.length + 1).split(',') ?? [];

test('a list switch among the extra arguments joins the manager\'s and does not replace it', async () => {
  const profile = await store.createProfile({ os: 'windows' });
  const args = buildKernelArgs(profile, { userDataDir: 'u', configFile: 'c' },
                               ['--disable-features=Translate,MyOwn', '--enable-features=Another', '--lang=de']);
  assert.equal(all(args, '--disable-features').length, 1, 'given once');
  assert.equal(all(args, '--enable-features').length, 1);
  for (const feature of CHROMIUM_ONLY_FEATURES) assert.ok(list(args, '--disable-features').includes(feature), feature);
  assert.ok(list(args, '--disable-features').includes('MyOwn'));
  for (const feature of CHROME_ONLY_FEATURES) assert.ok(list(args, '--enable-features').includes(feature), feature);
  assert.ok(list(args, '--enable-features').includes('Another'));
  assert.ok(args.includes('--lang=de'), 'other extra arguments stay');
});

test('what is asked for by hand wins where the two lists disagree', () => {
  const merged = mergeFeatureSwitches(['--enable-features=A,B', '--disable-features=C', '--x', '--disable-features=B', '--enable-features=C:p/1']);
  assert.deepEqual(merged, ['--enable-features=A,C:p/1', '--disable-features=B', '--x']);
  assert.deepEqual(mergeFeatureSwitches(['--a', '--b=1']), ['--a', '--b=1'], 'nothing to merge');
  assert.deepEqual(mergeFeatureSwitches(['--enable-blink-features=X', '--enable-blink-features=Y']), ['--enable-blink-features=X,Y']);
});

test('a profile does not ask pages to keep still, unless asked to by hand', async () => {
  const profile = await store.createProfile({ os: 'windows' });
  assert.ok(buildKernelArgs(profile, { userDataDir: 'u', configFile: 'c' }, []).includes(NO_REDUCED_MOTION));
  const phone = await store.createProfile({ os: 'android' });
  assert.ok(buildKernelArgs(phone, { userDataDir: 'u', configFile: 'c' }, []).includes(NO_REDUCED_MOTION));
});

test('on Windows a profile keeps the fine page clock, even on a virtual server', async () => {
  const profile = await store.createProfile({ os: 'windows' });
  assert.ok(buildKernelArgs(profile, { userDataDir: 'u', configFile: 'c', hostPlatform: 'win32' }, []).includes(FINE_CLOCK));
  const phone = await store.createProfile({ os: 'android' });
  assert.ok(buildKernelArgs(phone, { userDataDir: 'u', configFile: 'c', hostPlatform: 'win32' }, []).includes(FINE_CLOCK));
  assert.ok(!buildKernelArgs(profile, { userDataDir: 'u', configFile: 'c', hostPlatform: 'linux' }, []).includes(FINE_CLOCK));
});

test('blocked surfaces are switched off for the kernel, and only those', async () => {
  const open = await store.createProfile({ os: 'windows' });
  assert.deepEqual(open.block, { canvas: false, audio: false, webgl: false, webgpu: false, location: false, media: false });
  const openArgs = buildKernelArgs(open, { userDataDir: 'u', configFile: 'c' }, []);
  assert.ok(!openArgs.includes('--disable-webgl'));
  assert.ok(!list(openArgs, '--disable-features').includes('WebGPUService'));
  const openConfig = buildKernelConfig(open);
  assert.equal(openConfig.canvasBlock, undefined);
  assert.equal(openConfig.audioBlock, undefined);

  const shut = await store.createProfile({ os: 'windows', block: { canvas: true, audio: true, webgl: true, webgpu: true, location: true, media: true } });
  const args = buildKernelArgs(shut, { userDataDir: 'u', configFile: 'c' }, []);
  assert.ok(args.includes('--disable-webgl') && args.includes('--disable-webgl2'));
  assert.ok(list(args, '--disable-features').includes('WebGPUService'));
  const config = buildKernelConfig(shut);
  assert.equal(config.canvasBlock, true);
  assert.equal(config.audioBlock, true);

  // A set that names only some surfaces leaves the others as they were.
  const some = await store.createProfile({ os: 'windows', block: { canvas: true } as never });
  assert.deepEqual(some.block, { canvas: true, audio: false, webgl: false, webgpu: false, location: false, media: false });
  const more = await store.updateProfile(some.id, { block: { media: true } as never });
  assert.deepEqual(more.block, { ...some.block, media: true });
  await assert.rejects(store.createProfile({ os: 'windows', block: { canvas: 'yes' } as never }), /block must hold booleans/);
  await assert.rejects(store.createProfile({ os: 'windows', block: { camera: true } as never }), /block must hold booleans/);
  const copy = await store.duplicateProfile(shut.id);
  assert.deepEqual(copy.block, shut.block);
});

test('a surface left real has its kernel change switched off for that profile alone', async () => {
  const protectedOne = await store.createProfile({ os: 'macos' });
  assert.deepEqual(Object.values(protectedOne.real).filter(Boolean), [], 'nothing is real unless chosen');
  const before = buildKernelConfig(protectedOne);
  for (const key of ['webglVendor', 'hardwareConcurrency', 'screen', 'battery', 'connection', 'keepFocus', 'fonts']) {
    assert.notEqual(before[key], undefined, `${key} is given when protected`);
  }
  const everything = {
    webgl: true, webgpu: true, location: true, media: true, screen: true, hardware: true,
    fonts: true, voices: true, battery: true, connection: true, focus: true, surface: true,
  };
  const realOne = await store.updateProfile(protectedOne.id, { real: everything, geolocation: { latitude: 1, longitude: 2, accuracy: 50 } });
  const config = buildKernelConfig(realOne);
  for (const key of ['webglVendor', 'webglRenderer', 'webglCaps', 'webgpu', 'geolocation', 'mediaDevices', 'screen',
                     'hardwareConcurrency', 'deviceMemory', 'fonts', 'fontAliases', 'voices', 'battery', 'connection',
                     'keepFocus', 'hide', 'keepConstants', 'add']) {
    assert.equal(config[key], undefined, `${key} is left to the computer`);
  }
  // What the profile is stays: its identity and its noise.
  assert.equal(config.userAgent, realOne.userAgent);
  assert.equal(config.canvasNoise, realOne.noise.canvas);
  const args = buildKernelArgs(realOne, { userDataDir: 'u', configFile: 'c' }, []);
  assert.ok(!args.some((arg) => arg.startsWith('--window-size=') || arg.startsWith('--force-device-scale-factor=')), 'the window is Chrome\'s own');
  assert.ok(!args.some((arg) => arg.startsWith('--disable-blink-features=') || arg.startsWith('--enable-blink-features=')), 'no interfaces switched');

  // A phone keeps its screen: its pages are laid out in it.
  const phone = await store.createProfile({ os: 'android', real: { screen: true } as never });
  assert.notEqual(buildKernelConfig(phone).screen, undefined);
  assert.ok(buildKernelArgs(phone, { userDataDir: 'u', configFile: 'c' }, []).some((arg) => arg.startsWith('--window-size=')));

  // Named in part, the rest stays; a surface is not both real and blocked; copies keep it.
  const some = await store.createProfile({ os: 'windows', real: { fonts: true } as never });
  assert.equal(some.real.fonts, true);
  assert.equal(some.real.screen, false);
  await assert.rejects(store.createProfile({ os: 'windows', real: { fonts: 'yes' } as never }), /real must hold booleans/);
  await assert.rejects(store.createProfile({ os: 'windows', real: { webgl: true } as never, block: { webgl: true } as never }), /both real and blocked/);
  assert.deepEqual((await store.duplicateProfile(some.id)).real, some.real);
});
