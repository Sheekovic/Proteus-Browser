# On Windows, a profile whose emoji are Noto Color Emoji draws them with it.
# Sourced by win-test.sh, which provides run/field/check/differ/show and $WORK.
#
# Patch 0064. An emoji in ordinary text is drawn with the font the system falls back
# to: Segoe UI Emoji on Windows, Noto Color Emoji on Android and Linux. An Android
# profile that claims Noto Color Emoji, which comes with Proteus, still had Windows'.
# Needs the fonts folder of a release ($FONTS, else dist/fonts); skipped without it.

FONTS=${FONTS:-$REPO/dist/fonts}
if ! ls "$FONTS"/NotoColorEmoji*.ttf > /dev/null 2>&1; then
  echo "skip: no fonts folder with Noto Color Emoji (set FONTS)"
else
  FONTSW=$(cygpath -m "$FONTS" 2>/dev/null || echo "$FONTS")
  echo "{\"seed\": \"1\", \"mobile\": {\"viewWidth\": 412, \"viewHeight\": 915, \"deviceScaleFactor\": 2.625, \"maxTouchPoints\": 5}, \"uaData\": {\"platform\": \"Android\"}, \"fonts\": [\"Roboto\", \"Noto Color Emoji\"], \"fontDir\": \"$FONTSW\"}" > "$WORK/emphone.json"
  echo "{\"seed\": \"1\", \"uaData\": {\"platform\": \"Windows\"}, \"fonts\": [\"Arial\", \"Segoe UI Emoji\"]}" > "$WORK/emwin.json"
  PHONE=$(run emoji.html --proteus-config="$WORK/emphone.json")
  WIN=$(run emoji.html --proteus-config="$WORK/emwin.json")
  show "Android profile" "$PHONE"
  show "Windows profile" "$WIN"
  check  "an Android profile's emoji in sans-serif are Noto Color Emoji's" "$(field "$PHONE" sans)" "$(field "$PHONE" noto)"
  check  "and in an unknown family"                                       "$(field "$PHONE" unknown)" "$(field "$PHONE" noto)"
  differ "control: a Windows profile's are not"                           "$(field "$WIN" sans)" "$(field "$PHONE" noto)"
fi
