// A profile's choice between a light and a dark look, told to pages in place of the
// machine's setting.

import assert from 'node:assert/strict';
import { mkdtemp, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';

import { buildKernelConfig } from '../src/kernelConfig.ts';
import { Store } from '../src/store.ts';

test('a new profile is light; one left to the machine tells the kernel nothing; a copy keeps its look', async () => {
  const dir = await mkdtemp(join(tmpdir(), 'proteus-scheme-'));
  try {
    const store = new Store(dir);
    // A new profile is light, the commoner choice, and not what this machine is set to.
    const fresh = await store.createProfile({ os: 'windows' });
    assert.equal(fresh.colorScheme, 'light');
    assert.equal(buildKernelConfig(fresh).colorScheme, 'light');

    const profile = await store.createProfile({ os: 'windows', colorScheme: '' });
    assert.equal(profile.colorScheme, '');
    assert.equal('colorScheme' in buildKernelConfig(profile), false, 'nothing is told to the kernel');

    const dark = await store.updateProfile(profile.id, { colorScheme: 'dark' });
    assert.equal(buildKernelConfig(dark).colorScheme, 'dark');
    assert.equal((await store.duplicateProfile(dark.id)).colorScheme, 'dark');

    const light = await store.createProfile({ os: 'android', colorScheme: 'light' });
    assert.equal(buildKernelConfig(light).colorScheme, 'light');

    await assert.rejects(store.updateProfile(profile.id, { colorScheme: 'sepia' as 'dark' }), /colorScheme/);
    const back = await store.updateProfile(profile.id, { colorScheme: '' });
    assert.equal('colorScheme' in buildKernelConfig(back), false);
  } finally {
    await rm(dir, { recursive: true, force: true });
  }
});
