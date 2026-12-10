// Identities for phone profiles: Chrome on Android.
//
// A phone identity is one device model with the properties that model really has:
// its screen in CSS pixels, its pixel ratio, its GPU, its core count and memory. The
// figures are the manufacturers' published specifications; the list is short on
// purpose, since every entry has to be right as a whole.

import type { GeneratedIdentity, Rng } from './fingerprint.ts';
import { randomSeed } from './fingerprint.ts';
import { mediaDevicesFor } from './mediaDevices.ts';
import { voicesFor } from './voices.ts';
import { cleanWebGLCaps, type WebGLCaps } from './webglCaps.ts';

import { readFileSync } from 'node:fs';

interface Device {
  /** Model name as the client hints report it. */
  model: string;
  /** Screen in CSS pixels and device pixels per CSS pixel. */
  width: number;
  height: number;
  pixelRatio: number;
  /** GPU as ANGLE names it on Android, and its WebGPU architecture family. */
  gpu: string;
  gpuFamily: string;
  cores: number;
  /** navigator.deviceMemory, which Chrome on Android caps at 8. */
  memory: number;
  /** The memory it is sold with, in GB, where that is more than `memory` says. */
  ram?: number;
  /** performance.memory.jsHeapSizeLimit as the phone was read to report it. */
  heapLimit?: number;
  /** Its WebGPU adapter's limits as it was read to state them (kernel patch 0090). */
  webgpuLimits?: Record<string, number>;
  /** For a phone that was read: its WebGPU adapter's features (kernel patch 0104). */
  webgpuFeatures?: readonly string[];
  /** It has a pen besides its touch screen: (any-pointer: fine) matched (kernel patch 0093). */
  pen?: boolean;
  /**
   * The Android versions it runs, as major versions: the one it came with (or was read
   * on) to the last its maker gives it.
   */
  android: readonly [number, number];
  /**
   * What its screen shows, for the dynamic-range and color-gamut media features. Chrome
   * on Android answers sRGB for the colour gamut whatever the panel can show (both
   * phones read, Samsung's with wide-gamut panels, did), and a high dynamic range where
   * the screen is an HDR one.
   */
  screenColours: { dynamicRange: 'high' | 'standard'; colorGamut: 'srgb' | 'p3' | 'rec2020' };
  /**
   * For a phone that was read (tools/build-phone-caps.mjs): its card as it names
   * itself, what the card can do, and its WebGPU names. A phone from the list below
   * has none of these and reports the limits of the machine it runs on.
   */
  read?: { webgl: { vendor: string; renderer: string }; webglCaps: WebGLCaps | null; webgpu: { vendor: string; architecture: string } };
  /**
   * For a phone that was read: what its system's bars and Chrome's toolbar left of the
   * screen (screen.availHeight, the page's innerWidth and innerHeight). The others
   * take what a Galaxy S26 Ultra left (SYSTEM_BARS_HEIGHT, PAGE_BARS_HEIGHT).
   */
  bars?: { availHeight: number; viewWidth: number; viewHeight: number };
}

// All of these use ARM Mali GPUs, whose WebGPU family names (Bifrost, Valhall) are
// ARM's own architecture names.
// Pixels have HDR screens; these Galaxy A phones do not (the A14's is an LCD). Each
// runs from the Android it came with to the last its maker gives it: Google gives the
// Pixel 6a and 7 five years and the 8 seven, Samsung the A34 and A15 four upgrades and
// the A14 two.
const HDR = { dynamicRange: 'high', colorGamut: 'srgb' } as const;
const SDR = { dynamicRange: 'standard', colorGamut: 'srgb' } as const;
/**
 * The Android versions a profile can claim, as major versions: the last three, which
 * almost every phone in use runs (both phones read in December 2026 ran 17).
 */
const ANDROID_VERSIONS = [15, 16, 17] as const;

/** The versions of those a phone runs; the oldest it runs where it runs none of them. */
export function androidVersionsFor(device: Pick<Device, 'android'>): number[] {
  const [first, last] = device.android;
  const fits = ANDROID_VERSIONS.filter((version) => version >= first && version <= last);
  return fits.length > 0 ? fits : [Math.min(last, ANDROID_VERSIONS[ANDROID_VERSIONS.length - 1])];
}

