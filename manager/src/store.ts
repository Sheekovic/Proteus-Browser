// File-backed storage. Layout under the data directory:
//   settings.json
//   profiles/<id>/profile.json     the profile itself
//   profiles/<id>/kernel.json      kernel config written at each launch
//   profiles/<id>/browser/         Chromium user data (cookies, history, ...)
//   fingerprints/<id>.json         a fingerprint read from a real device

import { createHash, randomUUID } from 'node:crypto';
import { mkdir, readdir, readFile, rename, rm, writeFile } from 'node:fs/promises';
import { homedir } from 'node:os';
import { join } from 'node:path';

import { readKernelVersion } from './kernelVersion.ts';

import { classify, type Collected, identityFromCollected, parseCollected } from './collected.ts';
import { generateIdentity, hostOs, readCapabilities, readWebgpu } from './fingerprint.ts';
import { GRAPHICS_SETTINGS, type GraphicsSetting } from './graphics.ts';
import { identityFromPreset } from './presets.ts';
import { NO_BLOCK, NO_REAL, OS_FAMILIES, type Profile, type ProfileInput, type SurfaceBlock, type SurfaceReal, ValidationError, validateProfile } from './profile.ts';
import { SecretBox, SecretError } from './secretBox.ts';

export interface Settings {
  /** Path to the Proteus kernel executable (chrome / chrome.exe). */
  kernelPath: string;
  /** Version of that kernel; generated user agents are built to match it. */
  kernelVersion: string;
  /** Extra command-line arguments passed to every launch. */
  extraArgs: string[];
  /**
   * Services asked, through a profile's proxy, for the proxy's exit address and time
   * zone: one or more addresses separated by spaces, tried in turn until one answers
   * (a proxy's exits cannot always reach every service). Each must answer with JSON
   * holding `ip` and `timezone` (or `timezone.id`). Empty turns the lookup off.
   */
  exitLookupUrl: string;
  /**
   * How often, in minutes, a running profile's proxy is asked again where it comes
   * out, so that a changed or lost exit is noticed. Each look is one small request
   * through the proxy. 0 turns it off.
   */
  exitWatchMinutes: number;
  /**
   * How long, in minutes, a proxy's exit that was seen twice in a row is trusted at a
   * start: the profile then starts at once with the remembered exit, which is checked
   * again while the browser comes up (see launcher.ts). 0 looks first at every start.
   */
  exitCacheMinutes: number;
  /**
   * Whether the manager asks GitHub by itself, at a start and once a day, if there is
   * a newer release (one small request, not through any profile's proxy). Nothing is
   * downloaded until the user says so. Off: only the button in the settings asks.
   */
  autoUpdateCheck: boolean;
  /**
   * Whether Proteus starts by itself when the user signs in to the machine
   * (autostart.ts). Off unless the user turns it on.
   */
  startWithMachine: boolean;
  /**
   * What profiles draw with (graphics.ts): "auto" finds out whether this machine has a
   * graphics card, "software" says it has none, "card" that it has one.
   */
  graphics: GraphicsSetting;
}

/** The lookup setting of versions that asked a single service. */
const SINGLE_LOOKUP_DEFAULT = 'https://ipwho.is/';

const DEFAULT_SETTINGS: Settings = {
  kernelPath: '', kernelVersion: '159.0.8154.108', extraArgs: [],
  exitLookupUrl: 'https://ipwho.is/ https://api.ip.sb/geoip https://ipapi.co/json/ https://ipinfo.io/json',
  exitWatchMinutes: 10,
  exitCacheMinutes: 30,
  autoUpdateCheck: true,
  startWithMachine: false,
  graphics: 'auto',
};

/** A fingerprint read from a real device (see collected.ts), as kept on disk. */
export interface StoredFingerprint {
  id: string;
  addedAt: string;
  /** Of the device's values alone, so the same reading is not stored twice. */
  hash: string;
  collected: Collected;
}

export class NotFoundError extends Error {}

export function defaultDataDir(): string {
  if (process.env.PROTEUS_HOME) return process.env.PROTEUS_HOME;
  if (process.platform === 'win32' && process.env.APPDATA) return join(process.env.APPDATA, 'Proteus');
  return join(homedir(), '.proteus');
}

