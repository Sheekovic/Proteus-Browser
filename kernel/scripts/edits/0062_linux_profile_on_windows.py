"""Applies the in-place edit of patch 0062 to a Chromium checkout: a Linux profile on
Windows has Linux's system colours and system fonts.

Patches 0059 and 0061 gave a Windows profile on Linux what Windows has. This is the
other way round. Read from one Linux profile on Windows 11 and on a Linux server:

                           on Windows           on Linux
  ActiveText               rgb(0, 102, 204)     rgb(255, 0, 0)
  LinkText                 rgb(0, 102, 204)     rgb(0, 0, 238)
  VisitedText              rgb(0, 102, 204)     rgb(85, 26, 139)
  ButtonFace, ButtonHighlight, ButtonShadow, ThreeDFace
                           rgb(240, 240, 240)   rgb(239, 239, 239)
  GrayText                 rgb(109, 109, 109)   rgb(128, 128, 128)
  Highlight                rgb(0, 120, 215)     rgba(0, 65, 198, 0.8)
  Highlight, dark scheme   rgb(25, 103, 210)    rgba(0, 65, 198, 0.8)
  font: menu, small-caption, status-bar
                           "Segoe UI" 12px      Arial 16px

The other 33 colour names and the other three system fonts read the same on both. A
profile whose system is Linux now reads Linux's on Windows.

An Android profile read Windows' too (LinkText rgb(0, 102, 204), "Segoe UI" 12px).
Chrome on Android takes these from the same place as Chrome on Linux: only Windows and
the Mac map their own colours onto the names (ui/color/css_system_color_mixer.cc), and
Android's system fonts are the default ones (layout_theme_font_provider_default.cc).
It now reads as a Linux profile does, but for Highlight, where a phone has its own.
This is from the source: no phone was read for it. A Mac and an iPhone profile are
not touched: neither has been read.

Not here: a text field's own width (177 on Windows, 205 on Linux), which follows how
each system measures the font and is patch 0060's subject for Windows profiles only.
usage: 0062_linux_profile_on_windows.py <chromium-src-dir>   (after 0059)"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
THEME = "third_party/blink/renderer/core/layout/layout_theme.cc"
PROVIDER = "third_party/blink/renderer/core/layout/layout_theme_font_provider_win.cc"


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


# The colours. Patch 0059 left its own function and call here for the other systems.
edit(
    THEME,
    "#if !BUILDFLAG(IS_WIN)\n"
    "// Proteus: see patch 0059. The colours Chrome on Windows 11 gives these names,\n",
    "#if BUILDFLAG(IS_WIN)\n"
    "// Proteus: see patch 0062. The colours Chrome on Linux gives these names, where\n"
    "// they are not what Windows gives them, and on Android, which has the same\n"
    "// ones. False when the name is not one of them or the profile is neither's.\n"
    "static bool ProteusLinuxSystemColor(CSSValueID css_value_id,\n"
    "                                    mojom::blink::ColorScheme color_scheme,\n"
    "                                    Color* color) {\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  if (!proteus.active || !proteus.ua_data) {\n"
    "    return false;\n"
    "  }\n"
    "  const bool linux_computer =\n"
    '      !proteus.mobile && proteus.ua_data->platform == "Linux";\n'
    '  if (!linux_computer && proteus.ua_data->platform != "Android") {\n'
    "    return false;\n"
    "  }\n"
    "  if (css_value_id == CSSValueID::kHighlight) {\n"
    "    // A phone has a highlight of its own.\n"
    "    if (!linux_computer) {\n"
    "      return false;\n"
    "    }\n"
    "    *color = Color::FromRGBA32(0xCC0041C6);\n"
    "    return true;\n"
    "  }\n"
    "  if (color_scheme == mojom::blink::ColorScheme::kDark) {\n"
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
    "    default:\n"
    "      return false;\n"
    "  }\n"
    "}\n"
    "#endif\n"
    "\n"
    "#if !BUILDFLAG(IS_WIN)\n"
    "// Proteus: see patch 0059. The colours Chrome on Windows 11 gives these names,\n",
)
edit(
    THEME,
    "    return proteus_color;\n"
    "  }\n"
    "#endif\n",
    "    return proteus_color;\n"
    "  }\n"
    "#else\n"
    "  Color proteus_color;\n"
    "  if (ProteusLinuxSystemColor(css_value_id, theme_info.color_scheme,\n"
    "                              &proteus_color)) {\n"
    "    return proteus_color;\n"
    "  }\n"
    "#endif\n",
)

# font: menu, small-caption, status-bar.
edit(
    PROVIDER,
    "namespace blink {\n"
    "\n"
    "// Converts |points| to pixels. One point is 1/72 of an inch.\n",
    "namespace blink {\n"
    "\n"
    "// Proteus: see patch 0062. Whether the profile is a Linux computer's or an\n"
    "// Android phone's, which have no fonts of their own for menus, small captions\n"
    "// and the status bar.\n"
    "static bool ProteusLinuxProfile() {\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  if (!proteus.active || !proteus.ua_data) {\n"
    "    return false;\n"
    "  }\n"
    '  return proteus.ua_data->platform == "Android" ||\n'
    '         (!proteus.mobile && proteus.ua_data->platform == "Linux");\n'
    "}\n"
    "\n"
    "// Converts |points| to pixels. One point is 1/72 of an inch.\n",
)
edit(
    PROVIDER,
    "    CSSValueID system_font_id) {\n"
    "  switch (system_font_id) {\n"
    "    case CSSValueID::kSmallCaption:\n"
    "      return FontCache::SmallCaptionFontFamily();\n",
    "    CSSValueID system_font_id) {\n"
    "  if (ProteusLinuxProfile()) {\n"
    "    return DefaultGUIFont();\n"
    "  }\n"
    "  switch (system_font_id) {\n"
    "    case CSSValueID::kSmallCaption:\n"
    "      return FontCache::SmallCaptionFontFamily();\n",
)
edit(
    PROVIDER,
    "                                              const Document* document) {\n"
    "  switch (system_font_id) {\n"
    "    case CSSValueID::kSmallCaption:\n"
    "      return FontCache::SmallCaptionFontHeight();\n",
    "                                              const Document* document) {\n"
    "  if (ProteusLinuxProfile() &&\n"
    "      (system_font_id == CSSValueID::kSmallCaption ||\n"
    "       system_font_id == CSSValueID::kMenu ||\n"
    "       system_font_id == CSSValueID::kStatusBar)) {\n"
    "    return DefaultFontSize(document);\n"
    "  }\n"
    "  switch (system_font_id) {\n"
    "    case CSSValueID::kSmallCaption:\n"
    "      return FontCache::SmallCaptionFontHeight();\n",
)
edit(
    PROVIDER,
    '#include "third_party/blink/renderer/platform/fonts/font_description.h"\n',
    '#include "base/proteus/proteus_config.h"\n'
    '#include "third_party/blink/renderer/platform/fonts/font_description.h"\n',
)
