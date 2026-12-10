# A Linux or Mac profile's text fields are as wide on Windows as they are on its system.
# Sourced by win-test.sh, which provides run/field/check/differ/show and $WORK.
#
# Patch 0075, the other way round from 0060 (fieldwidth). Chrome on Linux sizes a field
# from the average width the font file states and its glyph box; Chrome on Windows from
# the letter x, and with Windows' fonts. The widths expected here were read with the
# Linux kernel and the fonts of Ubuntu 24.04, where Arial is Liberation Sans, serif is
# Liberation Serif and monospace is DejaVu Sans Mono: an input is 19 times the average
# (rounded when its fraction is a half or more) plus the box, a textarea its 20 columns
# times the average, and the width rounded up to a pixel.
# Windows only: on Linux these are the machine's.

echo '{"seed": "1", "uaData": {"platform": "Linux"}}' > "$WORK/fwlinux.json"
echo '{"seed": "1", "uaData": {"platform": "Windows"}}' > "$WORK/fwwin.json"
echo '{"seed": "1", "uaData": {"platform": "macOS"}}' > "$WORK/fwmac.json"
echo '{"seed": "1", "uaData": {"platform": "macOS"}, "fonts": ["Arial", "Georgia", "Times New Roman", "Courier New", "Verdana"]}' > "$WORK/fwmacfonts.json"
echo '{"seed": "1", "uaData": {"platform": "macOS"}, "fonts": ["Arial", "Times New Roman", "Geneva", "Lucida Grande", "American Typewriter", "Gill Sans"], "fontAliases": {"Geneva": ["Verdana"], "Lucida Grande": ["Tahoma"], "American Typewriter": ["Georgia"], "Gill Sans": ["Trebuchet MS"]}}' > "$WORK/fwmaczero.json"

PLAIN=$(run fieldwidth.html)
LINUX=$(run fieldwidth.html --proteus-config="$WORK/fwlinux.json")
WIN=$(run fieldwidth.html --proteus-config="$WORK/fwwin.json")
MAC=$(run fieldwidth.html --proteus-config="$WORK/fwmac.json")
show "no profile"    "$PLAIN"
show "Linux profile" "$LINUX"
show "Mac profile"   "$MAC"

differ "control: on this machine an Arial field is not Linux's width" "$(field "$PLAIN" arial)" "207"
check  "Arial is Liberation Sans: 19 x 9.27 + 30"           "$(field "$LINUX" arial)" "207"
check  "Arial bold: 19 x 10 + 29"                         "$(field "$LINUX" arialBold)" "219"
check  "Arial, 13px: 19 x 8 + 24"                           "$(field "$LINUX" arialSmall)" "176"
check  "sans-serif is Liberation Sans too"                  "$(field "$LINUX" sans)" "207"
check  "serif is Liberation Serif: 19 x 9 + 29"          "$(field "$LINUX" serif)" "200"
check  "monospace is DejaVu Sans Mono: 19 x 10 + 20"      "$(field "$LINUX" mono)" "210"
check  "Courier New is Liberation Mono"                     "$(field "$LINUX" courier)" "210"
check  "a textarea in monospace: 20 x 10"                   "$(field "$LINUX" area)" "200"
check  "a textarea in Arial: 20 x 9.27"                     "$(field "$LINUX" areaArial)" "186"
check  "a field without a font (Arial, 13.33px)"            "$(field "$LINUX" plain)" "177"
check  "a textarea without a font (monospace, 13.33px)"     "$(field "$LINUX" plainArea)" "161"
check  "DejaVu Sans: 19 x 8.11 + 45"                        "$(field "$LINUX" dejavu)" "200"
check  "DejaVu Sans bold"                                   "$(field "$LINUX" dejavuBold)" "224"
check  "Ubuntu: 19 x 10 + 24"                             "$(field "$LINUX" ubuntu)" "214"
check  "Nimbus Sans: 19 x 10.22 + 20"                       "$(field "$LINUX" nimbus)" "215"
check  "Noto Sans: 19 x 9.23 + 55"                          "$(field "$LINUX" notoSans)" "231"
check  "Ubuntu Sans, Ubuntu 24.04's own: 19 x 9.49 + 24"    "$(field "$LINUX" ubuntuSans)" "205"
check  "a Windows profile keeps the machine's widths"       "$WIN" "$PLAIN"

