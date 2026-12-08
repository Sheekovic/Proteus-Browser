# A Windows profile's text fields are as wide as they are on Windows.
# Sourced by server-test.sh, which provides run/field/check/differ/show and $WORK.
#
# Patch 0060. A text field without a width of its own is sized from two numbers of its
# font, which Chrome on Windows reads from the font file: the advance of the letter x
# and the width of the glyph box. A stand-in font has other numbers, so the same
# profile's <input> was 177 wide on Windows and 205 on a Linux server. The widths
# expected here are what the formula gives from Windows' own files
# (kernel/scripts/read-field-widths.py), which 36 fields measured on Windows 11 agreed
# with: an input is 19 times the x advance plus the box, a textarea its 20 columns
# times the x advance. Linux only: on Windows the numbers are the machine's.

echo '{"seed": "1", "uaData": {"platform": "Windows"}}' > "$WORK/fieldwin.json"
echo '{"seed": "1", "uaData": {"platform": "Linux"}}' > "$WORK/fieldlinux.json"

PLAIN=$(run fieldwidth.html)
WIN=$(run fieldwidth.html --proteus-config="$WORK/fieldwin.json")
LINUX=$(run fieldwidth.html --proteus-config="$WORK/fieldlinux.json")
show "no profile"      "$PLAIN"
show "Windows profile" "$WIN"

differ "control: on this machine an Arial field is not Windows' width" "$(field "$PLAIN" arial)" "195"
check  "Arial, 16px: 19 x 8 + 43"                       "$(field "$WIN" arial)" "195"
check  "Arial bold: 19 x 9 + 42"                        "$(field "$WIN" arialBold)" "213"
check  "Arial, 13px: 19 x 7 + 35"                       "$(field "$WIN" arialSmall)" "168"
check  "Segoe UI: 19 x 7.34 + 41, rounded up"           "$(field "$WIN" segoe)" "181"
check  "Consolas: 19 x 9 + 18"                          "$(field "$WIN" consolas)" "189"
check  "monospace is Consolas on Windows"               "$(field "$WIN" mono)" "189"
check  "serif is Times New Roman: 19 x 8 + 42"          "$(field "$WIN" serif)" "194"
check  "sans-serif is Arial"                            "$(field "$WIN" sans)" "195"
check  "a textarea in monospace: 20 x 9"                "$(field "$WIN" area)" "180"
check  "a textarea in Arial: 20 x 8"                    "$(field "$WIN" areaArial)" "160"
check  "a Linux profile keeps the machine's widths"     "$LINUX" "$PLAIN"
