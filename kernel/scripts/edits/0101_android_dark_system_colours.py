"""Applies the in-place edit of patch 0101 to a Chromium checkout: an Android profile has
the dark-scheme CSS system colours of Chrome on an Android phone too.

Patch 0077 gave an Android profile the phones' light-scheme colours and left the dark
scheme to the machine: no phone had been read in it. Three Galaxies were read in it
since (S25 Ultra, S26 Ultra and Z Fold7, Chrome 158, Android 17, donated 2026-12-10),
and all three answer every name alike. Beside an S25 Ultra profile on Windows 11, 12
names differ in the dark scheme:

  name                                  Chrome on the phones       Android profile
  AccentColor, AccentColorText          rgb(238, 238, 238)         rgb(0, 117, 255), white
  ButtonBorder, ActiveBorder,
  InactiveBorder, WindowFrame, and
  ThreeDDarkShadow, ThreeDHighlight,
  ThreeDLightShadow, ThreeDShadow       rgb(107, 107, 107)         rgb(255, 255, 255)
  Highlight                             rgba(85, 163, 254, 0.6)    rgba(0, 65, 198, 0.8)
  HighlightText                         rgb(59, 59, 59)            rgb(255, 255, 255)

The other 30 names, SelectedItem and SelectedItemText among them, already agreed.
usage: 0101_android_dark_system_colours.py <chromium-src-dir>   (after 0077)"""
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


edit(
    THEME,
    "// Proteus: see patch 0077. The colours Chrome on an Android phone gives these\n"
    "// names in the light scheme, where a computer's Chrome gives others. False when\n"
    "// the name is not one of them, the scheme is dark or the profile is not an\n"
    "// Android phone's.\n",
    "// Proteus: see patches 0077 and 0101. The colours Chrome on an Android phone\n"
    "// gives these names, where a computer's Chrome gives others. False when the name\n"
    "// is not one of them or the profile is not an Android phone's.\n",
)
edit(
    THEME,
    '      proteus.ua_data->platform != "Android" ||\n'
    "      color_scheme == mojom::blink::ColorScheme::kDark) {\n"
    "    return false;\n"
    "  }\n"
    "  switch (css_value_id) {\n",
    '      proteus.ua_data->platform != "Android") {\n'
    "    return false;\n"
    "  }\n"
    "  if (color_scheme == mojom::blink::ColorScheme::kDark) {\n"
    "    switch (css_value_id) {\n"
    "      case CSSValueID::kAccentcolor:\n"
    "      case CSSValueID::kAccentcolortext:\n"
    "        *color = Color::FromRGBA32(0xFFEEEEEE);\n"
    "        return true;\n"
    "      case CSSValueID::kButtonborder:\n"
    "      case CSSValueID::kActiveborder:\n"
    "      case CSSValueID::kInactiveborder:\n"
    "      case CSSValueID::kWindowframe:\n"
    "      case CSSValueID::kThreeddarkshadow:\n"
    "      case CSSValueID::kThreedhighlight:\n"
    "      case CSSValueID::kThreedlightshadow:\n"
    "      case CSSValueID::kThreedshadow:\n"
    "        *color = Color::FromRGBA32(0xFF6B6B6B);\n"
    "        return true;\n"
    "      case CSSValueID::kHighlight:\n"
    "        *color = Color::FromRGBA32(0x9955A3FE);\n"
    "        return true;\n"
    "      case CSSValueID::kHighlighttext:\n"
    "        *color = Color::FromRGBA32(0xFF3B3B3B);\n"
    "        return true;\n"
    "      default:\n"
    "        return false;\n"
    "    }\n"
    "  }\n"
    "  switch (css_value_id) {\n",
)
