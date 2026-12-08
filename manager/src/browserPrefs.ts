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
 * The generic-family fonts to write for `profile` on a machine of `hostPlatform`, or
 * undefined when the browser's own are right: on Windows they already are Windows',
 * and no reading says what another system's Chrome has.
 */
export function genericFontsFor(profile: Pick<Profile, 'os'>, hostPlatform: NodeJS.Platform = process.platform): Readonly<Record<string, string>> | undefined {
  return profile.os === 'windows' && hostPlatform !== 'win32' ? WINDOWS_GENERIC_FONTS : undefined;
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

/**
 * Before the browser starts: its settings file in `userDataDir` names the claimed
 * system's fonts for the generic families. Called while the browser is not running,
 * which is the only time the file is the manager's to write.
 */
export async function prepareBrowserPreferences(userDataDir: string, profile: Pick<Profile, 'os'>,
                                                hostPlatform: NodeJS.Platform = process.platform): Promise<void> {
  const fonts = genericFontsFor(profile, hostPlatform);
  if (fonts === undefined) return;
  const folder = join(userDataDir, 'Default');
  const file = join(folder, 'Preferences');
  const current = await readFile(file, 'utf8').catch(() => undefined);
  const next = withGenericFonts(current, fonts);
  if (next === undefined) return;
  await mkdir(folder, { recursive: true });
  await writeFile(file, next, 'utf8');
}