async function readJson<T>(file: string): Promise<T | undefined> {
  try {
    return JSON.parse(await readFile(file, 'utf8')) as T;
  } catch (error) {
    if ((error as NodeJS.ErrnoException).code === 'ENOENT') return undefined;
    throw error;
  }
}

/** Writes via a temporary file so a crash cannot leave a half-written JSON file. */
async function writeJson(file: string, value: unknown): Promise<void> {
  const temp = `${file}.${process.pid}.tmp`;
  await writeFile(temp, JSON.stringify(value, null, 2) + '\n', 'utf8');
  await rename(temp, file);
}

const ID_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;

/** Values for fields added after a profile was saved, so older profiles keep loading. */
const FIELD_DEFAULTS: Pick<Profile, 'webrtc' | 'webrtcPublicIp' | 'fonts' | 'voices' | 'webgpu' | 'matchProxy' | 'geolocation' | 'mobile' | 'webglCaps' | 'tags' | 'mediaDevices' | 'cameraFile' | 'colorScheme' | 'launchArgs' | 'block'> = {
  webrtc: 'proxyOnly',
  webrtcPublicIp: '',
  fonts: [],
  voices: [],
  webgpu: { vendor: '', architecture: '' },
  // Profiles saved before this existed keep starting exactly as they did.
  matchProxy: false,
  geolocation: null,
  mobile: null,
  webglCaps: null,
  tags: [],
  mediaDevices: null,
  cameraFile: '',
  colorScheme: '',
  launchArgs: [],
  block: { ...NO_BLOCK },
  real: { ...NO_REAL },
};

/**
 * The block set `input` gives, over `base`: a surface it does not name keeps what it
 * had, so a caller written before a surface was added need not name it. Nothing when
 * the input gives no set, or one that is not an object (validation then says so).
 */
function blockOf(input: ProfileInput, base: SurfaceBlock): { block?: SurfaceBlock } {
  const given: unknown = input.block;
  if (typeof given !== 'object' || given === null || Array.isArray(given)) return {};
  return { block: { ...base, ...(given as Partial<SurfaceBlock>) } };
}

/** The real set `input` gives, over `base`, as blockOf does for the block set. */
function realOf(input: ProfileInput, base: SurfaceReal): { real?: SurfaceReal } {
  const given: unknown = input.real;
  if (typeof given !== 'object' || given === null || Array.isArray(given)) return {};
  return { real: { ...base, ...(given as Partial<SurfaceReal>) } };
}

function withDefaults(stored: Profile): Profile {
  const profile = { ...FIELD_DEFAULTS, ...stored };
  // A surface added to the block or real set since the profile was saved is neither.
  return { ...profile, block: { ...NO_BLOCK, ...profile.block }, real: { ...NO_REAL, ...profile.real } };
}

export class Store {
  readonly dataDir: string;

  /**
   * Tells the system to start Proteus at sign-in, or not to. Set by the program that
   * runs the manager (main.ts); without it the setting is only remembered, which is
   * how tests leave the machine alone.
   */
  applyStartWithMachine?: (on: boolean) => Promise<void>;

  /** Seals what a profile keeps secret (its proxy's password) in profile.json (secretBox.ts). */
  secrets: SecretBox;

  constructor(dataDir: string = defaultDataDir()) {
    this.dataDir = dataDir;
    this.secrets = new SecretBox(dataDir);
  }

  /** A profile as profile.json holds it: its proxy's password sealed. */
  private async sealed(profile: Profile): Promise<Profile> {
    const password = profile.proxy?.password ?? '';
    if (password === '' || SecretBox.isSealed(password)) return profile;
    return { ...profile, proxy: { ...profile.proxy!, password: await this.secrets.seal(password) } };
  }

  /**
   * A profile read from profile.json, its password open. One saved before passwords
   * were sealed is saved again sealed. A password this folder's key cannot open (the
   * folder was copied from another Windows user or computer) is left empty, and the
   * profile still loads: its proxy then asks for the password again.
   */
  private async opened(profile: Profile): Promise<Profile> {
    const password = profile.proxy?.password ?? '';
    if (password === '') return profile;
    if (!SecretBox.isSealed(password)) {
      await writeJson(join(this.profileDir(profile.id), 'profile.json'), await this.sealed(profile)).catch(() => {});
      return profile;
    }
    try {
      return { ...profile, proxy: { ...profile.proxy!, password: await this.secrets.open(password) } };
    } catch (error) {
      if (!(error instanceof SecretError)) throw error;
      console.warn(`Profile "${profile.name}": ${error.message}; its proxy password must be given again.`);
      return { ...profile, proxy: { ...profile.proxy!, password: '' } };
    }
  }

