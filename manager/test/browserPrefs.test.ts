import assert from 'node:assert/strict';
import { mkdtemp, mkdir, readFile, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';
import { ANDROID_GENERIC_FONTS, IOS_GENERIC_FONTS, genericFontsFor, prepareBrowserPreferences, withGenericFonts, withLocationBlock, withMediaBlock, LINUX_GENERIC_FONTS, MAC_GENERIC_FONTS, WINDOWS_GENERIC_FONTS } from '../src/browserPrefs.ts';

test('a Windows or Mac profile on another system is given its system\'s generic fonts', () => {
  assert.equal(genericFontsFor({ os: 'windows' }, 'linux'), WINDOWS_GENERIC_FONTS);
  assert.equal(genericFontsFor({ os: 'windows' }, 'darwin'), WINDOWS_GENERIC_FONTS);
  assert.equal(genericFontsFor({ os: 'windows' }, 'win32'), undefined, 'on Windows the browser\'s own are Windows\'');
  assert.equal(genericFontsFor({ os: 'macos' }, 'linux'), MAC_GENERIC_FONTS);
  assert.equal(genericFontsFor({ os: 'macos' }, 'win32'), MAC_GENERIC_FONTS);
  assert.equal(genericFontsFor({ os: 'macos' }, 'darwin'), undefined, 'on a Mac the browser has a Mac\'s own');
  assert.equal(genericFontsFor({ os: 'linux' }, 'linux'), undefined);
  assert.equal(genericFontsFor({ os: 'linux' }, 'win32'), LINUX_GENERIC_FONTS);
  assert.equal(genericFontsFor({ os: 'linux' }, 'darwin'), LINUX_GENERIC_FONTS);
  assert.equal(LINUX_GENERIC_FONTS.serif, undefined);
  assert.equal(genericFontsFor({ os: 'linux', fonts: ['DejaVu Sans Mono', 'Ubuntu'] }, 'win32'), LINUX_GENERIC_FONTS);
  assert.deepEqual(genericFontsFor({ os: 'linux', fonts: ['Ubuntu'] }, 'win32'),
    { cursive: 'Times New Roman', fantasy: 'Times New Roman', math: 'Times New Roman' }, 'Times New Roman is never hidden');
  assert.equal(LINUX_GENERIC_FONTS.cursive, 'Times New Roman', 'Chrome on Linux draws cursive with the standard font');
  assert.equal(genericFontsFor({ os: 'android' }, 'linux'), ANDROID_GENERIC_FONTS);
  assert.equal(genericFontsFor({ os: 'ios' }, 'darwin'), IOS_GENERIC_FONTS);
  assert.equal(ANDROID_GENERIC_FONTS.fixed, 'Droid Sans Mono');
  assert.equal(ANDROID_GENERIC_FONTS.standard, 'Roboto', "a name nobody has is drawn with Roboto, as a Galaxy's Chrome draws it");
  assert.equal(IOS_GENERIC_FONTS.fixed, 'Courier');
  assert.equal(WINDOWS_GENERIC_FONTS.fixed, 'Consolas');
});

test('a family is written only when the profile claims its font', () => {
  const some = genericFontsFor({ os: 'macos', fonts: ['Menlo', 'times', 'Helvetica', 'Papyrus', 'Arial'] }, 'linux')!;
  assert.deepEqual(some, { standard: 'Times', serif: 'Times', sansserif: 'Helvetica', fixed: 'Menlo', fantasy: 'Papyrus' });
  assert.deepEqual(genericFontsFor({ os: 'macos', fonts: ['Arial'] }, 'linux'),
    { standard: 'Times', serif: 'Times', sansserif: 'Helvetica' }, 'names the kernel never hides are written');
  assert.equal(genericFontsFor({ os: 'macos', fonts: [] }, 'linux'), MAC_GENERIC_FONTS, 'no list: the machine shows its own fonts');
  assert.equal(genericFontsFor({ os: 'windows', fonts: Object.values(WINDOWS_GENERIC_FONTS) }, 'linux'), WINDOWS_GENERIC_FONTS);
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
      await prepareBrowserPreferences(other, { os: 'macos' }, 'darwin');
      await prepareBrowserPreferences(other, { os: 'linux' }, 'linux');
      await assert.rejects(readFile(join(other, 'Default', 'Preferences'), 'utf8'), 'nothing is written where nothing is to change');
      await mkdir(join(other, 'Default'), { recursive: true });
    } finally {
      await rm(other, { recursive: true, force: true });
    }
  } finally {
    await rm(dir, { recursive: true, force: true });
  }
});

test('a blocked position is refused to every site, and only Proteus\'s refusal is taken back', () => {
  const blocked = withLocationBlock(JSON.stringify({ browser: { a: 1 } }), true);
  assert.ok(blocked !== undefined);
  const parsed = JSON.parse(blocked);
  assert.equal(parsed.profile.default_content_setting_values.geolocation, 2);
  assert.equal(parsed.browser.a, 1);
  assert.equal(withLocationBlock(blocked, true), undefined, 'already so');
  const lifted = JSON.parse(withLocationBlock(blocked, false) ?? '{}');
  assert.equal(lifted.profile.default_content_setting_values.geolocation, undefined);
  // The user's own refusal, made in the browser, is not Proteus's to take back.
  const own = JSON.stringify({ profile: { default_content_setting_values: { geolocation: 2 } } });
  assert.equal(withLocationBlock(own, false), undefined);
  assert.equal(withLocationBlock(undefined, false), undefined);
  assert.equal(withLocationBlock('not json', true), undefined);
});

test('a blocked camera and microphone are refused to every site, apart from the position', () => {
  const blocked = withMediaBlock(withLocationBlock(undefined, true), true);
  assert.ok(blocked !== undefined);
  const values = JSON.parse(blocked).profile.default_content_setting_values;
  assert.equal(values.media_stream_camera, 2);
  assert.equal(values.media_stream_mic, 2);
  assert.equal(withMediaBlock(blocked, true), undefined, 'already so');
  const lifted = JSON.parse(withMediaBlock(blocked, false) ?? '{}').profile.default_content_setting_values;
  assert.equal(lifted.media_stream_camera, undefined);
  assert.equal(lifted.media_stream_mic, undefined);
  assert.equal(lifted.geolocation, 2, 'the position stays refused');
  // A camera the user refused in the browser is not Proteus's to allow again.
  const own = JSON.stringify({ profile: { default_content_setting_values: { media_stream_camera: 2 } } });
  assert.equal(withMediaBlock(own, false), undefined);
});
