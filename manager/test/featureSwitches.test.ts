import assert from 'node:assert/strict';
import { mkdtemp, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { after, before, test } from 'node:test';
import { buildKernelArgs, CHROME_ONLY_FEATURES, CHROMIUM_ONLY_FEATURES, mergeFeatureSwitches, NO_REDUCED_MOTION } from '../src/kernelConfig.ts';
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