  private get profilesDir(): string {
    return join(this.dataDir, 'profiles');
  }

  /** Directory of one profile. Rejects ids that are not UUIDs, so an id can never escape the data directory. */
  profileDir(id: string): string {
    if (!ID_PATTERN.test(id)) throw new NotFoundError(`no profile with id "${id}"`);
    return join(this.profilesDir, id);
  }

  async getSettings(): Promise<Settings> {
    const stored = await readJson<Partial<Settings>>(join(this.dataDir, 'settings.json'));
    const settings = { ...DEFAULT_SETTINGS, ...stored };
    // Settings saved when only one service was asked move to the list of them.
    if (settings.exitLookupUrl === SINGLE_LOOKUP_DEFAULT) settings.exitLookupUrl = DEFAULT_SETTINGS.exitLookupUrl;
    // The kernel says which version it is; the stored value only stands in for a
    // kernel that cannot be asked (kernelVersion.ts).
    if (settings.kernelPath !== '') {
      settings.kernelVersion = (await readKernelVersion(settings.kernelPath)) ?? settings.kernelVersion;
    }
    return settings;
  }

  async updateSettings(patch: Partial<Settings>): Promise<Settings> {
    const next = { ...(await this.getSettings()) };
    if (patch.kernelPath !== undefined) {
      if (typeof patch.kernelPath !== 'string') throw new ValidationError('kernelPath must be a string');
      next.kernelPath = patch.kernelPath;
    }
    if (patch.kernelVersion !== undefined) {
      if (typeof patch.kernelVersion !== 'string' || !/^\d+\.\d+\.\d+\.\d+$/.test(patch.kernelVersion)) {
        throw new ValidationError('kernelVersion must look like 159.0.8154.108');
      }
      next.kernelVersion = patch.kernelVersion;
    }
    if (patch.extraArgs !== undefined) {
      if (!Array.isArray(patch.extraArgs) || patch.extraArgs.some((arg) => typeof arg !== 'string')) {
        throw new ValidationError('extraArgs must be a list of strings');
      }
      next.extraArgs = patch.extraArgs;
    }
    if (patch.exitLookupUrl !== undefined) {
      if (typeof patch.exitLookupUrl !== 'string' || patch.exitLookupUrl.length > 2000 ||
          !patch.exitLookupUrl.split(/\s+/).filter(Boolean).every((url) => /^https?:\/\/[^\s]+$/i.test(url))) {
        throw new ValidationError('exitLookupUrl must be http(s) URLs separated by spaces, or empty');
      }
      next.exitLookupUrl = patch.exitLookupUrl.trim();
    }
    if (patch.exitWatchMinutes !== undefined) {
      if (typeof patch.exitWatchMinutes !== 'number' || !(patch.exitWatchMinutes >= 0 && patch.exitWatchMinutes <= 1440)) {
        throw new ValidationError('exitWatchMinutes must be a number from 0 to 1440');
      }
      next.exitWatchMinutes = patch.exitWatchMinutes;
    }
    if (patch.exitCacheMinutes !== undefined) {
      if (typeof patch.exitCacheMinutes !== 'number' || !(patch.exitCacheMinutes >= 0 && patch.exitCacheMinutes <= 1440)) {
        throw new ValidationError('exitCacheMinutes must be a number from 0 to 1440');
      }
      next.exitCacheMinutes = patch.exitCacheMinutes;
    }
    if (patch.autoUpdateCheck !== undefined) {
      if (typeof patch.autoUpdateCheck !== 'boolean') throw new ValidationError('autoUpdateCheck must be true or false');
      next.autoUpdateCheck = patch.autoUpdateCheck;
    }
    if (patch.graphics !== undefined) {
      if (!GRAPHICS_SETTINGS.includes(patch.graphics)) throw new ValidationError('graphics must be "auto", "card" or "software"');
      next.graphics = patch.graphics;
    }
    if (patch.startWithMachine !== undefined) {
      if (typeof patch.startWithMachine !== 'boolean') throw new ValidationError('startWithMachine must be true or false');
      // The system is told first: a start it refuses is not saved as on.
      if (patch.startWithMachine !== next.startWithMachine) await this.applyStartWithMachine?.(patch.startWithMachine);
      next.startWithMachine = patch.startWithMachine;
    }
    await mkdir(this.dataDir, { recursive: true });
    await writeJson(join(this.dataDir, 'settings.json'), next);
    return next;
  }

