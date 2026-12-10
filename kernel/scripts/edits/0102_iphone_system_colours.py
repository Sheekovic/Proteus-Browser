"""Applies the in-place edit of patch 0102 to a Chromium checkout: an iPhone profile has
the CSS system colours of Safari on an iPhone.

An iPhone profile had what Chrome on the machine gives these names. Safari on an
iPhone (Safari 27.2, a 440-wide iPhone, through the reading page, donated 2026-12-10)
gives WebKit's own, and beside an iPhone profile on Windows 11, 26 of 42 names differ
in the light scheme and 23 in the dark:

  name                                  light               dark
  AccentColor                           rgb(0, 122, 255)    rgb(0, 122, 255)
  AccentColorText, HighlightText        rgb(0, 0, 0)        rgb(0, 0, 0)
  ActiveText                            rgb(255, 0, 0)      rgb(255, 158, 158)
  ButtonBorder, ActiveBorder,
  InactiveBorder, WindowFrame, and
  ThreeDDarkShadow, ThreeDHighlight,
  ThreeDLightShadow, ThreeDShadow       white               white (as before)
  ButtonFace, ButtonHighlight,
  ButtonShadow, ThreeDFace,
  SelectedItem                          rgb(192, 192, 192)  rgb(192, 192, 192)
  GrayText                              rgb(128, 128, 128)  (as before)
  Highlight                             rgb(181, 213, 255)  rgb(181, 213, 255)
  LinkText                              rgb(0, 0, 238)      (as before)
  VisitedText                           rgb(85, 26, 139)    (as before)
  ActiveCaption                         black               white
  ButtonText, FieldText,
  SelectedItemText                      (as before)         black
  Field                                 (as before)         white
  Canvas, AppWorkspace, Background,
  InactiveCaption, InfoBackground,
  Menu, Scrollbar, Window               (as before)         black

The light scheme's link colours and highlight are WebKit's long-standing defaults.
An iPhone profile is a phone's (mobile) without client hints (Safari has none) whose
user agent names an iPhone or an iPad.
usage: 0102_iphone_system_colours.py <chromium-src-dir>   (after 0101)"""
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
    "// Proteus: see patch 0102. The colours Safari on an iPhone gives these names,\n"
    "// where Chrome gives others. False when the name is not one of them or the\n"
    "// profile is not an iPhone's.\n"
    "static bool ProteusIphoneSystemColor(CSSValueID css_value_id,\n"
    "                                     mojom::blink::ColorScheme color_scheme,\n"
    "                                     Color* color) {\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  if (!proteus.active || !proteus.mobile || proteus.ua_data ||\n"
    '      (proteus.user_agent.find("iPhone") == std::string::npos &&\n'
    '       proteus.user_agent.find("iPad") == std::string::npos)) {\n'
    "    return false;\n"
    "  }\n"
    "  const bool dark = color_scheme == mojom::blink::ColorScheme::kDark;\n"
    "  switch (css_value_id) {\n"
    "    case CSSValueID::kAccentcolor:\n"
    "      *color = Color::FromRGBA32(0xFF007AFF);\n"
    "      return true;\n"
    "    case CSSValueID::kAccentcolortext:\n"
    "    case CSSValueID::kHighlighttext:\n"
    "      *color = Color::FromRGBA32(0xFF000000);\n"
    "      return true;\n"
    "    case CSSValueID::kActivetext:\n"
    "      *color = Color::FromRGBA32(dark ? 0xFFFF9E9E : 0xFFFF0000);\n"
    "      return true;\n"
    "    case CSSValueID::kButtonborder:\n"
    "    case CSSValueID::kActiveborder:\n"
    "    case CSSValueID::kInactiveborder:\n"
    "    case CSSValueID::kWindowframe:\n"
    "    case CSSValueID::kThreeddarkshadow:\n"
    "    case CSSValueID::kThreedhighlight:\n"
    "    case CSSValueID::kThreedlightshadow:\n"
    "    case CSSValueID::kThreedshadow:\n"
    "      *color = Color::FromRGBA32(0xFFFFFFFF);\n"
    "      return true;\n"
    "    case CSSValueID::kButtonface:\n"
    "    case CSSValueID::kButtonhighlight:\n"
    "    case CSSValueID::kButtonshadow:\n"
    "    case CSSValueID::kThreedface:\n"
    "    case CSSValueID::kSelecteditem:\n"
    "      *color = Color::FromRGBA32(0xFFC0C0C0);\n"
    "      return true;\n"
    "    case CSSValueID::kHighlight:\n"
    "      *color = Color::FromRGBA32(0xFFB5D5FF);\n"
    "      return true;\n"
    "    case CSSValueID::kActivecaption:\n"
    "      *color = Color::FromRGBA32(dark ? 0xFFFFFFFF : 0xFF000000);\n"
    "      return true;\n"
    "    default:\n"
    "      break;\n"
    "  }\n"
    "  if (dark) {\n"
    "    switch (css_value_id) {\n"
    "      case CSSValueID::kButtontext:\n"
    "      case CSSValueID::kFieldtext:\n"
    "      case CSSValueID::kSelecteditemtext:\n"
    "      case CSSValueID::kCanvas:\n"
    "      case CSSValueID::kAppworkspace:\n"
    "      case CSSValueID::kBackground:\n"
    "      case CSSValueID::kInactivecaption:\n"
    "      case CSSValueID::kInfobackground:\n"
    "      case CSSValueID::kMenu:\n"
    "      case CSSValueID::kScrollbar:\n"
    "      case CSSValueID::kWindow:\n"
    "        *color = Color::FromRGBA32(0xFF000000);\n"
    "        return true;\n"
    "      case CSSValueID::kField:\n"
    "        *color = Color::FromRGBA32(0xFFFFFFFF);\n"
    "        return true;\n"
    "      default:\n"
    "        return false;\n"
    "    }\n"
    "  }\n"
    "  switch (css_value_id) {\n"
    "    case CSSValueID::kGraytext:\n"
    "      *color = Color::FromRGBA32(0xFF808080);\n"
    "      return true;\n"
    "    case CSSValueID::kLinktext:\n"
    "      *color = Color::FromRGBA32(0xFF0000EE);\n"
    "      return true;\n"
    "    case CSSValueID::kVisitedtext:\n"
    "      *color = Color::FromRGBA32(0xFF551A8B);\n"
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
    "    Color android_color;\n",
    FUNCTION +
    "Color LayoutTheme::SystemColor(CSSValueID css_value_id,\n"
    "                               const ColorThemeInfo& theme_info) const {\n"
    "  {\n"
    "    Color iphone_color;\n"
    "    if (ProteusIphoneSystemColor(css_value_id, theme_info.color_scheme,\n"
    "                                 &iphone_color)) {\n"
    "      return iphone_color;\n"
    "    }\n"
    "  }\n"
    "  {\n"
    "    Color android_color;\n",
)
