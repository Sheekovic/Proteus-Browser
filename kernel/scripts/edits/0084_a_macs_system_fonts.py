"""Applies the in-place edits of patch 0084 to a Chromium checkout: a Mac profile has a
Mac's system fonts.

Two things a page reads name the system's own font on a Mac (patch 0061 for Windows):

  - BlinkMacSystemFont, the name Chrome gave the Mac's system font before system-ui.
    Chrome on a Mac still takes it for system-ui (style_builder_converter.cc, under
    IS_MAC), so text in it is as wide as text in system-ui. Off a Mac it is a name no
    font has: a Mac profile on Windows measured text in BlinkMacSystemFont 48 wide,
    the default font's width, where the same text in system-ui was 53.5. A page that
    sets a word in both and compares could tell. (-apple-system is Safari's name;
    Chrome on a Mac does not know it either, and it stays the default font.)
  - font: menu, small-caption and status-bar. Chrome on a Mac takes them from the same
    place as Chrome on Linux (layout_theme_font_provider_default.cc: everything but
    Windows builds it): Arial at the default size, 16px. A Mac profile on Windows read
    Windows' "Segoe UI" at 12px for the three. Patch 0062 gave Linux and Android
    profiles the default ones; a Mac's are those too.

From the source, as 0062 was for Android: the donated readings of Chrome on a Mac were
read before the reading page read the system fonts.
usage: 0084_a_macs_system_fonts.py <chromium-src-dir>   (after 0062)"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
CONVERTER = "third_party/blink/renderer/core/css/resolver/style_builder_converter.cc"
PROVIDER = "third_party/blink/renderer/core/layout/layout_theme_font_provider_win.cc"
PROTEUS_INCLUDE = '#include "base/proteus/proteus_config.h"\n'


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


# BlinkMacSystemFont is system-ui.
edit(
    CONVERTER,
    '#include "build/build_config.h"\n',
    PROTEUS_INCLUDE + '#include "build/build_config.h"\n',
)
edit(
    CONVERTER,
    "FontDescription::FamilyDescription StyleBuilderConverterBase::ConvertFontFamily(\n",
    "#if !BUILDFLAG(IS_MAC)\n"
    "// Proteus: see patch 0084. Whether the profile is a Mac computer's.\n"
    "static bool ProteusMacProfile() {\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  return proteus.active && !proteus.mobile && proteus.ua_data &&\n"
    '         proteus.ua_data->platform == "macOS";\n'
    "}\n"
    "#endif\n"
    "\n"
    "FontDescription::FamilyDescription StyleBuilderConverterBase::ConvertFontFamily(\n",
)
edit(
    CONVERTER,
    "      // If system-ui comes before BlinkMacSystemFont don't use-count.\n"
    "      count_blink_mac_system_font = false;\n"
    "    }\n"
    "#endif\n",
    "      // If system-ui comes before BlinkMacSystemFont don't use-count.\n"
    "      count_blink_mac_system_font = false;\n"
    "    }\n"
    "#else\n"
    "    // Proteus: see patch 0084. A Mac's BlinkMacSystemFont is its system-ui,\n"
    "    // as Chrome on a Mac takes it above.\n"
    "    if (IsA<CSSFontFamilyValue>(*family) &&\n"
    "        family_name == font_family_names::kBlinkMacSystemFont &&\n"
    "        ProteusMacProfile()) {\n"
    "      family_name = font_family_names::kSystemUi;\n"
    "    }\n"
    "#endif\n",
)

# font: menu, small-caption, status-bar: a Mac's are the default ones (patch 0062).
edit(
    PROVIDER,
    "// Proteus: see patch 0062. Whether the profile is a Linux computer's or an\n"
    "// Android phone's, which have no fonts of their own for menus, small captions\n"
    "// and the status bar.\n",
    "// Proteus: see patches 0062 and 0084. Whether the profile is a Linux or Mac\n"
    "// computer's or an Android phone's, which have no fonts of their own for\n"
    "// menus, small captions and the status bar.\n",
)
edit(
    PROVIDER,
    '  return proteus.ua_data->platform == "Android" ||\n'
    '         (!proteus.mobile && proteus.ua_data->platform == "Linux");\n',
    '  return proteus.ua_data->platform == "Android" ||\n'
    '         (!proteus.mobile && (proteus.ua_data->platform == "Linux" ||\n'
    '                              proteus.ua_data->platform == "macOS"));\n',
)
