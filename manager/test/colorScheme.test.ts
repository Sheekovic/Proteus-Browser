// A profile's choice between a light and a dark look, told to pages in place of the
// machine's setting.

import assert from 'node:assert/strict';
import { mkdtemp, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';

import { buildKernelConfig } from '../src/kernelConfig.ts';
import { Store } from '../src/store.ts';

test('a profile follows the machine until it states a look, and a copy keeps it', async () => {
  const dir = await mkdtemp(join(tmpdir(), 'proteus-scheme-'));
  try {
    const store = new Store(dir);
    const profile = await store.createProfile({ os: 'windows' });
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
