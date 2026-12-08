# A Linux profile's text fields are as wide on Windows as they are on Linux.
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

PLAIN=$(run fieldwidth.html)
LINUX=$(run fieldwidth.html --proteus-config="$WORK/fwlinux.json")
WIN=$(run fieldwidth.html --proteus-config="$WORK/fwwin.json")
show "no profile"    "$PLAIN"
show "Linux profile" "$LINUX"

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