const DEVICES: readonly Device[] = [
  { model: 'Pixel 8', width: 412, height: 915, pixelRatio: 2.625, gpu: 'Mali-G715', gpuFamily: 'valhall', cores: 9, memory: 8, android: [14, 21], screenColours: HDR },
  { model: 'Pixel 7', width: 412, height: 915, pixelRatio: 2.625, gpu: 'Mali-G710', gpuFamily: 'valhall', cores: 8, memory: 8, android: [13, 18], screenColours: HDR },
  { model: 'Pixel 6a', width: 412, height: 915, pixelRatio: 2.625, gpu: 'Mali-G78', gpuFamily: 'valhall', cores: 8, memory: 4, ram: 6, android: [12, 17], screenColours: HDR },
  { model: 'SM-A346B', width: 360, height: 780, pixelRatio: 3, gpu: 'Mali-G68 MC4', gpuFamily: 'valhall', cores: 8, memory: 8, android: [13, 17], screenColours: SDR },
  { model: 'SM-A155F', width: 360, height: 780, pixelRatio: 3, gpu: 'Mali-G57 MC2', gpuFamily: 'valhall', cores: 8, memory: 4, ram: 6, android: [14, 18], screenColours: SDR },
  { model: 'SM-A145F', width: 360, height: 780, pixelRatio: 3, gpu: 'Mali-G52 MC2', gpuFamily: 'bifrost', cores: 8, memory: 4, android: [13, 15], screenColours: SDR },
];

