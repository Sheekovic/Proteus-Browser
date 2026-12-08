// A profile in one file: its settings and identity (profile.json) and what its browser
// keeps (cookies, history, logins, site data, extensions), for a backup or another
// machine. The file is a gzipped tar archive (".proteus"); what a browser makes again
// by itself (caches, crash reports, locks) is left out.
//
// Reading one back takes regular files and folders only, at names under the profile's
// own folder: an archive from elsewhere cannot write outside it, link to anything or
// replace the manager's files.

import { createReadStream, createWriteStream } from 'node:fs';
import { mkdir, readdir, stat } from 'node:fs/promises';
import { dirname, join, relative, sep } from 'node:path';
import { pipeline } from 'node:stream/promises';
import { createGunzip, createGzip } from 'node:zlib';
import type { Readable, Writable } from 'node:stream';

export class ArchiveError extends Error {}

/** Folders and files of a browser's data that it makes again by itself. */
const LEFT_OUT = new Set([
  'Cache', 'Code Cache', 'GPUCache', 'DawnGraphiteCache', 'DawnWebGPUCache', 'GraphiteDawnCache', 'GrShaderCache', 'ShaderCache',
  'CacheStorage', 'ScriptCache', 'Crashpad', 'BrowserMetrics', 'component_crx_cache', 'extensions_crx_cache', 'Safe Browsing',
  'optimization_guide_model_store', 'OnDeviceHeadSuggestModel', 'segmentation_platform', 'GraphiteDawnCache', 'Crash Reports',
  'DevToolsActivePort', 'SingletonLock', 'SingletonCookie', 'SingletonSocket', 'lockfile', 'BrowserMetrics-spare.pma',
]);

/** The top-level names an archive holds. */
const PROFILE_FILE = 'profile.json';
const EXTRA_FILES = ['pending-cookies.json'];
const BROWSER = 'browser';

