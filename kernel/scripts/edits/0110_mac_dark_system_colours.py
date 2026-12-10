"""Applies the in-place edit of patch 0110 to a Chromium checkout: a Mac profile has
the selection colours of Chrome on a Mac in the dark scheme too.

Patch 0067 gave a Mac profile the light-scheme colours of Chrome on a Mac and left
the dark scheme, which had not been read, to the machine. Google Chrome 158 on a Mac
(macOS 26.6.2, Apple silicon, read 2026-12-10) gives 42 system colours in the dark
scheme; beside a Mac profile on Windows 11 two differ:

  name             Chrome on a Mac            Mac profile on Windows
  Highlight        rgba(179, 215, 255, 0.8)   rgb(25, 103, 210)
  HighlightText    rgb(0, 0, 0)               rgb(255, 255, 255)

A Mac profile now has the Mac's in the dark scheme as well: the highlight is that of
a Mac with the default accent colour, as in 0067. The other forty agree already.
usage: 0110_mac_dark_system_colours.py <chromium-src-dir>   (after 0067)"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
THEME = "third_party/blink/renderer/core/layout/layout_theme.cc"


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


FUNCTION = (
    "// Proteus: see patch 0110. The selection colours Chrome on a Mac gives in the\n"
    "// dark scheme. False when the name is not one of them, the scheme is light or\n"
    "// the profile is not a Mac's.\n"
    "static bool ProteusMacDarkSystemColor(CSSValueID css_value_id,\n"
    "                                      mojom::blink::ColorScheme color_scheme,\n"
    "                                      Color* color) {\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  if (!proteus.active || proteus.mobile || !proteus.ua_data ||\n"
    '      proteus.ua_data->platform != "macOS" ||\n'
    "      color_scheme != mojom::blink::ColorScheme::kDark) {\n"
    "    return false;\n"
    "  }\n"
    "  switch (css_value_id) {\n"
    "    case CSSValueID::kHighlight:\n"
    "      *color = Color::FromRGBA32(0xCCB3D7FF);\n"
    "      return true;\n"
    "    case CSSValueID::kHighlighttext:\n"
    "      *color = Color::FromRGBA32(0xFF000000);\n"
    "      return true;\n"
    "    default:\n"
    "      return false;\n"
    "  }\n"
    "}\n"
    "\n"
)

edit(
    THEME,
    "static bool ProteusMacSystemColor(CSSValueID css_value_id,\n",
    FUNCTION + "static bool ProteusMacSystemColor(CSSValueID css_value_id,\n",
)

edit(
    THEME,
    "  {\n"
    "    Color mac_color;\n"
    "    if (ProteusMacSystemColor(css_value_id, theme_info.color_scheme,\n",
    "  {\n"
    "    Color mac_color;\n"
    "    if (ProteusMacDarkSystemColor(css_value_id, theme_info.color_scheme,\n"
    "                                  &mac_color)) {\n"
    "      return mac_color;  // Proteus: see patch 0110.\n"
    "    }\n"
    "    if (ProteusMacSystemColor(css_value_id, theme_info.color_scheme,\n",
)
