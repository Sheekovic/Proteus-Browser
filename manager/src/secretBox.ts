// Secrets a profile keeps (its proxy's password) are stored encrypted, not as plain
// text in profile.json: a copy of the data folder, a backup or a synced folder then
// does not hand them out.
//
// They are sealed with AES-256-GCM under one key of this data folder. On Windows that
// key is itself protected by the system for this Windows user (DPAPI): another user,
// or another computer, cannot open it. Elsewhere the key is a file only this user may
// read, which keeps the passwords out of profile.json and its copies, but not from
// someone who can read the whole folder as this user; the key file says which.

import { execFile } from 'node:child_process';
import { createCipheriv, createDecipheriv, randomBytes } from 'node:crypto';
import { chmod, readFile, rename, writeFile } from 'node:fs/promises';
import { join } from 'node:path';

const PREFIX = 'proteus-sealed:v1:';
const KEY_FILE = 'secret-key.json';

export type KeyProtection = 'dpapi' | 'file';

/** Protects and opens bytes for this Windows user; replaceable in tests. */
export interface KeyGuard {
  protection: KeyProtection;
  protect(key: Buffer): Promise<Buffer>;
  unprotect(stored: Buffer): Promise<Buffer>;
}

function powershell(script: string, input: string): Promise<string> {
  return new Promise((done, failed) => {
    const child = execFile('powershell.exe', ['-NoProfile', '-NonInteractive', '-Command', script],
        { windowsHide: true, timeout: 20000 }, (error, stdout) => (error ? failed(error) : done(stdout.trim())));
    child.stdin?.end(input);
  });
}

const DPAPI = (verb: 'Protect' | 'Unprotect') =>
  'Add-Type -AssemblyName System.Security; $b = [Convert]::FromBase64String([Console]::In.ReadToEnd().Trim()); ' +
  `[Convert]::ToBase64String([Security.Cryptography.ProtectedData]::${verb}($b, $null, 'CurrentUser'))`;

/** The system's protection for this user on Windows; a private file elsewhere. */
export function systemGuard(platform: NodeJS.Platform = process.platform): KeyGuard {
  if (platform === 'win32') {
    return {
      protection: 'dpapi',
      protect: async (key) => Buffer.from(await powershell(DPAPI('Protect'), key.toString('base64')), 'base64'),
      unprotect: async (stored) => Buffer.from(await powershell(DPAPI('Unprotect'), stored.toString('base64')), 'base64'),
    };
  }
  return { protection: 'file', protect: async (key) => key, unprotect: async (stored) => stored };
}

export class SecretError extends Error {}

export class SecretBox {
  private key: Promise<Buffer> | null = null;
  private readonly dataDir: string;
  private readonly guard: KeyGuard;

  constructor(dataDir: string, guard: KeyGuard = systemGuard()) {
    this.dataDir = dataDir;
    this.guard = guard;
  }

  static isSealed(value: unknown): value is string {
    return typeof value === 'string' && value.startsWith(PREFIX);
  }

  private loadKey(): Promise<Buffer> {
    this.key ??= this.readOrMakeKey().catch((error) => {
      this.key = null;  // Tried again next time.
      throw error;
    });
    return this.key;
  }

  private async readOrMakeKey(): Promise<Buffer> {
    const file = join(this.dataDir, KEY_FILE);
    let stored: { protection?: string; key?: string } | undefined;
    try {
      stored = JSON.parse(await readFile(file, 'utf8'));
    } catch (error) {
      if ((error as NodeJS.ErrnoException).code !== 'ENOENT') throw new SecretError(`the key file cannot be read: ${(error as Error).message}`);
    }
    if (stored !== undefined) {
      if (typeof stored.key !== 'string') throw new SecretError('the key file holds no key');
      const raw = Buffer.from(stored.key, 'base64');
      const key = stored.protection === 'dpapi' ? await this.guard.unprotect(raw) : raw;
      if (key.length !== 32) throw new SecretError('the key file holds a key of the wrong size');
      return key;
    }
    const key = randomBytes(32);
    const protectedKey = await this.guard.protect(key);
    const temp = `${file}.${process.pid}.tmp`;
    await writeFile(temp, JSON.stringify({
      protection: this.guard.protection,
      note: this.guard.protection === 'dpapi'
        ? 'Opens only for this Windows user on this computer. Without it, stored proxy passwords cannot be read.'
        : 'Readable by this user only. Without it, stored proxy passwords cannot be read.',
      key: protectedKey.toString('base64'),
    }, null, 2) + '\n', { encoding: 'utf8', mode: 0o600 });
    await chmod(temp, 0o600).catch(() => {});
    await rename(temp, file);
    return key;
  }

  async seal(text: string): Promise<string> {
    if (text === '' || SecretBox.isSealed(text)) return text;
    const key = await this.loadKey();
    const iv = randomBytes(12);
    const cipher = createCipheriv('aes-256-gcm', key, iv);
    const body = Buffer.concat([cipher.update(text, 'utf8'), cipher.final()]);
    return PREFIX + Buffer.concat([iv, cipher.getAuthTag(), body]).toString('base64');
  }

  async open(value: string): Promise<string> {
    if (!SecretBox.isSealed(value)) return value;
    const key = await this.loadKey();
    const raw = Buffer.from(value.slice(PREFIX.length), 'base64');
    try {
      const decipher = createDecipheriv('aes-256-gcm', key, raw.subarray(0, 12));
      decipher.setAuthTag(raw.subarray(12, 28));
      return Buffer.concat([decipher.update(raw.subarray(28)), decipher.final()]).toString('utf8');
    } catch {
      throw new SecretError('a stored password cannot be opened with this data folder\'s key');
    }
  }
}