/** Whether `name` (with / between its parts) is one an archive may hold. */
export function acceptedName(name: string): boolean {
  if (name === '' || name.length > 4000 || name.includes('\\') || name.includes('\0') || name.startsWith('/')) return false;
  const parts = name.replace(/\/$/, '').split('/');
  if (parts.some((part) => part === '' || part === '.' || part === '..' || /[:*?"<>|]/.test(part))) return false;
  if (parts.length === 1) return parts[0] === PROFILE_FILE || EXTRA_FILES.includes(parts[0]) || parts[0] === BROWSER;
  return parts[0] === BROWSER;
}

// --- writing -------------------------------------------------------------------

function octal(value: number, length: number): string {
  return value.toString(8).padStart(length - 1, '0') + '\0';
}

function header(name: string, size: number, type: '0' | '5' | 'x', mtime: number): Buffer {
  const block = Buffer.alloc(512);
  block.write(name.slice(0, 99), 0, 'utf8');
  block.write(octal(type === '5' ? 0o755 : 0o644, 8), 100);
  block.write(octal(0, 8), 108);
  block.write(octal(0, 8), 116);
  block.write(octal(size, 12), 124);
  block.write(octal(Math.floor(mtime), 12), 136);
  block.write('        ', 148);
  block.write(type, 156);
  block.write('ustar\0', 257);
  block.write('00', 263);
  let sum = 0;
  for (const byte of block) sum += byte;
  block.write(octal(sum, 7) + ' ', 148);
  return block;
}

const padding = (size: number) => Buffer.alloc((512 - (size % 512)) % 512);

/** The headers of one entry: a PAX record first when the name does not fit. */
function entryHeaders(name: string, size: number, type: '0' | '5', mtime: number): Buffer[] {
  if (Buffer.byteLength(name) < 100) return [header(name, size, type, mtime)];
  const body = `path=${name}\n`;
  let length = Buffer.byteLength(body) + 3;
  while (`${length} ${body}`.length !== length) length = Buffer.byteLength(`${length} ${body}`);
  const record = Buffer.from(`${length} ${body}`, 'utf8');
  return [header('PaxHeader', record.length, 'x', mtime), record, padding(record.length), header('long-name', size, type, mtime)];
}

async function* walk(root: string, folder: string): AsyncGenerator<{ path: string; isDir: boolean }> {
  let entries;
  try {
    entries = await readdir(folder, { withFileTypes: true });
  } catch {
    return;
  }
  entries.sort((a, b) => a.name.localeCompare(b.name));
  for (const entry of entries) {
    if (LEFT_OUT.has(entry.name)) continue;
    const path = join(folder, entry.name);
    if (entry.isDirectory()) {
      yield { path, isDir: true };
      yield* walk(root, path);
    } else if (entry.isFile()) {
      yield { path, isDir: false };
    }
  }
}

async function* archiveChunks(profileDir: string, profileJson?: string): AsyncGenerator<Buffer> {
  if (profileJson !== undefined) {
    const body = Buffer.from(profileJson, 'utf8');
    yield* entryHeaders(PROFILE_FILE, body.length, '0', Date.now() / 1000);
    yield body;
    yield padding(body.length);
  }
  const names = profileJson === undefined ? [PROFILE_FILE, ...EXTRA_FILES] : EXTRA_FILES;
  for (const name of names) {
    const path = join(profileDir, name);
    const info = await stat(path).catch(() => null);
    if (!info?.isFile()) continue;
    yield* entryHeaders(name, info.size, '0', info.mtimeMs / 1000);
    for await (const chunk of createReadStream(path)) yield chunk as Buffer;
    yield padding(info.size);
  }
  for await (const { path, isDir } of walk(profileDir, join(profileDir, BROWSER))) {
    const name = relative(profileDir, path).split(sep).join('/') + (isDir ? '/' : '');
    const info = await stat(path).catch(() => null);
    if (info === null) continue;
    if (isDir) {
      yield* entryHeaders(name, 0, '5', info.mtimeMs / 1000);
      continue;
    }
    // A file that changes while it is read would not match its header: only a
    // stopped profile is archived, and the size read here is the size written.
    let written = 0;
    const chunks: Buffer[] = [];
    for await (const chunk of createReadStream(path)) {
      chunks.push(chunk as Buffer);
      written += (chunk as Buffer).length;
    }
    yield* entryHeaders(name, written, '0', info.mtimeMs / 1000);
    yield* chunks;
    yield padding(written);
  }
  yield Buffer.alloc(1024);
}

/**
 * Writes the archive of the (stopped) profile in `profileDir` to `out`. With
 * `profileJson`, that is its profile.json instead of the file: the profile as the
 * store opens it, its proxy password readable on another computer, whose own key
 * seals it again when it is imported (secretBox.ts).
 */
export async function writeProfileArchive(profileDir: string, out: Writable, profileJson?: string): Promise<void> {
  const { Readable } = await import('node:stream');
  await pipeline(Readable.from(archiveChunks(profileDir, profileJson)), createGzip(), out);
}

// --- reading -------------------------------------------------------------------

/** Reads exactly the bytes asked for from a stream of chunks. */
class ChunkReader {
  private buffered: Buffer[] = [];
  private length = 0;
  private readonly source: AsyncIterator<Buffer>;
  constructor(source: AsyncIterable<Buffer>) {
    this.source = source[Symbol.asyncIterator]();
  }
  private async fill(size: number): Promise<boolean> {
    while (this.length < size) {
      const next = await this.source.next();
      if (next.done) return false;
      this.buffered.push(next.value);
      this.length += next.value.length;
    }
    return true;
  }
  async read(size: number): Promise<Buffer> {
    if (!(await this.fill(size))) throw new ArchiveError('the archive ends in the middle of an entry');
    const all = Buffer.concat(this.buffered);
    this.buffered = [all.subarray(size)];
    this.length = all.length - size;
    return all.subarray(0, size);
  }
  /** Passes `size` bytes on to `write`, a piece at a time. */
  async forward(size: number, write: (chunk: Buffer) => Promise<void>): Promise<void> {
    let left = size;
    while (left > 0) {
      if (this.length === 0 && !(await this.fill(1))) throw new ArchiveError('the archive ends in the middle of a file');
      const all = Buffer.concat(this.buffered);
      const piece = all.subarray(0, Math.min(left, all.length));
      this.buffered = [all.subarray(piece.length)];
      this.length = all.length - piece.length;
      left -= piece.length;
      await write(piece);
    }
  }
}

const field = (block: Buffer, start: number, length: number) => block.subarray(start, start + length).toString('utf8').replace(/\0.*$/s, '');

/**
 * Unpacks an archive into `intoDir` (a new profile's folder, empty) and returns the
 * profile.json it holds, parsed. Throws ArchiveError for anything that is not a
 * Proteus profile archive.
 */
export async function readProfileArchive(input: Readable, intoDir: string, maxBytes = 8 * 1024 ** 3): Promise<unknown> {
  const gunzip = createGunzip();
  input.on('error', (error) => gunzip.destroy(error));
  gunzip.on('error', () => {});
  const reader = new ChunkReader(input.pipe(gunzip) as AsyncIterable<Buffer>);
  let profile: unknown;
  let total = 0;
  let paxPath: string | undefined;
  try {
    for (;;) {
      const block = await reader.read(512);
      if (block.every((byte) => byte === 0)) break;
      const size = parseInt(field(block, 124, 12).trim() || '0', 8);
      const type = String.fromCharCode(block[156] || 48);
      if (!Number.isFinite(size) || size < 0) throw new ArchiveError('an entry of the archive has no size');
      total += size;
      if (total > maxBytes) throw new ArchiveError('the archive is larger than a profile can be');
      const padded = size + ((512 - (size % 512)) % 512);
      if (type === 'x') {
        const records = (await reader.read(padded)).subarray(0, size).toString('utf8');
        paxPath = /(?:^|\n)\d+ path=([^\n]*)\n/.exec(records)?.[1];
        continue;
      }
      const prefix = field(block, 345, 155);
      const name = paxPath ?? (prefix ? `${prefix}/${field(block, 0, 100)}` : field(block, 0, 100));
      paxPath = undefined;
      if (type !== '0' && type !== '5') {
        // Links and anything else are not taken.
        await reader.read(padded);
        continue;
      }
      if (!acceptedName(name)) throw new ArchiveError(`the archive holds "${name}", which a profile does not have`);
      const target = join(intoDir, ...name.replace(/\/$/, '').split('/'));
      if (type === '5') {
        await mkdir(target, { recursive: true });
        await reader.read(padded - size);
        continue;
      }
      if (name === PROFILE_FILE) {
        if (size > 4 * 1024 * 1024) throw new ArchiveError('profile.json is too large');
        try {
          profile = JSON.parse((await reader.read(padded)).subarray(0, size).toString('utf8'));
        } catch (error) {
          if (error instanceof ArchiveError) throw error;
          throw new ArchiveError('profile.json in the archive is not valid JSON');
        }
        continue;
      }
      await mkdir(dirname(target), { recursive: true });
      const out = createWriteStream(target);
      const done = new Promise<void>((resolve, reject) => { out.once('finish', resolve); out.once('error', reject); });
      await reader.forward(size, (chunk) => new Promise<void>((resolve, reject) => out.write(chunk, (error) => (error ? reject(error) : resolve()))));
      out.end();
      await done;
      if (padded > size) await reader.read(padded - size);
    }
  } catch (error) {
    if (error instanceof ArchiveError) throw error;
    const message = (error as NodeJS.ErrnoException).code === 'Z_DATA_ERROR' || /incorrect header check|unexpected end/i.test((error as Error).message)
      ? 'this is not a Proteus profile file' : (error as Error).message;
    throw new ArchiveError(message);
  }
  if (profile === undefined) throw new ArchiveError('this is not a Proteus profile file (it has no profile.json)');
  return profile;
}
