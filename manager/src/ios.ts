// Identities for iPhone profiles: Safari on iOS.
//
// Safari tells a site far less about the device than Chrome does: no model, no
// client hints, one GPU name for every iPhone. What differs between iPhones is the
// screen, so an identity is a screen size plus an iOS version. The sizes are Apple's
// published point sizes.
//
// The kernel is still Chromium. It reports Safari's identity and lacks the members
// Safari was read not to have (surface.ts), but it remains Chromium's engine underneath:
// a site that probes engine behaviour itself can still tell.

import type { GeneratedIdentity, Rng } from './fingerprint.ts';
import { randomSeed } from './fingerprint.ts';
import { mediaDevicesFor } from './mediaDevices.ts';
import { voicesFor } from './voices.ts';
import { cleanWebGLCaps } from './webglCaps.ts';

import { readFileSync } from 'node:fs';

/**
 * What Safari on an iPhone says its graphics card can do, read from a real one
 * (tools/build-phone-caps.mjs). Every iPhone names its card "Apple GPU", so the one
 * reading is every iPhone profile's; without it a profile would report the limits of
 * the machine it runs on.
 */
const READ_IPHONE = (JSON.parse(readFileSync(new URL('./phone-caps.json', import.meta.url), 'utf8')) as
    { ios: { webglCaps: unknown; webgpu?: { vendor: string; architecture: string }; webgpuLimits?: Record<string, number>; webgpuFeatures?: string[] } | null }).ios;
const READ_CAPS = cleanWebGLCaps(READ_IPHONE?.webglCaps);

/**
 * The WebGPU adapter's limits and features Safari on an iPhone states, as one was read
 * (2026-12-10); undefined where none was read. A profile states each limit where the
 * machine's is larger, and those of the machine's features that are among these
 * (kernel patches 0090 and 0104).
 */
export const IOS_WEBGPU_LIMITS: Record<string, number> | undefined = READ_IPHONE?.webgpuLimits;
export const IOS_WEBGPU_FEATURES: readonly string[] | undefined = READ_IPHONE?.webgpuFeatures;
/** How Safari's WebGPU adapter names an iPhone's card: "apple" for both, as read. */
export const IOS_WEBGPU: { vendor: string; architecture: string } = READ_IPHONE?.webgpu?.vendor
  ? { ...READ_IPHONE.webgpu } : { vendor: 'apple', architecture: 'apple' };

/** Screens in points (CSS pixels); every one of these has three device pixels per point. */
const SCREENS: readonly (readonly [number, number])[] = [
  [390, 844],  // iPhone 13, 14
  [393, 852],  // iPhone 15, 16
  [402, 874],  // iPhone 16 Pro
  [430, 932],  // iPhone 15 Plus, 16 Plus, 15 Pro Max
  [440, 956],  // iPhone 16 Pro Max, 17 Pro Max
];

/**
 * iOS versions as [user agent form, Safari version]. What a current iPhone sends, read
 * from one (iPhone 17 Pro Max, November 2026): Safari names itself 27.2, and the
 * system version in the User-Agent has stayed at 18_7. Earlier profiles claimed
 * Safari 18.5 or 18.6 and keep doing so.
 */
const VERSIONS: readonly (readonly [string, string])[] = [
  ['18_7', '27.2'],
];

/**
 * Font families iOS ships and a page can find by name (a selection of the well-known
 * ones; iOS has more). Claimed by an iPhone profile for the reason given at
 * ANDROID_FONTS in android.ts. An iPhone read on 2026-12-10 (Safari 27.2) found all of
 * these among the reading page's names, and five more it now claims too: Arial
 * Rounded MT Bold, Charter, Impact, SignPainter, and Microsoft JhengHei (which it
 * measured as PingFang SC). It did not find "Arial Black" (kernel patch 0100).
 */
export const IOS_FONTS: readonly string[] = [
  'American Typewriter', 'Apple Color Emoji', 'Apple SD Gothic Neo', 'Arial', 'Arial Rounded MT Bold', 'Avenir',
  'Avenir Next', 'Avenir Next Condensed', 'Baskerville', 'Bodoni 72', 'Bradley Hand', 'Chalkboard SE',
  'Chalkduster', 'Charter', 'Cochin', 'Copperplate', 'Courier', 'Courier New', 'Didot', 'Futura', 'Geeza Pro',
  'Georgia', 'Gill Sans', 'Helvetica', 'Helvetica Neue', 'Hiragino Sans', 'Hoefler Text', 'Impact', 'Marker Felt',
  'Menlo', 'Microsoft JhengHei', 'Noteworthy', 'Optima', 'Palatino', 'Papyrus', 'PingFang SC', 'Rockwell',
  'Savoye LET', 'SignPainter', 'Snell Roundhand', 'Symbol', 'Times New Roman', 'Trebuchet MS', 'Verdana', 'Zapfino',
];

/**
 * Height in points that the status bar and Safari's address and tool bars take from
 * the screen while they are all showing: an iPhone 17 Pro Max (956 high) read a page
 * of 796.
 */
const BARS_HEIGHT = 160;

/** A fresh Safari-on-iPhone identity. */
export function generateIosIdentity(rng: Rng, screen?: readonly [number, number]): GeneratedIdentity {
  // `screen` picks one iPhone size (a ready-made setup); otherwise any of them.
  const [width, height] = screen ?? SCREENS[rng(SCREENS.length)];
  const [osVersion, safariVersion] = VERSIONS[rng(VERSIONS.length)];
  return {
    seed: randomSeed(),
    os: 'ios',
    userAgent: `Mozilla/5.0 (iPhone; CPU iPhone OS ${osVersion} like Mac OS X) AppleWebKit/605.1.15 ` +
               `(KHTML, like Gecko) Version/${safariVersion} Mobile/15E148 Safari/604.1`,
    platform: 'iPhone',
    // Safari has no client hints; the kernel is told to offer none (kernelConfig.ts)
    // and this is never sent to it.
    uaData: {
      brands: [], fullVersionList: [], fullVersion: '', platform: 'iOS', platformVersion: '',
      architecture: '', bitness: '', model: '', mobile: true, wow64: false,
    },
    // Safari reports four cores on every iPhone and has no navigator.deviceMemory;
    // the memory value only satisfies the profile format.
    hardwareConcurrency: 4,
    deviceMemory: 4,
    screen: { width, height, availWidth: width, availHeight: height, colorDepth: 24 },
    webgl: { vendor: 'Apple Inc.', renderer: 'Apple GPU' },
    webglCaps: READ_CAPS,
    webgpu: { ...IOS_WEBGPU },
    noise: { canvas: true, audio: true },
    fonts: [...IOS_FONTS],
    voices: voicesFor('ios'),
    mediaDevices: mediaDevicesFor('ios', rng),
    mobile: { viewWidth: width, viewHeight: height - BARS_HEIGHT, deviceScaleFactor: 3, maxTouchPoints: 5 },
  };
}
