"""Applies the in-place edit of patch 0100 to a Chromium checkout: an Android profile's
page finds only the font names a phone answers to.

Android's font list (fonts.xml) names its families by the generic names (sans-serif,
serif, monospace, cursive, ...) and answers a few names of other systems' fonts by
mapping them onto its own faces: Arial, Helvetica, Tahoma and Verdana are Roboto,
Times New Roman, Georgia and Palatino are Noto Serif, Courier New is Cutive Mono,
Monaco is Droid Sans Mono. A font's own name is not among them. Three Galaxies read
on 2026-12-10 (S25 Ultra, S26 Ultra, Z Fold7) found exactly twelve names of the
reading page's candidates, and not Roboto, Noto Sans, Noto Serif, Noto Sans CJK JP,
Noto Color Emoji or "Arial Black", all of which a Proteus phone profile had found.

The manager now claims only the names a phone answers to (ANDROID_FONTS), and the
kernel's filter (kernel/src/.../proteus_font_filter.cc, this patch) does two things
more for a mobile profile whose platform is Android:
  - a family with a style word on the end is not found by its family's name: a
    phone's "Arial Black" is not Arial, where Windows' is the Black face of Arial;
  - Noto Color Emoji, which the profile claims so that emoji are drawn with it
    (patch 0064), is not found by name.
And the emoji lookup of patch 0064 is made as a generic family's font is
(ProteusGenericFontLookupScope), so the filter does not hide the font from it.

An iPhone (Safari 27.2, read the same day) did not find "Arial Black" either, so the
first of the two holds for an iPhone profile as well.
usage: 0100_android_font_names.py <chromium-src-dir>   (after 0064)"""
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
        sys.exit(f"{rel}: expected exactly one anchor, found {text.count(old)}")
    path.write_text(text.replace(old, new), encoding="utf-8", newline="\n")
    print("edited:", rel)


edit(
    WIN,
    "    const FontPlatformData* data = GetFontPlatformData(\n"
    "        font_description, FontFaceCreationParams(noto_emoji));\n",
    "    // Proteus: see patch 0100. The profile claims the font for its emoji, but a\n"
    "    // phone's page may not find it by name.\n"
    "    ProteusGenericFontLookupScope proteus_emoji_lookup(true);\n"
    "    const FontPlatformData* data = GetFontPlatformData(\n"
    "        font_description, FontFaceCreationParams(noto_emoji));\n",
)
edit(
    WIN,
    '#include "third_party/blink/renderer/platform/fonts/font_platform_data.h"\n',
    '#include "third_party/blink/renderer/platform/fonts/font_platform_data.h"\n'
    '#include "third_party/blink/renderer/platform/fonts/proteus_font_filter.h"\n',
)
