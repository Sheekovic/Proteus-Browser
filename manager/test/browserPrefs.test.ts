import assert from 'node:assert/strict';
import { mkdtemp, mkdir, readFile, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';
import { genericFontsFor, prepareBrowserPreferences, withGenericFonts, WINDOWS_GENERIC_FONTS } from '../src/browserPrefs.ts';

test('a Windows profile on another system is given Windows\' generic fonts, and nobody else', () => {
  assert.equal(genericFontsFor({ os: 'windows' }, 'linux'), WINDOWS_GENERIC_FONTS);
  assert.equal(genericFontsFor({ os: 'windows' }, 'darwin'), WINDOWS_GENERIC_FONTS);
  assert.equal(genericFontsFor({ os: 'windows' }, 'win32'), undefined, 'on Windows the browser\'s own are Windows\'');
  assert.equal(genericFontsFor({ os: 'macos' }, 'linux'), undefined, 'no reading says what a Mac\'s are');
  assert.equal(genericFontsFor({ os: 'linux' }, 'linux'), undefined);
  assert.equal(genericFontsFor({ os: 'android' }, 'linux'), undefined);
  assert.equal(WINDOWS_GENERIC_FONTS.fixed, 'Consolas');
});

test('the fonts are written into a settings file without losing what is in it', () => {
  const fresh = JSON.parse(withGenericFonts(undefined, WINDOWS_GENERIC_FONTS)!);
  assert.equal(fresh.webkit.webprefs.fonts.fixed.Zyyy, 'Consolas');
  assert.equal(fresh.webkit.webprefs.fonts.sansserif.Zyyy, 'Arial');
  assert.equal(fresh.webkit.webprefs.fonts.standard.Zyyy, 'Times New Roman');

  const kept = JSON.parse(withGenericFonts(JSON.stringify({
    profile: { name: 'Person 1' },
    webkit: { webprefs: { default_font_size: 18, fonts: { fixed: { Zyyy: 'Monospace', Jpan: 'Osaka' } } } },
  }), WINDOWS_GENERIC_FONTS)!);
  assert.equal(kept.profile.name, 'Person 1');
  assert.equal(kept.webkit.webprefs.default_font_size, 18);
  assert.equal(kept.webkit.webprefs.fonts.fixed.Zyyy, 'Consolas');
  assert.equal(kept.webkit.webprefs.fonts.fixed.Jpan, 'Osaka', 'a script\'s own font is kept');

  const done = withGenericFonts(JSON.stringify(kept), WINDOWS_GENERIC_FONTS);
  assert.equal(done, undefined, 'nothing to write when the fonts are already there');
  assert.equal(withGenericFonts('{ not json', WINDOWS_GENERIC_FONTS), undefined, 'a file that cannot be read is left alone');
  assert.equal(withGenericFonts('[1, 2]', WINDOWS_GENERIC_FONTS), undefined);
});

test('before a start the file is made, or changed, or left', async () => {
  const dir = await mkdtemp(join(tmpdir(), 'proteus-prefs-'));
  try {
    const file = join(dir, 'Default', 'Preferences');
    await prepareBrowserPreferences(dir, { os: 'windows' }, 'linux');
    assert.equal(JSON.parse(await readFile(file, 'utf8')).webkit.webprefs.fonts.fixed.Zyyy, 'Consolas');

    await writeFile(file, JSON.stringify({ browser: { has_seen_welcome_page: true } }), 'utf8');
    await prepareBrowserPreferences(dir, { os: 'windows' }, 'linux');
    const changed = JSON.parse(await readFile(file, 'utf8'));
    assert.equal(changed.browser.has_seen_welcome_page, true);
    assert.equal(changed.webkit.webprefs.fonts.serif.Zyyy, 'Times New Roman');

    const other = await mkdtemp(join(tmpdir(), 'proteus-prefs-'));
    try {
      await prepareBrowserPreferences(other, { os: 'windows' }, 'win32');
      await prepareBrowserPreferences(other, { os: 'macos' }, 'linux');
      await assert.rejects(readFile(join(other, 'Default', 'Preferences'), 'utf8'), 'nothing is written where nothing is to change');
      await mkdir(join(other, 'Default'), { recursive: true });
    } finally {
      await rm(other, { recursive: true, force: true });
    }
  } finally {
    await rm(dir, { recursive: true, force: true });
  }
});
