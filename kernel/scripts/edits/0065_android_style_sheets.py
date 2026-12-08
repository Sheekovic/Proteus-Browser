"""Applies the in-place edit of patch 0065 to a Chromium checkout: an Android profile
has the style sheets Chrome on Android has.

Chrome on Android styles form controls with two sheets of its own beside the one every
Chrome has: linux.css (a select's face is ButtonFace, a slider is rgb(157, 150, 142))
and android.css (date and time fields). Both come with LayoutThemeMobile, the theme
the phone uses. A phone profile turns that theme on through the browser's device
emulation (patch 0021), but the default style sheets are put together once, when the
page's process starts, with the machine's theme. Read from one Android profile:

                           on Windows 11        on a Linux server
  select background        rgb(255, 255, 255)   rgb(239, 239, 239)
  slider colour            rgb(16, 16, 16)      rgb(157, 150, 142)

so the same phone styled its controls one way on Windows and another on Linux, and
on neither had android.css. The sheets are now put together with the mobile theme for
an Android profile, on every system, so that it has what a phone has. Edit 0059's
leaving out linux.css applies to LayoutThemeLinux only and does not reach this.
usage: 0065_android_style_sheets.py <chromium-src-dir>"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
SHEETS = "third_party/blink/renderer/core/css/css_default_style_sheets.cc"
CALL = "LayoutTheme::GetTheme().ExtraDefaultStyleSheet()"
HELPER = (
    "// Proteus: see patch 0065. The sheet of the theme a phone has, for an Android\n"
    "// profile, whose mobile theme is turned on only after the sheets are made.\n"
    "static String ProteusExtraDefaultStyleSheet() {\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  if (proteus.active && proteus.mobile && proteus.ua_data &&\n"
    '      proteus.ua_data->platform == "Android") {\n'
    "    // What LayoutThemeMobile::ExtraDefaultStyleSheet() gives.\n"
    "    return StrCat(\n"
    "        {LayoutTheme::GetTheme().LayoutTheme::ExtraDefaultStyleSheet(),\n"
    "         UncompressResourceAsASCIIString(IDR_UASTYLE_THEME_CHROMIUM_LINUX_CSS),\n"
    "         UncompressResourceAsASCIIString(\n"
    "             IDR_UASTYLE_THEME_CHROMIUM_ANDROID_CSS)});\n"
    "  }\n"
    "  return LayoutTheme::GetTheme().ExtraDefaultStyleSheet();\n"
    "}\n"
    "\n"
)

path = SRC / SHEETS
text = path.read_text(encoding="utf-8")
if "ProteusExtraDefaultStyleSheet" in text:
    print("already applied:", SHEETS)
    sys.exit(0)
if text.count(CALL) != 2:
    sys.exit("expected the extra sheet to be read twice in %s, found %d" % (SHEETS, text.count(CALL)))
anchor = "CSSDefaultStyleSheets::CSSDefaultStyleSheets()\n"
if text.count(anchor) != 1:
    sys.exit("anchor not found exactly once in %s: %r" % (SHEETS, anchor))
include = '#include "third_party/blink/renderer/core/css/css_default_style_sheets.h"\n'
if text.count(include) != 1:
    sys.exit("anchor not found exactly once in %s: %r" % (SHEETS, include))
text = text.replace(CALL, "ProteusExtraDefaultStyleSheet()")
text = text.replace(anchor, HELPER + anchor)
text = text.replace(include, include + "\n"
                    '#include "base/proteus/proteus_config.h"\n'
                    '#include "third_party/blink/renderer/platform/runtime_enabled_features.h"\n')
path.write_text(text, encoding="utf-8", newline="\n")
print("edited:", SHEETS)
