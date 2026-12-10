"""Applies the in-place edit of patch 0107 to a Chromium checkout: an iPhone profile draws
Safari's names for the system font as it draws system-ui.

Safari on an iPhone (Safari 27.2, read 2026-12-10) draws -apple-system as it draws
system-ui, with its system font: text in either measured 55.84 at 16px. So do the
families font: menu and font: status-bar give there (-apple-menu and -apple-status-bar,
patch 0105), at their own sizes. An iPhone profile on Windows measured 53.53 in
system-ui and the default font's 48 in -apple-system (42 for font: menu at 14px, where
system-ui would be 46.8): no font has those names off an Apple system, and the filter
of patch 0008 hides what the profile does not list. A page that sets a word in both and
compares could tell.

For an iPhone's profile the three names are now drawn with the font system-ui is drawn
with (FontCache::SystemFontPlatformData, with patch 0066's stand-ins), before the
filter is asked. The names themselves are unchanged, as Safari reports them. Mac
profiles are left as they are: Chrome on a Mac does not know -apple-system either.
usage: 0107_iphone_system_font_names.py <chromium-src-dir>   (after 0066 and 0100)"""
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
    "  const bool proteus_by_unique_name =\n"
    "      altername_font_name == AlternateFontName::kLocalUniqueFace;\n",
    "  const bool proteus_by_unique_name =\n"
    "      altername_font_name == AlternateFontName::kLocalUniqueFace;\n"
    "  // Proteus: see patch 0107. Safari's names for an iPhone's system font are\n"
    "  // drawn as system-ui is.\n"
    "  if (!proteus_by_unique_name &&\n"
    "      altername_font_name != AlternateFontName::kLastResort &&\n"
    "      ProteusIsAppleSystemFontName(family)) {\n"
    "    ProteusGenericFontLookupScope proteus_system_lookup(true);\n"
    "    if (const FontPlatformData* platform_data =\n"
    "            SystemFontPlatformData(font_description)) {\n"
    "      return FontDataFromFontPlatformData(\n"
    "          platform_data, font_description.SubpixelAscentDescent());\n"
    "    }\n"
    "  }\n",
)

edit(
    CACHE,
    "bool FontCache::IsPlatformFamilyMatchAvailable(\n"
    "    const FontDescription& font_description,\n"
    "    const AtomicString& family) {\n",
    "bool FontCache::IsPlatformFamilyMatchAvailable(\n"
    "    const FontDescription& font_description,\n"
    "    const AtomicString& family) {\n"
    "  // Proteus: see patch 0107.\n"
    "  if (ProteusIsAppleSystemFontName(family)) {\n"
    "    ProteusGenericFontLookupScope proteus_system_lookup(true);\n"
    "    return SystemFontPlatformData(font_description) != nullptr;\n"
    "  }\n",
)
