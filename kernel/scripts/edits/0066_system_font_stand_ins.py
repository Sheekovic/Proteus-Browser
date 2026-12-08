"""Applies the in-place edit of patch 0066 to a Chromium checkout: `system-ui` is drawn
with the stand-in of the system font a profile claims, when the machine lacks that font.

Patches 0061 and 0063 name the claimed system's font for `system-ui` (Segoe UI for a
Windows profile, Roboto for an Android one). Blink looks that name up in
FontCache::SystemFontPlatformData, which goes to the platform directly and not through
FontCache::GetFontData, where a profile's stand-ins for fonts the machine lacks are
tried. On a Linux machine, which has no Segoe UI, `system-ui` was then drawn with the
default font: the test `sysfont` read 277.4 for text in `system-ui` where the claimed
Segoe UI (drawn with its stand-in) is 254.4. Now the stand-ins are tried there too,
after the font itself, as in GetFontData.
usage: 0066_system_font_stand_ins.py <chromium-src-dir>   (after 0063)"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
CACHE = "third_party/blink/renderer/platform/fonts/font_cache.cc"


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
    CACHE,
    "  return GetFontPlatformData(font_description, FontFaceCreationParams(family),\n"
    "                             AlternateFontName::kNoAlternate);\n"
    "}\n",
    "  if (const FontPlatformData* data = GetFontPlatformData(\n"
    "          font_description, FontFaceCreationParams(family),\n"
    "          AlternateFontName::kNoAlternate)) {\n"
    "    return data;\n"
    "  }\n"
    "  // Proteus: see patch 0066. The claimed system font may be one the machine\n"
    "  // lacks; then its stand-ins are tried, as GetFontData does.\n"
    "  for (const AtomicString& substitute : ProteusFontFamilySubstitutes(family)) {\n"
    "    if (const FontPlatformData* data = GetFontPlatformData(\n"
    "            font_description, FontFaceCreationParams(substitute),\n"
    "            AlternateFontName::kNoAlternate)) {\n"
    "      return data;\n"
    "    }\n"
    "  }\n"
    "  return nullptr;\n"
    "}\n",
)
