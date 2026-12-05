// A profile on a Linux server: what a kernel built for Linux lacks of the claimed
// system, and a start without a screen.

import assert from 'node:assert/strict';
import { mkdtemp, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';

import { buildKernelArgs, NOT_ON_LINUX, POINTER_OF_A_MOUSE, withoutDisplay } from '../src/kernelConfig.ts';
import { Store } from '../src/store.ts';

const paths = { userDataDir: 'u', configFile: 'c' };
const switchedOn = (args: string[]) => args.filter((arg) => arg.startsWith('--enable-blink-features=')).map((arg) => arg.split('=')[1].split(','));

test('a Linux machine has no screen when nothing names one', () => {
  assert.equal(withoutDisplay('linux', {}), true);
  assert.equal(withoutDisplay('linux', { DISPLAY: ':0' }), false);
  assert.equal(withoutDisplay('linux', { WAYLAND_DISPLAY: 'wayland-0' }), false);
  assert.equal(withoutDisplay('win32', {}), false);
  assert.equal(withoutDisplay('darwin', {}), false);
});

test('on a Linux machine a profile of another system gets what Chrome has there and not on Linux', async () => {
  const dir = await mkdtemp(join(tmpdir(), 'proteus-serverhost-'));
  try {
    const store = new Store(dir);
    for (const os of ['windows', 'macos', 'android', 'ios'] as const) {
      const profile = await store.createProfile({ os });
      const lists = switchedOn(buildKernelArgs(profile, { ...paths, hostPlatform: 'linux' }, []));
      // One switch: a second one would take the first one's place.
      assert.equal(lists.length, 1, os);
      for (const feature of NOT_ON_LINUX) assert.ok(lists[0].includes(feature), `${os} ${feature}`);
      const elsewhere = switchedOn(buildKernelArgs(profile, { ...paths, hostPlatform: 'win32' }, [])).flat();
      for (const feature of NOT_ON_LINUX) assert.ok(!elsewhere.includes(feature), `${os} on Windows`);
      if (os === 'android') assert.ok(lists[0].includes('WebNFC'), 'what a phone has is still switched on');
    }
    const linux = await store.createProfile({ os: 'linux' });
    assert.deepEqual(switchedOn(buildKernelArgs(linux, { ...paths, hostPlatform: 'linux' }, [])), [], 'a Linux profile is what the kernel is');
  } finally {
    await rm(dir, { recursive: true, force: true });
  }
});

test('without a screen a profile starts without a window, and a computer keeps its mouse', async () => {
  const dir = await mkdtemp(join(tmpdir(), 'proteus-serverhost-'));
  try {
    const store = new Store(dir);
    const computer = await store.createProfile({ os: 'windows' });
    const phone = await store.createProfile({ os: 'android' });
    const count = (args: string[], what: string) => args.filter((arg) => arg === what).length;

    const usual = buildKernelArgs(computer, paths, []);
    assert.equal(count(usual, '--headless=new') + count(usual, POINTER_OF_A_MOUSE), 0, 'with a screen nothing changes');

    const server = buildKernelArgs(computer, { ...paths, noDisplay: true }, []);
    assert.equal(count(server, '--headless=new'), 1);
    assert.equal(count(server, POINTER_OF_A_MOUSE), 1);

    // Asked for by hand: not asked for twice, and the mouse is there all the same.
    const byHand = buildKernelArgs(computer, { ...paths, noDisplay: true }, ['--headless=new']);
    assert.equal(count(byHand, '--headless=new'), 1);
    assert.equal(count(byHand, POINTER_OF_A_MOUSE), 1);
    assert.equal(count(buildKernelArgs(computer, paths, ['--headless']), POINTER_OF_A_MOUSE), 1);

    // A phone has a finger, which its emulation gives it.
    const touch = buildKernelArgs(phone, { ...paths, noDisplay: true }, []);
    assert.equal(count(touch, '--headless=new'), 1);
    assert.equal(count(touch, POINTER_OF_A_MOUSE), 0);
  } finally {
    await rm(dir, { recursive: true, force: true });
  }
});
