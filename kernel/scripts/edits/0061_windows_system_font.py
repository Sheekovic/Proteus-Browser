"""Applies the in-place edit of patch 0061 to a Chromium checkout: a Windows profile on
Linux has Windows' system font.

Two things a page reads name the system's own font. `system-ui` is a font family like
any other, and text set in it has that font's widths; `font: menu`, `small-caption`
and `status-bar` are whole fonts of the system, and the computed style says which.
Read from the same Windows profile on Windows 11 and on a Linux server:

                           Windows              Linux
  font: menu               "Segoe UI" 12px      Arial 16px
  font: small-caption      "Segoe UI" 12px      Arial 16px
  font: status-bar         "Segoe UI" 12px      Arial 16px
  text in system-ui        as in Segoe UI       as in the machine's own font
                           (245.9 wide)         (261.0, where its Segoe UI is 245.8)

(`caption`, `icon` and `message-box` are Arial 16px on both.) On Linux the system font
is what the desktop says, or nothing on a server, and the three fonts are the same
default as the others. A profile whose system is Windows now has Segoe UI as its
system font and Segoe UI at 12px for the three, as Windows has at any scale; the
kernel draws Segoe UI as it draws any font the profile claims. Other systems'
profiles are not touched: a Mac's system font is not one a page can ask for by name.
usage: 0061_windows_system_font.py <chromium-src-dir>"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
CACHE = "third_party/blink/renderer/platform/fonts/linux/font_cache_linux.cc"
PROVIDER = "third_party/blink/renderer/core/layout/layout_theme_font_provider_default.cc"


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


# system-ui.
edit(
    CACHE,
    '#include "build/build_config.h"\n',
    '#include "base/proteus/proteus_config.h"\n'
    '#include "build/build_config.h"\n',
)
edit(
    CACHE,
    "const AtomicString& FontCache::SystemFontFamily() {\n"
    "  return MutableSystemFontFamily();\n",
    "const AtomicString& FontCache::SystemFontFamily() {\n"
    "  // Proteus: see patch 0061.\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  if (proteus.active && !proteus.mobile &&\n"
    '      proteus.ua_data && proteus.ua_data->platform == "Windows") {\n'
    "    DEFINE_THREAD_SAFE_STATIC_LOCAL(AtomicString, windows_system_font,\n"
    '                                    ("Segoe UI"));\n'
    "    return windows_system_font;\n"
    "  }\n"
    "  return MutableSystemFontFamily();\n",
)

# font: menu, small-caption, status-bar.
edit(
    PROVIDER,
    '#include "third_party/blink/renderer/core/css_value_keywords.h"\n',
    '#include "base/proteus/proteus_config.h"\n'
    '#include "third_party/blink/renderer/core/css_value_keywords.h"\n',
)
edit(
    PROVIDER,
    "namespace blink {\n"
    "\n"
    "// static\n"
    "const AtomicString& LayoutThemeFontProvider::SystemFontFamily(\n"
    "    CSSValueID system_font_id) {\n"
    "  return DefaultGUIFont();\n"
    "}\n"
    "\n"
    "// static\n"
    "float LayoutThemeFontProvider::SystemFontSize(CSSValueID system_font_id,\n"
    "                                              const Document* document) {\n"
    "  switch (system_font_id) {\n",
    "namespace blink {\n"
    "\n"
    "// Proteus: see patch 0061. Whether this is one of the three fonts Windows has\n"
    "// of its own, asked for by a profile of a Windows computer.\n"
    "static bool ProteusWindowsSystemFont(CSSValueID system_font_id) {\n"
    "  if (system_font_id != CSSValueID::kSmallCaption &&\n"
    "      system_font_id != CSSValueID::kMenu &&\n"
    "      system_font_id != CSSValueID::kStatusBar) {\n"
    "    return false;\n"
    "  }\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  return proteus.active && !proteus.mobile &&\n"
    '         proteus.ua_data && proteus.ua_data->platform == "Windows";\n'
    "}\n"
    "\n"
    "const AtomicString& LayoutThemeFontProvider::SystemFontFamily(\n"
    "    CSSValueID system_font_id) {\n"
    "  if (ProteusWindowsSystemFont(system_font_id)) {\n"
    '    DEFINE_STATIC_LOCAL(AtomicString, windows_system_font, ("Segoe UI"));\n'
    "    return windows_system_font;\n"
    "  }\n"
    "  return DefaultGUIFont();\n"
    "}\n"
    "\n"
    "float LayoutThemeFontProvider::SystemFontSize(CSSValueID system_font_id,\n"
    "                                              const Document* document) {\n"
    "  if (ProteusWindowsSystemFont(system_font_id)) {\n"
    "    return 12;\n"
    "  }\n"
    "  switch (system_font_id) {\n",
)
