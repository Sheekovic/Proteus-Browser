# The fonts that come with Proteus as an Android profile draws them on Windows, beside
# what a Galaxy Z Fold7's Chrome measured (scale 2.625, 16px): each weight its own
# (release/static-fonts.py), Android's own Roboto and Noto Serif (release/fonts.txt),
# a text field sized from the font file as on the phone (patch 0088), and text as
# tall as there (patch 0089).
# Sourced by win-test.sh, which provides run/field/check/differ/show and $WORK.
#
# Needs a fonts folder made by release/fetch-fonts.sh: PROTEUS_FONTS, else the one
# beside the kernel's folder, as a release has it.

PHONE_FONTS=${PROTEUS_FONTS:-$(dirname "$(dirname "$KERNEL")")/fonts}
if [ ! -f "$PHONE_FONTS/DroidSansMono.ttf" ]; then
  echo "SKIP a phone's fonts: no fonts folder at $PHONE_FONTS"
  return 0 2>/dev/null || true
fi
PHONE_FONTS=$(cygpath -am "$PHONE_FONTS")   # The kernel reads a full path only.

cat > "$WORK/phone-fonts.json" <<EOF2
{"seed": "1", "fontDir": "$PHONE_FONTS",
 "fonts": ["Roboto", "Noto Serif", "Droid Sans Mono", "Arial", "Times New Roman", "Courier New"],
 "fontAnswers": {"Arial": "Roboto", "Times New Roman": "Noto Serif", "Courier New": "Cutive Mono"},
 "userAgent": "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Mobile Safari/537.36",
 "platform": "Linux armv81",
 "uaData": {"brand": "Google Chrome", "fullVersion": "158.0.8127.37", "platform": "Android",
            "platformVersion": "16.0.0", "architecture": "", "bitness": "", "model": "SM-F966B",
            "mobile": true, "wow64": false},
 "screen": {"width": 412, "height": 915, "availWidth": 412, "availHeight": 862, "colorDepth": 24},
 "mobile": {"viewWidth": 412, "viewHeight": 804, "deviceScaleFactor": 2.625, "maxTouchPoints": 5}}
EOF2

FONTS_READ=$(run fontgeneric.html --proteus-config="$WORK/phone-fonts.json" --touch-events=enabled)
show "a phone's fonts" "$FONTS_READ"
glyphs() { field "$FONTS_READ" "$1" | cut -d/ -f1,2; }
fieldwidth() { field "$FONTS_READ" "$1" | cut -d/ -f3; }
ascent() { field "$FONTS_READ" "$1" | cut -d/ -f4; }

check "Roboto: x and 0 as on the phone"                  "$(glyphs roboto400)" "7.938/8.992"
check "bold Roboto is a face of its own, as on the phone" "$(glyphs roboto700)" "8.141/9.18"
check "Noto Serif, Android's own"                        "$(glyphs notoSerif400)" "9.25/8.945"
check "bold Noto Serif"                                  "$(glyphs notoSerif700)" "10.336/8.945"
check "Arial answered as Roboto, in bold too"            "$(glyphs arial700)" "$(glyphs roboto700)"
# The phone lays out in device pixels: 579 of them, 220.5714 at 2.625 (220.57). A profile
# here lays out in CSS pixels, in 64ths: the nearest it holds is 14117/64, 220.578 (220.58).
check "a text field in Roboto as wide as on the phone (patch 0088)"      "$(fieldwidth roboto400)" "220.58"
check "and in bold, as wide again: one file serves every weight there"  "$(fieldwidth roboto700)" "220.58"
check "Roboto as tall as on the phone: hhea, not Windows' ascent (patch 0089)" "$(ascent roboto400)" "15"
check "Noto Serif as tall"                                "$(ascent notoSerif400)" "15"
check "a pixel moves to the descent, as on the phone (13.333px)" "$(field "$FONTS_READ" small)" "11"
# Android draws Courier New with its own Cutive Mono, whose glyph box is 2552 units wide
# (Google Fonts' build: 1573): 204.19 on the Fold7, 195.81 with Google Fonts' file.
check "Courier New, in Android's Cutive Mono, as wide as on the phone"  "$(fieldwidth courierNew400)" "204.19"

