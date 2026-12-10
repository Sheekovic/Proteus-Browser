// What the browser keeps in its own settings file that follows from the system a
// profile claims and not from the machine: the fonts the generic families are drawn
// with.
//
// `monospace`, `serif` and the others are names for fonts the browser picks, and each
// system's Chrome picks its own: on Windows `monospace` is Consolas, on Linux it is
// whatever the machine's font configuration answers "Monospace" with. A page that
// measures text in `monospace` and in Consolas gets the same width twice on Windows.
// Read from a Windows profile on a Linux server it got 221.6 and 222.8: the generic
// family was the machine's font and the named one the profile's stand-in.
//
// Chrome reads the choice from its Preferences file, where a user's own choice in
// chrome://settings/fonts is kept too. The kernel draws the font named there as it
// draws any font the profile claims, with its stand-in where the machine lacks it.

import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import type { Profile } from './profile.ts';

/** The fonts Chrome on Windows draws the generic families with, by the settings' own names. */
export const WINDOWS_GENERIC_FONTS: Readonly<Record<string, string>> = {
  standard: 'Times New Roman',
  serif: 'Times New Roman',
  sansserif: 'Arial',
  fixed: 'Consolas',
  cursive: 'Comic Sans MS',
  fantasy: 'Impact',
  math: 'Cambria Math',
};

/**
 * The fonts Chrome on a Mac draws the generic families with, from Chrome's own
 * settings for the Mac (locale_settings_mac.grd).
 */
export const MAC_GENERIC_FONTS: Readonly<Record<string, string>> = {
  standard: 'Times',
  serif: 'Times',
  sansserif: 'Helvetica',
  fixed: 'Menlo',
  cursive: 'Apple Chancery',
  fantasy: 'Papyrus',
  math: 'STIX Two Math',
};

/**
 * What Chrome on Linux draws the generic families with, where it differs in measure
 * from what Windows and a Mac draw them with. Read with Chrome and the fonts of every
 * font package of Ubuntu 24.04 Desktop: "Monospace" is DejaVu Sans Mono, and for
 * `cursive`, `fantasy` and `math` Chrome asks for Comic Sans MS, Impact and Latin
 * Modern Math (locale_settings_linux.grd), turns down the fonts the font
 * configuration offers in their place, and draws the standard font, Liberation Serif.
 * Times New Roman has its measures and is on every Windows and Mac. `serif` and
 * `sans-serif` are not here: Linux draws them with fonts made to the measures of Times
 * New Roman and Arial, which is what the other systems' own have.
 */
export const LINUX_GENERIC_FONTS: Readonly<Record<string, string>> = {
  fixed: 'DejaVu Sans Mono',
  cursive: 'Times New Roman',
  fantasy: 'Times New Roman',
  math: 'Times New Roman',
};

/**
 * Android has families of its own by the generic names, and Chrome there asks for
 * them by those names: its font list (fonts.xml) answers `monospace` with Droid Sans
 * Mono and `cursive` with Dancing Script. (`serif` and `sans-serif`, Noto Serif and
 * Roboto, the kernel already draws so for a phone.) Its standard font, which text in
 * a name nobody has is drawn with, is Roboto: a Galaxy's Chrome measured text in
 * "Helvetica Neue" or "SF Pro" as Roboto, where a profile on Windows took Windows'
 * standard, Times New Roman, and drew it as Noto Serif. It has no family called
 * `fantasy`, and Chrome there picks no font for `math` (font_selector.cc), so text in
 * either is drawn with that standard one too.
 */
export const ANDROID_GENERIC_FONTS: Readonly<Record<string, string>> = {
  standard: 'Roboto',
  fixed: 'Droid Sans Mono',
  cursive: 'Dancing Script',
  fantasy: 'Roboto',
  math: 'Roboto',
};

/**
 * Every browser on an iPhone is WebKit, whose own choices there are Courier for
 * `monospace`, Snell Roundhand for `cursive` and Papyrus for `fantasy`, with Times
 * and Helvetica.
 */
export const IOS_GENERIC_FONTS: Readonly<Record<string, string>> = {
  standard: 'Times',
  serif: 'Times',
  sansserif: 'Helvetica',
  fixed: 'Courier',
  cursive: 'Snell Roundhand',
  fantasy: 'Papyrus',
};

/**
 * Families the kernel never hides, whatever the profile claims (kAlwaysAllowed in
 * proteus_font_filter.cc): pages find them on every system.
 */
const ALWAYS_SHOWN = ['arial', 'times new roman', 'courier new', 'helvetica', 'times', 'courier'];

type Claims = Pick<Profile, 'os'> & Partial<Pick<Profile, 'fonts' | 'block'>>;

/**
 * The generic-family fonts to write for `profile` on a machine of `hostPlatform`, or
 * undefined when the browser's own are right: on the claimed system they already are
 * that system's.
 *
 * A family is written only when the profile claims its font: a font the profile does
 * not claim is hidden from pages, and a generic family naming it would be drawn with
 * whatever the machine falls back to.
 */
