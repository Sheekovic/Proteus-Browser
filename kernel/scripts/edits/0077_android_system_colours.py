"""Applies the in-place edit of patch 0077 to a Chromium checkout: an Android profile has
the CSS system colours of Chrome on an Android phone.

Patch 0062 gave an Android profile Linux's colours, from the source alone: no phone had
been read. Two phones were read since (Chrome 158 on a Galaxy S26 Ultra, SM-S948B, and a
Galaxy Z Fold7, SM-F966B, Android 17, light scheme, through the reading page, donated
2026-12-09), and both answer all 42 names alike. Beside an Android profile on Windows 11,
14 names differ:

  name                                  Chrome on the phones       Android profile
  AccentColor, AccentColorText          rgb(238, 238, 238)         rgb(0, 117, 255), white
  ButtonBorder, ActiveBorder,
  InactiveBorder, WindowFrame, and
  ThreeDDarkShadow, ThreeDHighlight,
  ThreeDLightShadow, ThreeDShadow       rgb(118, 118, 118)         rgb(0, 0, 0)
  Highlight, SelectedItem               rgba(51, 181, 229, 0.4)    rgba(0, 86, 201, 0.8),
                                                                   rgb(25, 103, 210)
  HighlightText, SelectedItemText       rgb(0, 0, 0)               rgb(255, 255, 255)

The black borders and the blue accent are what Chrome on a computer gives (a Mac read
the same), so the Linux kernel's Android profile has them too. An Android profile now
has the phones' on both systems. The other 28 names already agreed. In the dark
scheme, which was not read, the machine's stay.
usage: 0077_android_system_colours.py <chromium-src-dir>   (after 0067)"""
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
    "// Proteus: see patch 0077. The colours Chrome on an Android phone gives these\n"
    "// names in the light scheme, where a computer's Chrome gives others. False when\n"
    "// the name is not one of them, the scheme is dark or the profile is not an\n"
    "// Android phone's.\n"
    "static bool ProteusAndroidSystemColor(CSSValueID css_value_id,\n"
    "                                      mojom::blink::ColorScheme color_scheme,\n"
    "                                      Color* color) {\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  if (!proteus.active || !proteus.mobile || !proteus.ua_data ||\n"
    '      proteus.ua_data->platform != "Android" ||\n'
    "      color_scheme == mojom::blink::ColorScheme::kDark) {\n"
    "    return false;\n"
    "  }\n"
    "  switch (css_value_id) {\n"
    "    case CSSValueID::kAccentcolor:\n"
    "    case CSSValueID::kAccentcolortext:\n"
    "      *color = Color::FromRGBA32(0xFFEEEEEE);\n"
    "      return true;\n"
    "    case CSSValueID::kButtonborder:\n"
    "    case CSSValueID::kActiveborder:\n"
    "    case CSSValueID::kInactiveborder:\n"
    "    case CSSValueID::kWindowframe:\n"
    "    case CSSValueID::kThreeddarkshadow:\n"
    "    case CSSValueID::kThreedhighlight:\n"
    "    case CSSValueID::kThreedlightshadow:\n"
    "    case CSSValueID::kThreedshadow:\n"
    "      *color = Color::FromRGBA32(0xFF767676);\n"
    "      return true;\n"
    "    case CSSValueID::kHighlight:\n"
    "    case CSSValueID::kSelecteditem:\n"
    "      *color = Color::FromRGBA32(0x6633B5E5);\n"
    "      return true;\n"
    "    case CSSValueID::kHighlighttext:\n"
    "    case CSSValueID::kSelecteditemtext:\n"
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
    "Color LayoutTheme::SystemColor(CSSValueID css_value_id,\n"
    "                               const ColorThemeInfo& theme_info) const {\n"
    "  {\n"
    "    Color mac_color;\n",
    FUNCTION +
    "Color LayoutTheme::SystemColor(CSSValueID css_value_id,\n"
    "                               const ColorThemeInfo& theme_info) const {\n"
    "  {\n"
    "    Color android_color;\n"
    "    if (ProteusAndroidSystemColor(css_value_id, theme_info.color_scheme,\n"
    "                                  &android_color)) {\n"
    "      return android_color;\n"
    "    }\n"
    "  }\n"
    "  {\n"
    "    Color mac_color;\n",
)