  async listProfiles(): Promise<Profile[]> {
    let ids: string[];
    try {
      ids = await readdir(this.profilesDir);
    } catch (error) {
      if ((error as NodeJS.ErrnoException).code === 'ENOENT') return [];
      throw error;
    }
    const profiles: Profile[] = [];
    for (const id of ids) {
      if (!ID_PATTERN.test(id)) continue;
      const profile = await readJson<Profile>(join(this.profilesDir, id, 'profile.json'));
      if (profile) profiles.push(await this.opened(withDefaults(profile)));
    }
    return profiles.sort((a, b) => a.createdAt.localeCompare(b.createdAt));
  }

  async getProfile(id: string): Promise<Profile> {
    const profile = await readJson<Profile>(join(this.profileDir(id), 'profile.json'));
    if (!profile) throw new NotFoundError(`no profile with id "${id}"`);
    return this.opened(withDefaults(profile));
  }

  private get fingerprintsDir(): string {
    return join(this.dataDir, 'fingerprints');
  }

  private fingerprintFile(id: string): string {
    if (!ID_PATTERN.test(id)) throw new NotFoundError(`no fingerprint with id "${id}"`);
    return join(this.fingerprintsDir, `${id}.json`);
  }

  /**
   * Stores a fingerprint read by the collector page. `raw` is untrusted; it is
   * checked, and refused if no profile could be made from it. Adding the same
   * reading twice returns the stored one.
   */
  async addFingerprint(raw: unknown): Promise<StoredFingerprint> {
    const collected = parseCollected(raw);
    classify(collected);
    const { collectedAt: _at, label: _label, ...device } = collected;
    const hash = createHash('sha256').update(JSON.stringify(device)).digest('hex');
    for (const existing of await this.listFingerprints()) {
      if (existing.hash === hash) return existing;
    }
    const stored: StoredFingerprint = { id: randomUUID(), addedAt: new Date().toISOString(), hash, collected };
    await mkdir(this.fingerprintsDir, { recursive: true });
    await writeJson(this.fingerprintFile(stored.id), stored);
    return stored;
  }

  async listFingerprints(): Promise<StoredFingerprint[]> {
    let files: string[];
    try {
      files = await readdir(this.fingerprintsDir);
    } catch (error) {
      if ((error as NodeJS.ErrnoException).code === 'ENOENT') return [];
      throw error;
    }
    const fingerprints: StoredFingerprint[] = [];
    for (const file of files) {
      if (!file.endsWith('.json') || !ID_PATTERN.test(file.slice(0, -5))) continue;
      const stored = await readJson<StoredFingerprint>(join(this.fingerprintsDir, file));
      if (stored) fingerprints.push(stored);
    }
    return fingerprints.sort((a, b) => a.addedAt.localeCompare(b.addedAt));
  }

  async getFingerprint(id: string): Promise<StoredFingerprint> {
    const stored = await readJson<StoredFingerprint>(this.fingerprintFile(id));
    if (!stored) throw new NotFoundError(`no fingerprint with id "${id}"`);
    return stored;
  }

  /** Removes a stored fingerprint. Profiles already made from it are not affected. */
  async deleteFingerprint(id: string): Promise<void> {
    await this.getFingerprint(id);
    await rm(this.fingerprintFile(id), { force: true });
  }