# Patch 0095: the same on a screen at 150%, where a page is laid out at 1.5 layout pixels
# a CSS pixel (before, the font was taken half again too large: 219.97 for the S26 Ultra).
FONTS_ZOOMED=$(run fontgeneric.html --proteus-config="$WORK/phone-fonts.json" --touch-events=enabled --force-device-scale-factor=1.5)
check "and on a screen at 150%, as wide as on the phone (patch 0095)"   "$(field "$FONTS_ZOOMED" roboto400 | cut -d/ -f3)" "220.57"

# A Galaxy S26 Ultra (scale 2.8125) sizes an <input> of 13.333px, 37.5 device pixels, by
# Roboto's glyph box at 37.5, not at 38 (patch 0097): 514 device pixels, 182.76 there,
# 182.75 here in 64ths; 516 and 183.47 before. On the Fold7 the size is 35, whole.
sed 's/"deviceScaleFactor": 2.625/"deviceScaleFactor": 2.8125/' "$WORK/phone-fonts.json" > "$WORK/phone-s26.json"
FONTS_S26=$(run fontgeneric.html --proteus-config="$WORK/phone-s26.json" --touch-events=enabled)
check "a 13.333px field on a phone of scale 2.8125 as wide as there (patch 0097)" "$(field "$FONTS_S26" plain)" "182.75"
check "and on the Fold7, 35 device pixels"                                     "$(field "$FONTS_READ" plain)" "184"

# The Windows metrics of Android's Roboto are the Google Fonts build's (static-fonts.py):
# a Mac profile drawing Helvetica Neue and Avenir with Roboto reads the Mac's ascent of
# 15 at 16 pixels, not 17, and its fields as before.
cat > "$WORK/mac-standin.json" <<EOF2
{"seed": "1", "uaData": {"platform": "macOS"}, "fontDir": "$PHONE_FONTS",
 "fonts": ["Avenir", "Helvetica Neue", "Arial", "Times New Roman"],
 "fontAliases": {"Avenir": ["Roboto"], "Helvetica Neue": ["Roboto"]}}
EOF2
STANDIN=$(run standin.html --proteus-config="$WORK/mac-standin.json")
show "a Mac's fonts, drawn with Roboto" "$STANDIN"
check "a Mac profile's Helvetica Neue in Roboto has the Mac's ascent"  "$(field "$STANDIN" HelveticaNeue)" "173/166/15"
check "and its Avenir"                                                 "$(field "$STANDIN" Avenir)" "168/160/15"

# Patch 0100: an Android profile answers to the font names a phone does. A phone's
# Chrome finds no Android font by name, Noto Color Emoji among them, and no "Arial
# Black" where Windows' Arial is claimed.
WAYS_PAGE="fontways.html?candidates=$(python3 -c 'import sys, urllib.parse; print(urllib.parse.quote(sys.argv[1]))' 'Arial|Arial Black|Noto Color Emoji|Proteus Missing Font')"
cat > "$WORK/phone-names.json" <<EOF2
{"seed": "1", "fontDir": "$PHONE_FONTS", "fonts": ["Arial", "Noto Color Emoji"],
 "uaData": {"platform": "Android", "mobile": true},
 "mobile": {"viewWidth": 412, "viewHeight": 804, "deviceScaleFactor": 2.625, "maxTouchPoints": 5}}
EOF2
cat > "$WORK/desk-names.json" <<EOF2
{"seed": "1", "fonts": ["Arial"], "uaData": {"platform": "Windows"}}
EOF2
NAMES=$(run "$WAYS_PAGE" --proteus-config="$WORK/phone-names.json")
DESKNAMES=$(run "$WAYS_PAGE" --proteus-config="$WORK/desk-names.json")
show "a phone's font names" "$NAMES"
check  "a phone finds no Arial Black and no Noto Color Emoji by name" "$(python3 -c 'import sys, urllib.parse; print(urllib.parse.unquote(sys.argv[1]))' "$(field "$NAMES" noWay)")" "Arial Black|Noto Color Emoji|Proteus Missing Font"
differ "control: a computer's Arial brings Arial Black"               "$(field "$DESKNAMES" noWay)" "$(field "$NAMES" noWay)"
