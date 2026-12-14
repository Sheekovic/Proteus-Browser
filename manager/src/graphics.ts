// What a profile's browser draws with on this machine.
//
// A profile claims a graphics card. On a machine that has one the browser draws with
// it. A server, a virtual machine or a remote desktop often has none a browser can
// use: only a display adapter that shows a picture (Microsoft Basic Display Adapter,
// Microsoft Remote Display Adapter, ...). Chrome draws nothing in 3D there by itself,
// so a page finds no WebGL at all on a browser that names a card.
//
// Two things are done about it:
//  - Every profile may fall back to Chrome's software renderer (SOFTWARE_FALLBACK),
//    which changes nothing where there is a card.
//  - On Windows, where the machine is seen to have no card, the browser draws with
//    Direct3D's own software device instead (WARP). It is the same Direct3D a card's
//    driver sits under, so what a page reads of WebGL (the extensions, the limits,
//    the shader precision, a context asked for "without a major performance caveat")
//    is what it reads on a machine with a card; with Chrome's software renderer the
//    list of extensions is shorter and the largest texture half the size. The kernel
//    then gives WebGPU the matching software device of Direct3D 12 (patch 0045).
// Drawing is slower than a card's either way: that cannot be hidden.
//
// A profile may leave the graphics card as the machine's (Profile.real.webgl and
// .webgpu). Where the machine has no card, its "card" is the software device itself:
// WebGL names "Microsoft Basic Render Driver" and WebGPU has no adapter, which only a
// server or a virtual machine shows, and sites refuse such a browser at once (read on
// 2026-12-14 from one profile on two servers behind the same proxy: the one with an
// RTX 4060 passed everywhere, the one without a card was refused everywhere). There a
// profile names its own card instead (cardOfItsOwn).

import { execFile } from 'node:child_process';

import type { Profile } from './profile.ts';

export type GraphicsSetting = 'auto' | 'card' | 'software';
export const GRAPHICS_SETTINGS: readonly GraphicsSetting[] = ['auto', 'card', 'software'];

/** Lets WebGL be drawn by Chrome's software renderer when nothing else can draw it. */
export const SOFTWARE_FALLBACK = '--enable-unsafe-swiftshader';

/**
 * Display adapters that show a picture and draw nothing: the basic and remote ones of
 * Windows, those of virtual machines without a passed-through card, and the screens
 * remote-control programs add.
 */
const NO_CARD = [
  /^Microsoft Basic Display/i, /^Microsoft Remote Display/i, /^Microsoft Basic Render/i, /^Microsoft Hyper-V Video/i,
  /^Microsoft Indirect Display/i, /^Standard VGA/i, /\bQXL\b/i, /\bVirtIO\b/i, /\bCirrus\b/i, /\bBochs\b/i,
  /Virtual Display/i, /Indirect Display/i, /\bIdd/i, /Mirror Driver/i, /\bRDP/i,
  /Parsec/i, /spacedesk/i, /TeamViewer/i, /AnyDesk/i, /DameWare/i, /\bVNC\b/i, /Citrix Indirect/i,
];

/** Whether none of the display adapters named is a graphics card. No names at all tell nothing. */
export function withoutCard(adapters: readonly string[]): boolean {
  const names = adapters.map((name) => name.trim()).filter((name) => name !== '');
  return names.length > 0 && names.every((name) => NO_CARD.some((pattern) => pattern.test(name)));
}

/** Runs a program and gives what it printed; fails when the program does. */
export type Run = (program: string, args: string[]) => Promise<string>;

const runProgram: Run = (program, args) => new Promise((resolve, reject) => {
  execFile(program, args, { windowsHide: true, timeout: 15_000 }, (error, stdout) => error ? reject(error) : resolve(stdout));
});

/**
 * Whether this machine has no graphics card a browser can draw with. Only Windows is
 * asked (its list of display adapters); elsewhere, and when the list cannot be had,
 * the answer is no, and the software fallback is what is left.
 */
export async function machineWithoutCard(platform: NodeJS.Platform = process.platform, run: Run = runProgram): Promise<boolean> {
  if (platform !== 'win32') return false;
  try {
    const printed = await run('powershell.exe', ['-NoProfile', '-NonInteractive', '-Command',
      '(Get-CimInstance Win32_VideoController).Name']);
    return withoutCard(printed.split(/\r?\n/));
  } catch {
    return false;
  }
}

let asked: Promise<boolean> | undefined;

/** The same for this machine, asked once while the manager runs. */
export function thisMachineWithoutCard(): Promise<boolean> {
  asked ??= machineWithoutCard();
  return asked;
}

/**
 * The kernel's arguments for drawing: `software` is whether this machine is taken to
 * have no card.
 */
export function graphicsArgs(software: boolean, platform: NodeJS.Platform = process.platform): string[] {
  if (!software || platform !== 'win32') return [SOFTWARE_FALLBACK];
  // Chrome keeps a list of adapters it will not draw with, and the software device
  // is on it: the list is what kept WebGL away, so it is not asked here.
  return [SOFTWARE_FALLBACK, '--use-angle=d3d11-warp', '--ignore-gpu-blocklist'];
}

/**
 * The profile as it starts on this machine: where the browser draws in software, a
 * profile that leaves its graphics card as the machine's names its own instead, since
 * the machine's is the software device a page takes for a server. Its own is the card
 * it was made with; a profile that has none (empty names) is left as it is.
 */
export function cardOfItsOwn(profile: Profile, software: boolean): Profile {
  if (!software || (!profile.real?.webgl && !profile.real?.webgpu)) return profile;
  const ownCard = profile.webgl.vendor !== '' && profile.webgl.renderer !== '';
  const ownAdapter = profile.webgpu.vendor !== '' || profile.webgpu.architecture !== '';
  if (!ownCard && !ownAdapter) return profile;
  return {
    ...profile,
    real: {
      ...profile.real,
      webgl: profile.real.webgl && !ownCard,
      webgpu: profile.real.webgpu && !ownAdapter,
    },
  };
}
