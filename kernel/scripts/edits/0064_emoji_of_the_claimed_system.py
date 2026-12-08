"""Applies the in-place edit of patch 0064 to a Chromium checkout: on Windows, a
profile of a system whose emoji are Noto Color Emoji draws emoji with that font.

An emoji in ordinary text is drawn with whatever font the system falls back to for
it: Segoe UI Emoji on Windows, Noto Color Emoji on Android and on Linux. Noto Color
Emoji comes with Proteus and an Android or Linux profile claims it, but the Windows
kernel still fell back to the machine's. Read on Windows 11, 32px text of five emoji:

                           Android profile      Windows profile
  in sans-serif, serif, Roboto, an unknown name, `emoji`
                           162.09               162.09
  in "Noto Color Emoji"    159.38               (hidden)

and on a Linux server the Android profile's emoji are 159.38 in every family. A page
that draws an emoji and reads the canvas back (a common fingerprint) got Windows'
drawing from a phone. Now, on Windows, a profile that claims Noto Color Emoji, has a
font list and is not a Windows computer's tries that font first for an emoji, before
the machine's fallback. A Windows profile on Linux is the other way round, and
Segoe UI Emoji may not be passed on: there it stays Noto Color Emoji.
usage: 0064_emoji_of_the_claimed_system.py <chromium-src-dir>   (after 0063)"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
WIN = "third_party/blink/renderer/platform/fonts/win/font_cache_skia_win.cc"


def edit(rel, old, new):
    path = SRC / rel
    text = path.read_text(encoding="utf-8")
    if new in text:
        print("already applied:", rel)
        return
    if text.count(old) != 1:
        sys.exit("anchor not found exactly once in %s: %r" % (rel, old))
    path.write_text(text.replace(old, new), encoding="utf-8", newline="\n")
    print("edited:", rel)


edit(
    WIN,
    "const SimpleFontData* FontCache::PlatformFallbackFontForCharacter(\n"
    "    const FontDescription& font_description,\n"
    "    UChar32 character,\n"
    "    const SimpleFontData* original_font_data,\n"
    "    FontFallbackPriority fallback_priority) {\n",
    "// Proteus: see patch 0064. Whether the profile's emoji are Noto Color Emoji: it\n"
    "// claims that font and is not a Windows computer's.\n"
    "static bool ProteusEmojiAreNoto() {\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  if (!proteus.active || proteus.fonts.empty()) {\n"
    "    return false;\n"
    "  }\n"
    "  if (!proteus.mobile && proteus.ua_data &&\n"
    '      proteus.ua_data->platform == "Windows") {\n'
    "    return false;\n"
    "  }\n"
    "  for (const std::string& font : proteus.fonts) {\n"
    '    if (base::EqualsCaseInsensitiveASCII(font, "Noto Color Emoji")) {\n'
    "      return true;\n"
    "    }\n"
    "  }\n"
    "  return false;\n"
    "}\n"
    "\n"
    "const SimpleFontData* FontCache::PlatformFallbackFontForCharacter(\n"
    "    const FontDescription& font_description,\n"
    "    UChar32 character,\n"
    "    const SimpleFontData* original_font_data,\n"
    "    FontFallbackPriority fallback_priority) {\n"
    "  if ((IsEmojiPresentationEmoji(fallback_priority) ||\n"
    "       unicode::IsEmojiEmojiDefault(character)) &&\n"
    "      ProteusEmojiAreNoto()) {\n"
    "    DEFINE_THREAD_SAFE_STATIC_LOCAL(AtomicString, noto_emoji,\n"
    '                                    ("Noto Color Emoji"));\n'
    "    const FontPlatformData* data = GetFontPlatformData(\n"
    "        font_description, FontFaceCreationParams(noto_emoji));\n"
    "    if (data && data->FontContainsCharacter(character)) {\n"
    "      return FontDataFromFontPlatformData(data);\n"
    "    }\n"
    "  }\n",
)
edit(
    WIN,
    '#include "base/debug/alias.h"\n',
    '#include "base/debug/alias.h"\n'
    '#include "base/strings/string_util.h"\n',
)
