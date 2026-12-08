# A Windows profile on Linux has Windows' system font.
# Sourced by server-test.sh, which provides run/field/check/differ/show and $WORK.
#
# Patch 0061. Windows has fonts of its own for menus, small captions and the status
# bar (Segoe UI at 12px) and draws `system-ui` with Segoe UI; on Linux the three are
# the default font and `system-ui` is the desktop's. Read from one Windows profile on
# Windows 11 and on a Linux server. The profile claims Segoe UI and draws it with
# Gelasio, from the fonts the browser's own tests use, so `system-ui` drawn with the
# claimed font is told from the machine's by its width. Linux only.

decode() { python3 -c 'import sys, urllib.parse; print(urllib.parse.unquote(sys.argv[1]))' "$1"; }

mkdir -p "$WORK/sysfont"
cp third_party/test_fonts/test_fonts/Gelasio-*.ttf "$WORK/sysfont/"
echo "{\"seed\": \"1\", \"uaData\": {\"platform\": \"Windows\"}, \"fonts\": [\"Segoe UI\", \"Arial\"], \"fontDir\": \"$WORK/sysfont\", \"fontAliases\": {\"Segoe UI\": [\"Gelasio\"]}}" > "$WORK/sysfontwin.json"
echo "{\"seed\": \"1\", \"uaData\": {\"platform\": \"Linux\"}, \"fonts\": [\"Segoe UI\", \"Arial\"], \"fontDir\": \"$WORK/sysfont\", \"fontAliases\": {\"Segoe UI\": [\"Gelasio\"]}}" > "$WORK/sysfontlinux.json"

PLAIN=$(run sysfont.html)
WIN=$(run sysfont.html --proteus-config="$WORK/sysfontwin.json")
LINUX=$(run sysfont.html --proteus-config="$WORK/sysfontlinux.json")
show "no profile"      "$PLAIN"
show "Windows profile" "$WIN"

differ "control: on Linux the menu font is not Segoe UI"  "$(decode "$(field "$PLAIN" menu)")" "Segoe UI/12px"
check  "a Windows profile's menu font"                     "$(decode "$(field "$WIN" menu)")" "Segoe UI/12px"
check  "its small caption font"                            "$(decode "$(field "$WIN" smallCaption)")" "Segoe UI/12px"
check  "its status bar font"                               "$(decode "$(field "$WIN" statusBar)")" "Segoe UI/12px"
check  "caption stays the default font, as on Windows"     "$(field "$WIN" caption)" "$(field "$PLAIN" caption)"
check  "and message-box"                                   "$(field "$WIN" messageBox)" "$(field "$PLAIN" messageBox)"
check  "system-ui is drawn as Segoe UI is"                 "$(field "$WIN" systemUi)" "$(field "$WIN" segoe)"
differ "control: which is not how Arial is drawn"          "$(field "$WIN" segoe)" "$(field "$WIN" arial)"
check  "a Linux profile keeps the machine's menu font"     "$(field "$LINUX" menu)" "$(field "$PLAIN" menu)"

# Patch 0063: an Android profile's system-ui is Roboto, drawn here with Gelasio.
echo "{\"seed\": \"1\", \"mobile\": {\"viewWidth\": 412, \"viewHeight\": 915, \"deviceScaleFactor\": 2.625, \"maxTouchPoints\": 5}, \"uaData\": {\"platform\": \"Android\"}, \"fonts\": [\"Roboto\", \"Arial\"], \"fontDir\": \"$WORK/sysfont\", \"fontAliases\": {\"Roboto\": [\"Gelasio\"]}}" > "$WORK/sysfontphone.json"
PHONE=$(run sysfont.html --proteus-config="$WORK/sysfontphone.json")
show "Android profile" "$PHONE"
check  "an Android profile's system-ui is drawn as Roboto is" "$(field "$PHONE" systemUi)" "$(field "$PHONE" roboto)"
differ "control: which is not how Arial is drawn"              "$(field "$PHONE" roboto)" "$(field "$PHONE" arial)"
