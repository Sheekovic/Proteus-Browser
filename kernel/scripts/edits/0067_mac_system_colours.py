"""Applies the in-place edit of patch 0067 to a Chromium checkout: a Mac profile has
the CSS system colours of Chrome on a Mac.

A page reads a system colour by giving it to an element and asking for the computed
value. Patches 0059 and 0062 give a Windows profile on Linux Windows' colours and a
Linux or Android profile on Windows Linux's; a Mac profile kept the machine's. Read
from Google Chrome 158 on a Mac (macOS 26.6, light scheme) beside a Mac profile on
Windows 11, twelve of 42 names differ:

  name                                  Chrome on a Mac            Mac profile on Windows
  ActiveText                            rgb(255, 0, 0)             rgb(0, 102, 204)
  LinkText                              rgb(0, 0, 238)             rgb(0, 102, 204)
  VisitedText                           rgb(85, 26, 139)           rgb(0, 102, 204)
  ButtonFace and its three likes        rgb(239, 239, 239)         rgb(240, 240, 240)
  GrayText                              rgb(128, 128, 128)         rgb(109, 109, 109)
  Highlight                             rgba(128, 188, 254, 0.6)   rgb(0, 120, 212)
  HighlightText                         rgb(0, 0, 0)               rgb(255, 255, 255)
  SelectedItem                          rgb(179, 215, 255)         rgb(25, 103, 210)
  SelectedItemText                      rgb(0, 0, 0)               rgb(255, 255, 255)

A Mac profile now has the Mac's, on both systems (on Linux most already agree). The
highlight is that of a Mac with the default accent colour. In the dark scheme, which
was not read, the machine's stay.
usage: 0067_mac_system_colours.py <chromium-src-dir>   (after 0062)"""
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
    "// Proteus: see patch 0067. The colours Chrome on a Mac gives these names in the\n"
    "// light scheme, where Windows or Linux give others. False when the name is not\n"
    "// one of them, the scheme is dark or the profile is not a Mac's.\n"
    "static bool ProteusMacSystemColor(CSSValueID css_value_id,\n"
    "                                  mojom::blink::ColorScheme color_scheme,\n"
    "                                  Color* color) {\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  if (!proteus.active || proteus.mobile || !proteus.ua_data ||\n"
    '      proteus.ua_data->platform != "macOS" ||\n'
    "      color_scheme == mojom::blink::ColorScheme::kDark) {\n"
    "    return false;\n"
    "  }\n"
    "  switch (css_value_id) {\n"
    "    case CSSValueID::kActivetext:\n"
    "      *color = Color::FromRGBA32(0xFFFF0000);\n"
    "      return true;\n"
    "    case CSSValueID::kLinktext:\n"
    "      *color = Color::FromRGBA32(0xFF0000EE);\n"
    "      return true;\n"
    "    case CSSValueID::kVisitedtext:\n"
    "      *color = Color::FromRGBA32(0xFF551A8B);\n"
    "      return true;\n"
    "    case CSSValueID::kButtonface:\n"
    "    case CSSValueID::kButtonhighlight:\n"
    "    case CSSValueID::kButtonshadow:\n"
    "    case CSSValueID::kThreedface:\n"
    "      *color = Color::FromRGBA32(0xFFEFEFEF);\n"
    "      return true;\n"
    "    case CSSValueID::kGraytext:\n"
    "      *color = Color::FromRGBA32(0xFF808080);\n"
    "      return true;\n"
    "    case CSSValueID::kHighlight:\n"
    "      *color = Color::FromRGBA32(0x9980BCFE);\n"
    "      return true;\n"
    "    case CSSValueID::kHighlighttext:\n"
    "    case CSSValueID::kSelecteditemtext:\n"
    "      *color = Color::FromRGBA32(0xFF000000);\n"
    "      return true;\n"
    "    case CSSValueID::kSelecteditem:\n"
    "      *color = Color::FromRGBA32(0xFFB3D7FF);\n"
    "      return true;\n"
    "    default:\n"
    "      return false;\n"
    "  }\n"
    "}\n"
    "\n"
)

edit(
    THEME,
    "Color LayoutTheme::SystemColor(CSSValueID css_value_id,\n"
    "                               const ColorThemeInfo& theme_info) const {\n"
    "#if !BUILDFLAG(IS_WIN)\n",
    FUNCTION +
    "Color LayoutTheme::SystemColor(CSSValueID css_value_id,\n"
    "                               const ColorThemeInfo& theme_info) const {\n"
    "  {\n"
    "    Color mac_color;\n"
    "    if (ProteusMacSystemColor(css_value_id, theme_info.color_scheme,\n"
    "                              &mac_color)) {\n"
    "      return mac_color;\n"
    "    }\n"
    "  }\n"
    "#if !BUILDFLAG(IS_WIN)\n",
)
