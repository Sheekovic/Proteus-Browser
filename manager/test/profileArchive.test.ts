import assert from 'node:assert/strict';
import { createReadStream, createWriteStream, existsSync } from 'node:fs';
import { mkdir, mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { Readable } from 'node:stream';
import { test } from 'node:test';
import { gzipSync } from 'node:zlib';

import { acceptedName, ArchiveError, readProfileArchive, writeProfileArchive } from '../src/profileArchive.ts';

test('an archive holds only names under the profile\'s own folder', () => {
  for (const name of ['profile.json', 'pending-cookies.json', 'browser/', 'browser/Default/Cookies', 'browser/Default/Local Storage/leveldb/000003.log']) {
    assert.ok(acceptedName(name), name);
  }
  for (const name of ['', '../x', 'browser/../../x', '/etc/passwd', 'C:/x', 'browser\\..\\x', 'kernel.json', 'other/x', 'browser//x', 'browser/./x', 'browser/a:b']) {
    assert.ok(!acceptedName(name), name);
  }
});

test('a profile goes into one file and comes back whole, without what a browser makes again', async () => {
  const dir = await mkdtemp(join(tmpdir(), 'proteus-archive-'));
  try {
    const from = join(dir, 'from');
    const longName = `browser/Default/IndexedDB/https_${'very-long-site-name.'.repeat(8)}example_0.indexeddb.leveldb/000003.log`;
    await mkdir(join(from, 'browser', 'Default', 'Cache', 'Cache_Data'), { recursive: true });
    await writeFile(join(from, 'profile.json'), JSON.stringify({ name: 'Shop', seed: '42' }));
    await writeFile(join(from, 'pending-cookies.json'), '[]');
    await writeFile(join(from, 'browser', 'Default', 'Cookies'), Buffer.alloc(70000, 7));
    await writeFile(join(from, 'browser', 'Default', 'Cache', 'Cache_Data', 'f_000001'), 'cached');
    await writeFile(join(from, 'browser', 'DevToolsActivePort'), '9222');
    await mkdir(join(from, ...longName.split('/').slice(0, -1)), { recursive: true });
    await writeFile(join(from, ...longName.split('/')), 'long');

    const file = join(dir, 'shop.proteus');
    await writeProfileArchive(from, createWriteStream(file));
    const into = join(dir, 'into');
    await mkdir(into);
    assert.deepEqual(await readProfileArchive(createReadStream(file), into), { name: 'Shop', seed: '42' });
    assert.deepEqual(await readFile(join(into, 'browser', 'Default', 'Cookies')), Buffer.alloc(70000, 7));
    assert.equal(await readFile(join(into, ...longName.split('/')), 'utf8'), 'long');
    assert.equal(await readFile(join(into, 'pending-cookies.json'), 'utf8'), '[]');
    assert.ok(!existsSync(join(into, 'browser', 'Default', 'Cache')), 'the cache stays behind');
    assert.ok(!existsSync(join(into, 'browser', 'DevToolsActivePort')));
    assert.ok(!existsSync(join(into, 'profile.json')), 'profile.json is returned, not written');
  } finally {
    await rm(dir, { recursive: true, force: true });
  }
});

/** A one-entry tar archive, gzipped, with the given name and type. */
function oneEntry(name: string, type = '0', body = 'x'): Buffer {
  const block = Buffer.alloc(512);
  block.write(name, 0);
  block.write('0000644\0', 100);
  block.write(body.length.toString(8).padStart(11, '0') + '\0', 124);
  block.write(type, 156);
  block.write('ustar\0', 257);
  const data = Buffer.alloc(512);
  data.write(body);
  return gzipSync(Buffer.concat([block, data, Buffer.alloc(1024)]));
}

test('an archive that reaches outside the profile, or is not one, is refused', async () => {
  const dir = await mkdtemp(join(tmpdir(), 'proteus-archive-bad-'));
  try {
    await assert.rejects(readProfileArchive(Readable.from([oneEntry('../outside.txt')]), dir), ArchiveError);
    await assert.rejects(readProfileArchive(Readable.from([oneEntry('browser/../../outside.txt')]), dir), ArchiveError);
    assert.ok(!existsSync(join(dir, '..', 'outside.txt')));
    // A link is skipped, and without profile.json it is not a profile.
    await assert.rejects(readProfileArchive(Readable.from([oneEntry('browser/link', '2', '')]), dir), /no profile.json/);
    await assert.rejects(readProfileArchive(Readable.from([Buffer.from('not gzip at all')]), dir), /not a Proteus profile file/);
  } finally {
    await rm(dir, { recursive: true, force: true });
  }
});