  /**
   * Creates a profile; `input` overrides any field of its identity. The identity is
   * that of the stored fingerprint `fingerprintId` or of the ready-made setup
   * `presetId` (presets.ts) when one is given, and freshly generated otherwise.
   */
  async createProfile(input: ProfileInput = {}, fingerprintId?: string, presetId?: string): Promise<Profile> {
    const settings = await this.getSettings();
    if (fingerprintId !== undefined && presetId !== undefined) {
      throw new ValidationError('give a fingerprint or a preset, not both');
    }
    const fromDevice = fingerprintId !== undefined
        ? identityFromCollected((await this.getFingerprint(fingerprintId)).collected, settings.kernelVersion)
        : presetId !== undefined ? identityFromPreset(presetId, settings.kernelVersion) : undefined;
    const os = input.os ?? fromDevice?.os ?? hostOs();
    if (!OS_FAMILIES.includes(os)) {
      throw new ValidationError(`os must be one of ${OS_FAMILIES.join(', ')}`);
    }
    if (fromDevice && fromDevice.os !== os) {
      throw new ValidationError(`that ${presetId !== undefined ? 'preset' : 'fingerprint'} is of a ${fromDevice.os} device, not ${os}`);
    }
    const now = new Date().toISOString();
    const profile: Profile = {
      name: 'New profile',
      notes: '',
      tags: [],
      languages: [],
      timezone: '',
      webrtc: FIELD_DEFAULTS.webrtc,
      webrtcPublicIp: FIELD_DEFAULTS.webrtcPublicIp,
      geolocation: null,
      proxy: null,
      matchProxy: true,
      startUrl: '',
      cameraFile: '',
      colorScheme: 'light',
      launchArgs: [],
      block: { ...NO_BLOCK },
      real: { ...NO_REAL },
      ...(fromDevice ?? generateIdentity(os, settings.kernelVersion)),
      ...input,
      ...blockOf(input, NO_BLOCK),
      ...realOf(input, NO_REAL),
      id: randomUUID(),
      createdAt: now,
      updatedAt: now,
    };
    validateProfile(profile, { deviceMemory: true });
    await mkdir(this.profileDir(profile.id), { recursive: true });
    await writeJson(join(this.profileDir(profile.id), 'profile.json'), await this.sealed(profile));
    return profile;
  }

  async updateProfile(id: string, input: ProfileInput): Promise<Profile> {
    const current = await this.getProfile(id);
    const profile: Profile = {
      ...current,
      ...input,
      ...blockOf(input, current.block),
      ...realOf(input, current.real),
      id: current.id,
      createdAt: current.createdAt,
      updatedAt: new Date().toISOString(),
    };
    // Another card, named alone, brings its own capabilities and WebGPU adapter: the old
    // card's would stay beside the new name, a mix no computer has. Without a reading
    // of it the capabilities are the machine's (none are claimed), and the adapter
    // stays as it was.
    const desktop = profile.os === 'windows' || profile.os === 'macos' || profile.os === 'linux';
    if (desktop && input.webgl !== undefined && input.webgl.renderer !== current.webgl.renderer) {
      if (!('webglCaps' in input)) profile.webglCaps = readCapabilities(profile.os as 'windows', profile.webgl.renderer);
      const adapter = readWebgpu(profile.os as 'windows', profile.webgl.renderer);
      if (!('webgpu' in input) && adapter) profile.webgpu = adapter;
    }
    // A memory value is held to its system's browser when it, or the system, is set now.
    validateProfile(profile, { deviceMemory: 'deviceMemory' in input || 'os' in input });
    await writeJson(join(this.profileDir(id), 'profile.json'), await this.sealed(profile));
    return profile;
  }

  /**
   * A new profile with the settings of `id` (name, tags, proxy, place, start page) and
   * a device identity of its own: sites see a different device, as they should for a
   * second account. Cookies and other browser data are not copied.
   */
  async duplicateProfile(id: string): Promise<Profile> {
    const source = await this.getProfile(id);
    return this.createProfile({
      name: `${source.name} copy`.slice(0, 200), notes: source.notes, tags: [...source.tags], os: source.os,
      languages: [...source.languages], timezone: source.timezone, webrtc: source.webrtc,
      proxy: source.proxy ? { ...source.proxy } : null, matchProxy: source.matchProxy, startUrl: source.startUrl, cameraFile: source.cameraFile,
      colorScheme: source.colorScheme, launchArgs: [...source.launchArgs], block: { ...source.block },
      real: { ...source.real },
    });
  }

  /** Deletes the profile together with its browser data. */
  async deleteProfile(id: string): Promise<void> {
    await this.getProfile(id);
    await rm(this.profileDir(id), { recursive: true, force: true, maxRetries: 5, retryDelay: 200 });
  }
}
