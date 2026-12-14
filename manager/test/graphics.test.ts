// What a profile draws with on a machine without a graphics card.

import assert from 'node:assert/strict';
import { test } from 'node:test';

import { cardOfItsOwn, graphicsArgs, machineWithoutCard, withoutCard } from '../src/graphics.ts';
import { buildKernelArgs, buildKernelConfig } from '../src/kernelConfig.ts';
import { mkdtemp, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { Store } from '../src/store.ts';
import { ValidationError } from '../src/profile.ts';

test('a machine whose display adapters only show a picture has no card', () => {
  assert.equal(withoutCard(['Microsoft Basic Display Adapter']), true);
  assert.equal(withoutCard(['Microsoft Remote Display Adapter', 'Microsoft Basic Display Adapter']), true);
  assert.equal(withoutCard(['Microsoft Hyper-V Video']), true);
  assert.equal(withoutCard(['Red Hat QXL controller']), true);
  assert.equal(withoutCard(['Parsec Virtual Display Adapter']), true);
  assert.equal(withoutCard(['NVIDIA GeForce RTX 3060']), false);
  assert.equal(withoutCard(['AMD Radeon RX 5700']), false);
  assert.equal(withoutCard(['Intel(R) UHD Graphics 630']), false);
  assert.equal(withoutCard(['VMware SVGA 3D']), false, 'a virtual card that draws is a card');
  assert.equal(withoutCard(['Microsoft Remote Display Adapter', 'NVIDIA GeForce RTX 3060']), false,
      'a remote desktop into a machine with a card');
  assert.equal(withoutCard([]), false, 'no list tells nothing');
  assert.equal(withoutCard(['', '  ']), false);
});

test('only Windows is asked, and a question that fails means a card', async () => {
  const asked: string[] = [];
  const answer = (text: string) => async (program: string) => { asked.push(program); return text; };
  assert.equal(await machineWithoutCard('win32', answer('Microsoft Basic Display Adapter\r\nMicrosoft Remote Display Adapter\r\n')), true);
  assert.equal(await machineWithoutCard('win32', answer('NVIDIA GeForce RTX 3060\r\n')), false);
  assert.equal(await machineWithoutCard('win32', async () => { throw new Error('no powershell'); }), false);
  assert.equal(asked.length, 2);
  assert.equal(await machineWithoutCard('linux', answer('Microsoft Basic Display Adapter')), false);
  assert.equal(asked.length, 2, 'nobody is asked on Linux');
});

test('with a card the browser draws with it; without one, Windows draws with its own software Direct3D', async () => {
  assert.deepEqual(graphicsArgs(false, 'win32'), ['--enable-unsafe-swiftshader']);
  assert.deepEqual(graphicsArgs(true, 'win32'), ['--enable-unsafe-swiftshader', '--use-angle=d3d11-warp', '--ignore-gpu-blocklist']);
  assert.deepEqual(graphicsArgs(true, 'linux'), ['--enable-unsafe-swiftshader'], 'elsewhere the fallback is what there is');

  const dir = await mkdtemp(join(tmpdir(), 'proteus-graphics-'));
  try {
    const store = new Store(dir);
    assert.equal((await store.getSettings()).graphics, 'auto');
    assert.equal((await store.updateSettings({ graphics: 'software' })).graphics, 'software');
    await assert.rejects(store.updateSettings({ graphics: 'fast' as never }), ValidationError);
    const profile = await store.createProfile({ os: 'windows' });
    const paths = { userDataDir: 'u', configFile: 'c' };
    const drawn = (software: boolean) => buildKernelArgs(profile, { ...paths, softwareGraphics: software }, [])
        .filter((arg) => arg.startsWith('--use-angle=') || arg === '--ignore-gpu-blocklist').length;
    assert.equal(drawn(false), 0);
    assert.equal(drawn(true), process.platform === 'win32' ? 2 : 0);
  } finally {
    await rm(dir, { recursive: true, force: true });
  }
});

test('on a machine without a card, a profile left with the machine\'s card names its own', async () => {
  const dir = await mkdtemp(join(tmpdir(), 'proteus-graphics-'));
  try {
    const store = new Store(dir);
    const made = await store.createProfile({ os: 'windows' });
    const real = { ...made.real, webgl: true, webgpu: true };
    const profile = { ...made, real };
    assert.equal(cardOfItsOwn(profile, false), profile, 'with a card the machine\'s is a real one');
    const own = cardOfItsOwn(profile, true);
    assert.equal(own.real.webgl, false);
    assert.equal(own.real.webgpu, false);
    const config = buildKernelConfig(own);
    assert.equal(config.webglRenderer, made.webgl.renderer, 'not "Microsoft Basic Render Driver"');
    assert.ok(config.webglCaps, 'and the card\'s own extensions and limits');
    assert.deepEqual(config.webgpu, made.webgpu, 'and a WebGPU adapter');
    assert.equal(buildKernelConfig(profile).webglRenderer, undefined, 'where it was the machine\'s');

    const nameless = { ...profile, webgl: { vendor: '', renderer: '' }, webgpu: { vendor: '', architecture: '' } };
    assert.equal(cardOfItsOwn(nameless, true), nameless, 'a profile with no card of its own is left as it is');
    const plain = { ...made, real: { ...made.real, webgl: false, webgpu: false } };
    assert.equal(cardOfItsOwn(plain, true), plain);
  } finally {
    await rm(dir, { recursive: true, force: true });
  }
});
