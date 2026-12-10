// The microphones, cameras and speakers a device reports.
//
// navigator.mediaDevices.enumerateDevices() tells every page which kinds of device a
// machine has, and tells a page that was allowed to use one their names. The names
// are the operating system's and the hardware's: a "phone" that lists a Realtek sound
// card, or a Mac with an "Integrated Webcam", has given itself away. These are the
// lists default installations show, written the way each system's browser writes them.

import { randomBytes } from 'node:crypto';

import type { OsFamily } from './profile.ts';
import { ValidationError } from './profile.ts';

export interface MediaDevice {
  label: string;
  /**
   * "default" or "communications" for the entry an operating system adds for the
   * device it would choose itself; absent for a device.
   */
  id?: 'default' | 'communications';
  /**
   * For a camera: the largest picture it gives. The kernel's stand-in camera offers
   * the usual sizes up to this one; without it, those of a computer's camera (1280 by
   * 720) or a phone's (1920 by 1080).
   */
  width?: number;
  height?: number;
}

export interface MediaDevices {
  audioInput: MediaDevice[];
  videoInput: MediaDevice[];
  audioOutput: MediaDevice[];
}

type Rng = (bound: number) => number;

const cryptoRng: Rng = (bound) => randomBytes(4).readUInt32BE(0) % bound;

const pick = <T>(rng: Rng, items: readonly T[]): T => items[rng(items.length)];

/** Chrome on Windows lists the system's chosen devices first, then each device. */
function windowsAudio(name: string): MediaDevice[] {
  return [
    { id: 'default', label: `Default - ${name}` },
    { id: 'communications', label: `Communications - ${name}` },
    { label: name },
  ];
}

// A sound chip and the laptop cameras sold with it. The numbers after a camera's name
// are its USB vendor and product ids, as Chrome prints them. These are "HD" laptop
// cameras: 1280 by 720 at most.
const WINDOWS_AUDIO = [
  { microphone: 'Microphone (Realtek(R) Audio)', speakers: 'Speakers (Realtek(R) Audio)' },
  { microphone: 'Microphone Array (Realtek(R) Audio)', speakers: 'Speakers (Realtek(R) Audio)' },
  { microphone: 'Microphone (Realtek High Definition Audio)', speakers: 'Speakers (Realtek High Definition Audio)' },
  { microphone: 'Microphone Array (Intel® Smart Sound Technology for Digital Microphones)', speakers: 'Speakers (Realtek(R) Audio)' },
] as const;
const WINDOWS_CAMERAS = [
  'Integrated Webcam (0c45:6730)', 'Integrated Camera (5986:2113)', 'HD Webcam (04f2:b6dd)',
  'HP TrueVision HD Camera (0408:5365)', 'USB2.0 HD UVC WebCam (13d3:56a2)', 'Integrated Camera (04f2:b6cb)',
] as const;

// The FaceTime HD camera of a MacBook since 2021 (Pro) and 2022 (Air) gives 1080p.
const MACS = [
  { name: 'MacBook Pro', camera: 'FaceTime HD Camera (3A71:F4B5)' },
  { name: 'MacBook Air', camera: 'FaceTime HD Camera (5B00:3AA6)' },
] as const;

/** A laptop camera of 720p, a Mac's of 1080p, a phone's of 1080p (as Chrome captures). */
const HD = { width: 1280, height: 720 } as const;
const FULL_HD = { width: 1920, height: 1080 } as const;

const LINUX_CAMERAS = [
  'Integrated Camera: Integrated C (04f2:b6cb)', 'HD WebCam: HD WebCam (04f2:b5d6)',
  'Integrated_Webcam_HD: Integrate (0c45:6717)',
] as const;

/**
 * The Macs a chip comes in, as `renderer` (the WebGL renderer) names it. An Ultra chip
 * is sold only in a Mac Studio, which has a speaker and no camera or microphone (a Mac
 * Studio with an M3 Ultra, read in December 2026, listed one audio output and nothing
 * else); a Max or Pro chip, among laptops, only in a MacBook Pro; a plain one in both.
 */
function macsFor(renderer: string | undefined): readonly { name: string; camera: string | null }[] {
  const chip = renderer?.match(/Apple M\d( Pro| Max| Ultra)?\b/);
  if (!chip) return MACS;
  if (chip[1] === ' Ultra') return [{ name: 'Mac Studio', camera: null }];
  if (chip[1]) return MACS.filter((mac) => mac.name === 'MacBook Pro');
  return MACS;
}

/**
 * The devices a default installation of `os` shows, in the order its browser lists them;
 * for a Mac, those of a Mac its graphics `renderer` comes in.
 */
