// Each surface's modes: the real set is kept through every way a profile is edited,
// and the time zone and languages can be left to this computer while the proxy is
// matched (one mode model per field).

import assert from 'node:assert/strict';
import { mkdtemp, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';

import { borrowedLists } from '../src/hostLists.ts';
import { buildKernelArgs, buildKernelConfig } from '../src/kernelConfig.ts';
import { TOOLS } from '../src/mcp.ts';
import { NO_BLOCK, NO_REAL } from '../src/profile.ts';
import { toProfileInput } from '../src/profileInput.ts';
import { withProxyExit } from '../src/proxyExit.ts';
import { Store } from '../src/store.ts';

test('an edit through the API, the bulk editor or MCP keeps the real set', async () => {
  // The profile window saves its Real choices this way; they were dropped before.
  assert.deepEqual(toProfileInput({ real: { screen: true }, block: { canvas: true }, nonsense: 1 }),
      { real: { screen: true }, block: { canvas: true } });
  const dir = await mkdtemp(join(tmpdir(), 'proteus-real-'));
  try {
    const store = new Store(dir);
    const profile = await store.createProfile({ name: 'r', os: 'windows' });
    const edited = await store.updateProfile(profile.id, toProfileInput({ real: { screen: true, timezone: true } }));
    assert.deepEqual([edited.real.screen, edited.real.timezone, edited.real.fonts], [true, true, false]);
  } finally {
    await rm(dir, { recursive: true, force: true });
  }
  // An assistant may set both sets: every surface is in the tool's schema.
  const schema = TOOLS.find((tool) => tool.name === 'update_profile')!.inputSchema as any;
  assert.deepEqual(Object.keys(schema.properties.real.properties).sort(), Object.keys(NO_REAL).sort());
  assert.deepEqual(Object.keys(schema.properties.block.properties).sort(), Object.keys(NO_BLOCK).sort());
});

test('a time zone and languages left real are this computer\'s, even with the proxy matched', async () => {
  const dir = await mkdtemp(join(tmpdir(), 'proteus-real-'));
  try {
    const store = new Store(dir);
    const made = await store.createProfile({ name: 'r', os: 'windows', matchProxy: true });
    const exit = { ip: '203.0.113.7', timezone: 'Europe/Berlin', country: 'DE', latitude: 52.5, longitude: 13.4 } as any;
    // Protected: the exit's place.
    const matched = withProxyExit(made, exit);
    const config = buildKernelConfig(matched);
    assert.equal(config.timezone, 'Europe/Berlin');
    assert.ok(Array.isArray(config.languages) && (config.languages as string[])[0].startsWith('de'));
    assert.ok(buildKernelArgs(matched, { userDataDir: 'u', configFile: 'c' }, []).some((arg) => arg.startsWith('--lang=de')));
    // Real: neither is given to the kernel, which then reports the machine's; the
    // position still follows the exit, a field of its own.
    const real = { ...matched, real: { ...NO_REAL, timezone: true, languages: true } };
    const left = buildKernelConfig(real);
    assert.deepEqual([left.timezone, left.languages], [undefined, undefined]);
    assert.ok(left.geolocation, 'the position is still the exit\'s');
    assert.ok(!buildKernelArgs(real, { userDataDir: 'u', configFile: 'c' }, []).some((arg) => arg.startsWith('--lang=')));
    // Nor are the machine's languages saved in the profile, or they would stay.
    assert.deepEqual(borrowedLists({ ...made, voices: [{ name: 'v', lang: 'en-US', local: true, default: true }], real: real.real }), []);
    assert.deepEqual(borrowedLists({ ...made, voices: [{ name: 'v', lang: 'en-US', local: true, default: true }] }), ['languages']);
  } finally {
    await rm(dir, { recursive: true, force: true });
  }
});