export function genericFontsFor(profile: Claims, hostPlatform: NodeJS.Platform = process.platform): Readonly<Record<string, string>> | undefined {
  const all = profile.os === 'windows' && hostPlatform !== 'win32' ? WINDOWS_GENERIC_FONTS
    : profile.os === 'macos' && hostPlatform !== 'darwin' ? MAC_GENERIC_FONTS
    : profile.os === 'linux' && hostPlatform !== 'linux' ? LINUX_GENERIC_FONTS
    // No kernel runs on a phone, so a phone's profile is always on another system.
    : profile.os === 'android' ? ANDROID_GENERIC_FONTS
    : profile.os === 'ios' ? IOS_GENERIC_FONTS
    : undefined;
  if (all === undefined || profile.fonts === undefined || profile.fonts.length === 0) return all;
  // A phone's own fonts are not names a page can find there (ANDROID_FONTS), so a phone
  // profile claims none of them; the kernel looks the generic families' fonts up
  // without the profile's list, and they are all Proteus's own.
  if (profile.os === 'android') return all;
  const claimed = new Set([...profile.fonts.map((font) => font.toLowerCase()), ...ALWAYS_SHOWN]);
  const kept = Object.entries(all).filter(([, font]) => claimed.has(font.toLowerCase()));
  if (kept.length === Object.keys(all).length) return all;
  return kept.length === 0 ? undefined : Object.fromEntries(kept);
}

type Json = Record<string, unknown>;

function child(parent: Json, key: string): Json {
  const value = parent[key];
  if (typeof value === 'object' && value !== null && !Array.isArray(value)) return value as Json;
  const made: Json = {};
  parent[key] = made;
  return made;
}

/**
 * `preferences` (the text of a Preferences file, or undefined when there is none)
 * with `fonts` as the default-script font of each generic family. Everything else in
 * it is kept. Returns undefined when nothing has to change, or the text cannot be
 * read as the browser's own (it is then left alone).
 */
export function withGenericFonts(preferences: string | undefined, fonts: Readonly<Record<string, string>>): string | undefined {
  let root: Json = {};
  if (preferences !== undefined && preferences.trim() !== '') {
    try {
      const parsed: unknown = JSON.parse(preferences);
      if (typeof parsed !== 'object' || parsed === null || Array.isArray(parsed)) return undefined;
      root = parsed as Json;
    } catch {
      return undefined;
    }
  }
  const families = child(child(child(root, 'webkit'), 'webprefs'), 'fonts');
  let changed = false;
  for (const [family, font] of Object.entries(fonts)) {
    // "Zyyy" is the script every text falls back to; a script with a font of its own
    // (the user's choice for Japanese, say) keeps it.
    const scripts = child(families, family);
    if (scripts.Zyyy !== font) {
      scripts.Zyyy = font;
      changed = true;
    }
  }
  return changed ? JSON.stringify(root) : undefined;
}

// The browser's value for "block" in a content setting.
const CONTENT_SETTING_BLOCK = 2;

/**
 * `preferences` (the text of a browser's Preferences file, or undefined for none) with
 * every site refused the content settings `names` when `blocked`, or with Proteus's
 * refusal taken back when not. `mark` is set beside a refusal Proteus made, so that
 * only that one is taken back when the block is lifted: one the user chose in the
 * browser stays. undefined when nothing changes or the file cannot be read as settings.
 */
function withContentBlock(preferences: string | undefined, names: readonly string[], mark: string,
                          blocked: boolean): string | undefined {
  let root: Json = {};
  if (preferences !== undefined && preferences.trim() !== '') {
    try {
      const parsed: unknown = JSON.parse(preferences);
      if (typeof parsed !== 'object' || parsed === null || Array.isArray(parsed)) return undefined;
      root = parsed as Json;
    } catch {
      return undefined;
    }
  }
  const profile = child(root, 'profile');
  const values = child(profile, 'default_content_setting_values');
  if (blocked) {
    if (profile[mark] === true && names.every((name) => values[name] === CONTENT_SETTING_BLOCK)) return undefined;
    for (const name of names) values[name] = CONTENT_SETTING_BLOCK;
    profile[mark] = true;
    return JSON.stringify(root);
  }
  if (profile[mark] !== true) return undefined;
  for (const name of names) delete values[name];
  delete profile[mark];
  return JSON.stringify(root);
}

/** The position refused to every site, or Proteus's refusal of it taken back (see withContentBlock). */
export function withLocationBlock(preferences: string | undefined, blocked: boolean): string | undefined {
  return withContentBlock(preferences, ['geolocation'], 'proteus_blocked_location', blocked);
}

/**
 * The camera and the microphone refused to every site, or Proteus's refusal of them
 * taken back. A page still lists the devices, without their names, as it does for any
 * site not allowed them; getUserMedia fails as on a browser whose user said no.
 */
export function withMediaBlock(preferences: string | undefined, blocked: boolean): string | undefined {
  return withContentBlock(preferences, ['media_stream_camera', 'media_stream_mic'], 'proteus_blocked_media', blocked);
}

/**
 * Before the browser starts: its settings file in `userDataDir` names the claimed
 * system's fonts for the generic families, and refuses every site the position, the
 * camera and the microphone when the profile blocks them. Called while the browser is not running, which is the only
 * time the file is the manager's to write.
 */
export async function prepareBrowserPreferences(userDataDir: string, profile: Claims,
                                                hostPlatform: NodeJS.Platform = process.platform): Promise<void> {
  const folder = join(userDataDir, 'Default');
  const file = join(folder, 'Preferences');
  const current = await readFile(file, 'utf8').catch(() => undefined);
  let next = current;
  const fonts = genericFontsFor(profile, hostPlatform);
  if (fonts !== undefined) next = withGenericFonts(next, fonts) ?? next;
  next = withLocationBlock(next, profile.block?.location === true) ?? next;
  next = withMediaBlock(next, profile.block?.media === true) ?? next;
  if (next === undefined || next === current) return;
  await mkdir(folder, { recursive: true });
  await writeFile(file, next, 'utf8');
}