interface ReadPhone {
  model: string; width: number; height: number; pixelRatio: number; cores: number; memory: number;
  webgl: { vendor: string; renderer: string }; webglCaps: unknown; webgpu: { vendor: string; architecture: string };
  dynamicRange?: 'high' | 'standard'; colorGamut?: 'srgb' | 'p3' | 'rec2020'; platformVersion?: string;
  heapLimit?: number;
  availHeight?: number; viewWidth?: number; viewHeight?: number;
  webgpuLimits?: Record<string, number>;
  webgpuFeatures?: string[];
  pen?: boolean;
}
/** The phones that were read, as devices a profile can be. */
const READ_DEVICES: readonly Device[] = (JSON.parse(readFileSync(new URL('./phone-caps.json', import.meta.url), 'utf8')) as
    { android: ReadPhone[] }).android.map((phone) => ({
  model: phone.model, width: phone.width, height: phone.height, pixelRatio: phone.pixelRatio,
  gpu: /ANGLE \([^,]+, ([^,]+),/.exec(phone.webgl.renderer)?.[1] ?? phone.webgl.renderer, gpuFamily: phone.webgpu.architecture,
  cores: phone.cores, memory: Math.min(8, phone.memory),
  ...(phone.heapLimit ? { heapLimit: phone.heapLimit } : {}),
  ...(phone.webgpuLimits ? { webgpuLimits: phone.webgpuLimits } : {}),
  ...(phone.webgpuFeatures ? { webgpuFeatures: phone.webgpuFeatures } : {}),
  ...(phone.pen ? { pen: true } : {}),
  ...(phone.availHeight && phone.viewWidth && phone.viewHeight
    ? { bars: { availHeight: phone.availHeight, viewWidth: phone.viewWidth, viewHeight: phone.viewHeight } } : {}),
  // The Android it was read on, or a later one.
  android: [phone.platformVersion ? Number(phone.platformVersion.split('.')[0]) : ANDROID_VERSIONS[0], ANDROID_VERSIONS[ANDROID_VERSIONS.length - 1]],
  // What it showed when it was read; a reading from before the page read it, the
  // colours Chrome on Android answers for an HDR screen, as every phone read since has.
  screenColours: phone.dynamicRange && phone.colorGamut ? { dynamicRange: phone.dynamicRange, colorGamut: phone.colorGamut } : HDR,
  read: { webgl: phone.webgl, webglCaps: cleanWebGLCaps(phone.webglCaps), webgpu: phone.webgpu },
}));

const GiB = 2 ** 30;
const MiB = 2 ** 20;

/**
 * performance.memory.jsHeapSizeLimit on an Android phone sold with `ramGb` of memory,
 * before Chrome rounds it (kernel patch 0086 has the kernel report it, rounded). V8
 * sets aside a quarter of the memory Android says the phone has, at most 4 GiB, and
 * three times a young generation that is 8 MiB below 8 GiB and 32 MiB from there
 * (v8/src/heap/heap.cc, under V8_OS_ANDROID). Android says a phone has about 92% of
 * what it is sold with: a 12 GB Galaxy Z Fold7 was read to report 3140000000, which
 * takes between 10.7 and 11.3 GiB, and a 16 GB S26 Ultra the highest step.
 */
export function androidHeapLimit(ramGb: number): number {
  const physical = Math.floor(ramGb * 0.92 * GiB);
  const page = 256 * 1024;
  const roundUp = (bytes: number) => Math.ceil(bytes / page) * page;
  const old = roundUp(Math.min(Math.max(Math.floor(physical / 4), 256 * MiB), 4 * GiB));
  const highEnd = Math.floor(physical / GiB) >= 8;
  const semiSpace = roundUp(Math.min(Math.max(Math.floor(physical / 4 / (highEnd ? 32 : 128)), 2 * MiB), (highEnd ? 32 : 8) * MiB));
  return old + 3 * semiSpace;
}

/**
 * The heap limit an Android profile of phone `model` reports: what that phone was read
 * to report, or what its memory gives. A model not in the list is taken to have the
 * memory its profile claims.
 */
export function androidHeapLimitFor(model: string | undefined, deviceMemory: number): number {
  const device = ANDROID_DEVICES.find((phone) => phone.model === model);
  if (device === undefined) return androidHeapLimit(deviceMemory);
  return device.heapLimit ?? androidHeapLimit(device.ram ?? device.memory);
}

/**
 * The WebGPU limits an Android profile of phone `model` states, where that phone was
 * read; undefined for any other (the machine's are stated).
 */
export function androidWebgpuLimitsFor(model: string | undefined): Record<string, number> | undefined {
  return ANDROID_DEVICES.find((phone) => phone.model === model)?.webgpuLimits;
}

/**
 * The WebGPU features an Android profile of phone `model` states, where that phone was
 * read; undefined for any other (the machine's are stated).
 */
export function androidWebgpuFeaturesFor(model: string | undefined): readonly string[] | undefined {
  return ANDROID_DEVICES.find((phone) => phone.model === model)?.webgpuFeatures;
}

/** Whether phone `model` was read to have a pen (a Galaxy S Ultra's S Pen). */
export function androidHasPen(model: string | undefined): boolean {
  return ANDROID_DEVICES.find((phone) => phone.model === model)?.pen === true;
}

/** Every phone a generated identity can be: the ones that were read, and the listed ones. */
export const ANDROID_DEVICES: readonly Device[] = [...READ_DEVICES, ...DEVICES.filter((device) => !READ_DEVICES.some((read) => read.model === device.model))];


/**
 * The font family names a page can find on an Android phone. Android's font list
 * (fonts.xml) names its families by the generic names (sans-serif, serif, monospace,
 * cursive, ...) and answers a few names of other systems' fonts by mapping them onto
 * its own faces; a font's own name (Roboto, Noto Sans, Noto Serif, Noto Color Emoji,
 * Cutive Mono, ...) is not among them. Three Galaxies read on 2026-12-10 (S25 Ultra,
 * S26 Ultra, Z Fold7) found exactly these twelve of the reading page's candidates and
 * none of Android's own fonts by name, where a profile had found Roboto, Noto Sans,
 * Noto Serif, Noto Sans CJK JP and Noto Color Emoji. A phone profile claims these
 * names and hides the machine's own: a "phone" on which Segoe UI or Calibri is
 * installed is a desktop. Android's own fonts come with Proteus and draw the generic
 * families (ANDROID_GENERIC_FONTS in browserPrefs.ts, which the kernel looks up
 * without the profile's list), and each name here is drawn with one of them
 * (fontSubstitutes.ts). Noto Color Emoji is claimed only so the kernel draws emoji
 * with it (patch 0064); a kernel with patch 0100 does not let a phone profile's page
 * find it by name.
 */
export const ANDROID_FONTS: readonly string[] = [
  'Noto Color Emoji',
  'Arial', 'Helvetica', 'Tahoma', 'Verdana',
  'Baskerville', 'Georgia', 'Goudy', 'Palatino', 'Times', 'Times New Roman',
  'Courier', 'Courier New', 'Monaco',
];

/**
 * What Android and Chrome take from the screen's height, in CSS pixels, as a Galaxy
 * S26 Ultra read (a screen of 384 by 832): the system's bars leave 779 of it to apps
 * (screen.availHeight), and with Chrome's toolbar as well a page of 721. Chrome's
 * window is the whole screen around them (kernel patch 0083).
 */
const SYSTEM_BARS_HEIGHT = 53;
/**
 * The system's bar along the bottom (the gesture bar), in CSS pixels: of the height the
 * bars take, the status bar at the top has the rest, and the screen's work area starts
 * below it (screen.availTop). Read alike on three Galaxies on 2026-12-10: S25 Ultra 48
 * taken and availTop 34, S26 Ultra 53 and 39, Z Fold7 47 and 33.
 */
const NAVIGATION_BAR_HEIGHT = 14;
const PAGE_BARS_HEIGHT = 111;

/**
 * The phones an identity is drawn from when none is named: the ones that were read.
 * A listed phone that was not names a Mali card and answers with the limits of the
 * machine's own (16384 for a texture, 4095 uniform vectors, a desktop's extensions),
 * which no Mali has; a page that sets the name beside the limits finds a computer.
 * It stays for a ready-made setup that names it.
 */
export const DRAWN_ANDROID_DEVICES: readonly Device[] = READ_DEVICES.length > 0 ? READ_DEVICES : ANDROID_DEVICES;

/** A fresh Chrome-on-Android identity matching kernel version `kernelVersion`. */
export function generateAndroidIdentity(kernelVersion: string, rng: Rng, model?: string): GeneratedIdentity {
  // `model` picks one phone (a ready-made setup); otherwise one that was read.
  const device = ANDROID_DEVICES.find((candidate) => candidate.model === model) ??
    DRAWN_ANDROID_DEVICES[rng(DRAWN_ANDROID_DEVICES.length)];
  const major = kernelVersion.split('.')[0];
  const versions = androidVersionsFor(device);
  const availHeight = device.bars?.availHeight ?? device.height - SYSTEM_BARS_HEIGHT;
  return {
    seed: randomSeed(),
    os: 'android',
    // Chrome on Android reports this fixed device part whatever the phone is; the
    // model is only available through client hints.
    userAgent: `Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) ` +
               `Chrome/${major}.0.0.0 Mobile Safari/537.36`,
    platform: 'Linux armv81',
    uaData: {
      brand: 'Google Chrome',
      brands: [],
      fullVersionList: [],
      fullVersion: kernelVersion,
      platform: 'Android',
      platformVersion: `${versions[rng(versions.length)]}.0.0`,
      architecture: '',
      bitness: '',
      model: device.model,
      mobile: true,
      wow64: false,
    },
    hardwareConcurrency: device.cores,
    deviceMemory: device.memory,
    screen: {
      width: device.width, height: device.height, availWidth: device.width, availHeight, colorDepth: 24,
      availTop: device.height - availHeight - NAVIGATION_BAR_HEIGHT,
      ...device.screenColours,
    },
    webgl: device.read?.webgl ?? { vendor: 'Google Inc. (ARM)', renderer: `ANGLE (ARM, ${device.gpu}, OpenGL ES 3.2)` },
    webglCaps: device.read?.webglCaps ?? null,
    webgpu: device.read?.webgpu ?? { vendor: 'arm', architecture: device.gpuFamily },
    noise: { canvas: true, audio: true },
    fonts: [...ANDROID_FONTS],
    voices: voicesFor('android'),
    mediaDevices: mediaDevicesFor('android', rng),
    mobile: {
      viewWidth: device.bars?.viewWidth ?? device.width,
      viewHeight: device.bars?.viewHeight ?? device.height - PAGE_BARS_HEIGHT,
      deviceScaleFactor: device.pixelRatio,
      maxTouchPoints: 5,
    },
  };
}
