"""Applies the in-place edit of patch 0059 to a Chromium checkout: a Windows profile on a
machine that is not Windows has the CSS system colours of Windows.

A page reads a system colour by giving it to an element (`background-color: LinkText`)
and asking for the computed style. The same Windows profile was read on Windows 11 and
on a Linux server, 42 colour names each in the light and the dark scheme. Nine differed
in the light scheme and one in the dark:

  name                                         Windows           Linux
  ActiveText, LinkText                         rgb(0, 102, 204)  rgb(255, 0, 0), rgb(0, 0, 238)
  VisitedText                                  rgb(0, 102, 204)  rgb(85, 26, 139)
  ButtonFace, ButtonHighlight, ButtonShadow,
  ThreeDFace                                   rgb(240, 240, 240)  rgb(239, 239, 239)
  GrayText                                     rgb(109, 109, 109)  rgb(128, 128, 128)
  Highlight                                    rgb(0, 120, 215)  rgba(0, 65, 198, 0.8)
  Highlight (dark)                             rgb(25, 103, 210) rgba(0, 65, 198, 0.8)

creepjs.com counts a red ActiveText among its signs of a browser without a window. A
profile whose system is Windows now answers with the Windows column wherever the
kernel itself is not on Windows; there the machine's own colours stay, a user's accent
colour among them. Other systems' profiles are not touched: no reading says what a
Mac's are.

Chrome on Linux also styles two form controls its own way (html/resources/linux.css):
a `select` has the face of a button (`ButtonFace`, where Windows and macOS have the
white of a field) and a slider's colour is #9d968e (elsewhere #101010). Read from the
same profile: `select` rgb(239, 239, 239) on the server and rgb(255, 255, 255) on
Windows, `input[type=range]` rgb(157, 150, 142) and rgb(16, 16, 16). A profile of
another system than Linux is not given that sheet.
usage: 0059_windows_system_colours.py <chromium-src-dir>"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
THEME = "third_party/blink/renderer/core/layout/layout_theme.cc"
LINUX = "third_party/blink/renderer/core/layout/layout_theme_linux.cc"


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
    '#include "ui/color/color_provider.h"\n',
    '#include "ui/color/color_provider.h"\n'
    '#include "base/proteus/proteus_config.h"\n'
    '#include "build/build_config.h"\n',
)
edit(
    THEME,
    "Color LayoutTheme::SystemColor(CSSValueID css_value_id,\n"
    "                               const ColorThemeInfo& theme_info) const {\n",
    "#if !BUILDFLAG(IS_WIN)\n"
    "// Proteus: see patch 0059. The colours Chrome on Windows 11 gives these names,\n"
    "// where they are not what this system gives them. False when the name is not\n"
    "// one of them or the profile is not a Windows computer's.\n"
    "static bool ProteusWindowsSystemColor(CSSValueID css_value_id,\n"
    "                                      mojom::blink::ColorScheme color_scheme,\n"
    "                                      Color* color) {\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    '  if (!proteus.active || proteus.mobile ||\n'
    '      !proteus.ua_data || proteus.ua_data->platform != "Windows") {\n'
    "    return false;\n"
    "  }\n"
    "  const bool dark = color_scheme == mojom::blink::ColorScheme::kDark;\n"
    "  if (css_value_id == CSSValueID::kHighlight) {\n"
    "    *color = Color::FromRGBA32(dark ? 0xFF1967D2 : 0xFF0078D7);\n"
    "    return true;\n"
    "  }\n"
    "  if (dark) {\n"
    "    return false;\n"
    "  }\n"
    "  switch (css_value_id) {\n"
    "    case CSSValueID::kActivetext:\n"
    "    case CSSValueID::kLinktext:\n"
    "    case CSSValueID::kVisitedtext:\n"
    "      *color = Color::FromRGBA32(0xFF0066CC);\n"
    "      return true;\n"
    "    case CSSValueID::kButtonface:\n"
    "    case CSSValueID::kButtonhighlight:\n"
    "    case CSSValueID::kButtonshadow:\n"
    "    case CSSValueID::kThreedface:\n"
    "      *color = Color::FromRGBA32(0xFFF0F0F0);\n"
    "      return true;\n"
    "    case CSSValueID::kGraytext:\n"
    "      *color = Color::FromRGBA32(0xFF6D6D6D);\n"
    "      return true;\n"
    "    default:\n"
    "      return false;\n"
    "  }\n"
    "}\n"
    "#endif\n"
    "\n"
    "Color LayoutTheme::SystemColor(CSSValueID css_value_id,\n"
    "                               const ColorThemeInfo& theme_info) const {\n"
    "#if !BUILDFLAG(IS_WIN)\n"
    "  Color proteus_color;\n"
    "  if (ProteusWindowsSystemColor(css_value_id, theme_info.color_scheme,\n"
    "                                &proteus_color)) {\n"
    "    return proteus_color;\n"
    "  }\n"
    "#endif\n",
)

# The sheet only Chrome on Linux has.
edit(
    LINUX,
    '#include "third_party/blink/renderer/core/layout/layout_theme_linux.h"\n',
    '#include "third_party/blink/renderer/core/layout/layout_theme_linux.h"\n'
    "\n"
    '#include "base/proteus/proteus_config.h"\n',
)
edit(
    LINUX,
    "String LayoutThemeLinux::ExtraDefaultStyleSheet() {\n",
    "String LayoutThemeLinux::ExtraDefaultStyleSheet() {\n"
    "  // Proteus: see patch 0059.\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  if (proteus.active && proteus.ua_data && !proteus.ua_data->platform.empty() &&\n"
    '      proteus.ua_data->platform != "Linux") {\n'
    "    return LayoutThemeDefault::ExtraDefaultStyleSheet();\n"
    "  }\n",
)

