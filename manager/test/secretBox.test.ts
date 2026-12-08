import assert from 'node:assert/strict';
import { mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';

import { type KeyGuard, SecretBox, SecretError, systemGuard } from '../src/secretBox.ts';
import { Store } from '../src/store.ts';

/** A guard that "protects" by reversing the bytes, and counts its calls. */
function fakeGuard(): KeyGuard & { calls: number } {
  const guard = {
    protection: 'dpapi' as const, calls: 0,
    protect: async (key: Buffer) => { guard.calls++; return Buffer.from(key).reverse(); },
    unprotect: async (stored: Buffer) => { guard.calls++; return Buffer.from(stored).reverse(); },
  };
  return guard;
}

test('a secret is sealed under the folder\'s key and opens again, also for a new box on the same folder', async () => {
  const dir = await mkdtemp(join(tmpdir(), 'proteus-secret-'));
  try {
    const guard = fakeGuard();
    const box = new SecretBox(dir, guard);
    const sealed = await box.seal('hunter2');
    assert.ok(SecretBox.isSealed(sealed));
    assert.ok(!sealed.includes('hunter2'));
    assert.notEqual(await box.seal('hunter2'), sealed, 'a new nonce each time');
    assert.equal(await box.open(sealed), 'hunter2');
    assert.equal(await box.seal(''), '');
    assert.equal(await box.open('plain'), 'plain');
    assert.equal(guard.calls, 1, 'the key is made once');
    const stored = JSON.parse(await readFile(join(dir, 'secret-key.json'), 'utf8'));
    assert.equal(stored.protection, 'dpapi');
    assert.equal(await new SecretBox(dir, fakeGuard()).open(sealed), 'hunter2');
    // Another folder's key does not open it.
    const other = await mkdtemp(join(tmpdir(), 'proteus-secret-other-'));
    await assert.rejects(new SecretBox(other, fakeGuard()).open(sealed), SecretError);
    await rm(other, { recursive: true, force: true });
  } finally {
    await rm(dir, { recursive: true, force: true });
  }
});

test('a proxy password is sealed in profile.json and open in the profile; an old plain one is sealed when read', async () => {
  const dir = await mkdtemp(join(tmpdir(), 'proteus-secret-store-'));
  try {
    const store = new Store(dir);
    store.secrets = new SecretBox(dir, fakeGuard());
    const proxy = { type: 'http' as const, host: '127.0.0.1', port: 8080, username: 'user', password: 'pa55word' };
    const profile = await store.createProfile({ os: 'windows', proxy });
    assert.equal(profile.proxy?.password, 'pa55word');
    const file = join(store.profileDir(profile.id), 'profile.json');
    assert.ok(!(await readFile(file, 'utf8')).includes('pa55word'));
    assert.equal((await store.getProfile(profile.id)).proxy?.password, 'pa55word');
    assert.equal((await store.listProfiles())[0].proxy?.password, 'pa55word');
    const changed = await store.updateProfile(profile.id, { proxy: { ...proxy, password: 'n3w' } });
    assert.equal(changed.proxy?.password, 'n3w');
    assert.ok(!(await readFile(file, 'utf8')).includes('n3w'));

    // Saved before sealing existed: read as it is, and saved again sealed.
    const old = JSON.parse(await readFile(file, 'utf8'));
    old.proxy.password = 'plain-old';
    await writeFile(file, JSON.stringify(old));
    assert.equal((await store.getProfile(profile.id)).proxy?.password, 'plain-old');
    assert.ok(!(await readFile(file, 'utf8')).includes('plain-old'));

    // A folder whose key is gone: the profile loads, without its password.
    await rm(join(dir, 'secret-key.json'));
    const fresh = new Store(dir);
    fresh.secrets = new SecretBox(dir, fakeGuard());
    const loaded = await fresh.getProfile(profile.id);
    assert.equal(loaded.proxy?.password, '');
    assert.equal(loaded.proxy?.username, 'user');
  } finally {
    await rm(dir, { recursive: true, force: true });
  }
});

test('on Windows the key is protected by the system for this user', { skip: process.platform !== 'win32' && 'Windows only' }, async () => {
  const dir = await mkdtemp(join(tmpdir(), 'proteus-secret-dpapi-'));
  try {
    const sealed = await new SecretBox(dir, systemGuard('win32')).seal('real');
    const stored = JSON.parse(await readFile(join(dir, 'secret-key.json'), 'utf8'));
    assert.equal(stored.protection, 'dpapi');
    assert.notEqual(Buffer.from(stored.key, 'base64').length, 32, 'what is stored is the protected key, not the key');
    assert.equal(await new SecretBox(dir, systemGuard('win32')).open(sealed), 'real');
  } finally {
    await rm(dir, { recursive: true, force: true });
  }
});