export function mediaDevicesFor(os: OsFamily, rng: Rng = cryptoRng, renderer?: string): MediaDevices {
  switch (os) {
    case 'windows': {
      const audio = pick(rng, WINDOWS_AUDIO);
      return {
        audioInput: windowsAudio(audio.microphone),
        videoInput: [{ label: pick(rng, WINDOWS_CAMERAS), ...HD }],
        audioOutput: windowsAudio(audio.speakers),
      };
    }
    case 'macos': {
      const mac = pick(rng, macsFor(renderer));
      return {
        audioInput: mac.camera === null ? [] : [{ id: 'default', label: `Default - ${mac.name} Microphone (Built-in)` },
                                                { label: `${mac.name} Microphone (Built-in)` }],
        videoInput: mac.camera === null ? [] : [{ label: mac.camera, ...FULL_HD }],
        audioOutput: [{ id: 'default', label: `Default - ${mac.name} Speakers (Built-in)` },
                      { label: `${mac.name} Speakers (Built-in)` }],
      };
    }
    case 'linux':
      return {
        audioInput: [{ id: 'default', label: 'Default' }, { label: 'Built-in Audio Analog Stereo' }],
        videoInput: [{ label: pick(rng, LINUX_CAMERAS), ...HD }],
        audioOutput: [{ id: 'default', label: 'Default' }, { label: 'Built-in Audio Analog Stereo' }],
      };
    case 'android':
      // Chrome on Android names audio routes, not hardware, and numbers the cameras.
      return {
        audioInput: [{ id: 'default', label: 'Default' }, { label: 'Speakerphone' }, { label: 'Headset earpiece' }],
        videoInput: [{ label: 'camera2 1, facing front', ...FULL_HD }, { label: 'camera2 0, facing back', ...FULL_HD }],
        audioOutput: [{ id: 'default', label: 'Default' }],
      };
    case 'ios':
      // Safari lists no speakers at all.
      return {
        audioInput: [{ label: 'iPhone Microphone' }],
        videoInput: [{ label: 'Front Camera', ...FULL_HD }, { label: 'Back Camera', ...FULL_HD }],
        audioOutput: [],
      };
  }
}

const KINDS = ['audioInput', 'videoInput', 'audioOutput'] as const;
const MAX_PER_KIND = 16;

/**
 * Checks a media device list from outside and returns it in the stored form.
 * null means "this machine's devices".
 */
export function cleanMediaDevices(value: unknown): MediaDevices | null {
  if (value === null || value === undefined) return null;
  const fail = (message: string): never => { throw new ValidationError(`mediaDevices: ${message}`); };
  if (typeof value !== 'object' || Array.isArray(value)) fail('must be an object or null');
  const raw = value as Record<string, unknown>;
  for (const key of Object.keys(raw)) {
    if (!(KINDS as readonly string[]).includes(key)) fail(`unknown kind "${key}"`);
  }
  const result: MediaDevices = { audioInput: [], videoInput: [], audioOutput: [] };
  for (const kind of KINDS) {
    const list = raw[kind] ?? [];
    if (!Array.isArray(list) || list.length > MAX_PER_KIND) fail(`${kind} must be a list of at most ${MAX_PER_KIND} devices`);
    for (const entry of list as unknown[]) {
      const shape = kind === 'videoInput' ? '{label, width?, height?}' : '{label, id?}';
      if (typeof entry !== 'object' || entry === null || Array.isArray(entry)) fail(`${kind} entries must be ${shape}`);
      const { label, id, width, height, ...rest } = entry as Record<string, unknown>;
      if (Object.keys(rest).length > 0) fail(`${kind} entries must be ${shape}`);
      if ((width !== undefined || height !== undefined) && kind !== 'videoInput') fail(`only cameras have a width and height`);
      if ((width === undefined) !== (height === undefined)) fail(`${kind}: give a camera both a width and a height, or neither`);
      if (width !== undefined && (!Number.isInteger(width) || (width as number) < 160 || (width as number) > 7680 ||
          !Number.isInteger(height) || (height as number) < 120 || (height as number) > 4320)) {
        fail(`${kind}: a camera's width is 160 to 7680 and its height 120 to 4320`);
      }
      if (typeof label !== 'string' || label.trim() === '' || label.length > 200) fail(`${kind} labels must be 1 to 200 characters`);
      if (id !== undefined && id !== 'default' && id !== 'communications') fail(`${kind} ids may only be "default" or "communications"`);
      if (id !== undefined && result[kind].some((device) => device.id === id)) fail(`${kind} has more than one "${id}" entry`);
      const device: MediaDevice = id === undefined ? { label: label as string } : { id, label: label as string };
      if (width !== undefined) Object.assign(device, { width, height });
      result[kind].push(device);
    }
  }
  return result;
}