# Patch 0076: a Mac takes the letter x for the average, as Windows does, but its largest
# is the font's ascent, not the glyph box. Expected widths read from Chrome 158 on macOS
# (the reading page, donated 2026-12-09): input 19 x average + ascent, textarea 20 x average.
check  "Mac: Arial is 19 x 8 + 14"                          "$(field "$MAC" arial)" "166"
check  "Mac: Arial bold, 19 x 9 + 14"                       "$(field "$MAC" arialBold)" "185"
check  "Mac: Arial, 13px: 19 x 7 + 12"                      "$(field "$MAC" arialSmall)" "145"
check  "Mac: sans-serif is Helvetica's, by name valid"      "$(field "$MAC" sans)" "166"
check  "Mac: serif is Times'"                               "$(field "$MAC" serif)" "166"
check  "Mac: monospace is Menlo: 19 x 10 + 15"              "$(field "$MAC" mono)" "205"
check  "Mac: Courier New: 19 x 9.6 + 13"                    "$(field "$MAC" courier)" "203"
check  "Mac: a textarea in monospace: 20 x 10"              "$(field "$MAC" area)" "200"
check  "Mac: a textarea in Arial: 20 x 8"                   "$(field "$MAC" areaArial)" "160"
check  "Mac: a field without a font"                        "$(field "$MAC" plain)" "145"
check  "Mac: a textarea without a font"                     "$(field "$MAC" plainArea)" "161"
check  "Mac: Georgia: 19 x 8.08 + 15"                       "$(field "$MAC" georgia)" "169"
check  "Mac: Verdana bold: 19 x 11 + 16"                    "$(field "$MAC" verdanaBold)" "225"
check  "Mac: Helvetica Neue: 19 x 8.29 + 15"                "$(field "$MAC" helveticaNeue)" "173"
check  "Mac: Helvetica is measured by its zero: 20 x 8.9"   "$(field "$MAC" helvetica)" "178"
check  "Mac: system-ui: 19 x 8.38 + 15"                     "$(field "$MAC" systemUi)" "175"
# Patch 0098: a Mac profile's Geneva, Lucida Grande, American Typewriter and Gill Sans,
# drawn with stand-ins, are 20 of the Mac's own zeros, rounded up (Chrome 158 on macOS
# 26); with the stand-ins' zeros they were 180, 163, 193 and 163.
MACZERO=$(run fieldwidth.html --proteus-config="$WORK/fwmaczero.json")
show "Mac profile measured by the zero" "$MACZERO"
check  "Mac: Geneva is 20 of the Mac's zeros: 20 x 10.664"  "$(field "$MACZERO" geneva)" "214"
check  "Mac: a Lucida Grande bold textarea: 20 x 10.555"    "$(field "$MACZERO" lucidaBold)" "212"
check  "Mac: American Typewriter: 20 x 10.192"              "$(field "$MACZERO" typewriter)" "204"
check  "Mac: Gill Sans bold: 20 x 9.508"                    "$(field "$MACZERO" gillSansBold)" "191"

# Patch 0094: a family the Mac profile lacks is drawn, and sized, with the next one it
# has, and with none, the Mac's Times: -apple-system and "SF Pro" read 166 and 160 there.
MACFONTS=$(run fieldwidth.html --proteus-config="$WORK/fwmacfonts.json")
show "Mac profile with its fonts" "$MACFONTS"
check  "Mac: -apple-system, which Chrome lacks, is Times'"   "$(field "$MACFONTS" appleSystem)" "166"
check  "Mac: a textarea in \"SF Pro\" is Times': 20 x 8"     "$(field "$MACFONTS" sfPro)" "160"
check  "Mac: a missing font, then Georgia, is Georgia's"    "$(field "$MACFONTS" missingGeorgia)" "169"
check  "Mac: a missing font, then monospace, is Menlo's"    "$(field "$MACFONTS" missingMono)" "205"
