# A Linux profile on Windows has Linux's CSS system colours and system fonts.
# Sourced by win-test.sh, which provides run/field/check/differ/show and $WORK.
#
# Patch 0062, the other way round from 0059 and 0061 (syscolors, sysfont). Read on
# Windows 11 and on a Linux server, one Linux profile differed in nine colour names of
# the light scheme and one of the dark, and in the fonts of menus, small captions and
# the status bar. Windows only: on Linux these are the machine's.

decode() { python3 -c 'import sys, urllib.parse; print(urllib.parse.unquote(sys.argv[1]))' "$1"; }

echo '{"seed": "1", "uaData": {"platform": "Linux"}}' > "$WORK/wcollinux.json"
echo '{"seed": "1", "uaData": {"platform": "Windows"}}' > "$WORK/wcolwin.json"

PLAIN=$(run syscolors.html)
LINUX=$(run syscolors.html --proteus-config="$WORK/wcollinux.json")
WIN=$(run syscolors.html --proteus-config="$WORK/wcolwin.json")
show "no profile"    "$PLAIN"
show "Linux profile" "$LINUX"

# ActiveText LinkText VisitedText ButtonFace ButtonHighlight ButtonShadow ThreeDFace GrayText Highlight Canvas CanvasText
LINUX_LIGHT='255,0,0|0,0,238|85,26,139|239,239,239|239,239,239|239,239,239|239,239,239|128,128,128|0,65,198,0.8|255,255,255|0,0,0'
differ "control: this machine's colours are not Linux's" "$(decode "$(field "$PLAIN" light)")" "$LINUX_LIGHT"
check  "a Linux profile has Linux's colours"              "$(decode "$(field "$LINUX" light)")" "$LINUX_LIGHT"
check  "a Windows profile keeps the machine's"            "$(field "$WIN" light)" "$(field "$PLAIN" light)"
case "$(decode "$(field "$LINUX" dark)")" in
  *'|0,65,198,0.8|18,18,18|255,255,255') echo "ok   in the dark scheme the highlight is Linux's too" ;;
  *) echo "FAIL the dark scheme ($(decode "$(field "$LINUX" dark)"))"; FAIL=1 ;;
esac
check  "and a Windows profile's dark scheme is the machine's" "$(field "$WIN" dark)" "$(field "$PLAIN" dark)"

FPLAIN=$(run sysfont.html)
FLINUX=$(run sysfont.html --proteus-config="$WORK/wcollinux.json")
FWIN=$(run sysfont.html --proteus-config="$WORK/wcolwin.json")
show "Linux profile's fonts" "$FLINUX"
check  "control: on Windows the menu font is Segoe UI at 12px" "$(decode "$(field "$FPLAIN" menu)")" "Segoe UI/12px"
check  "a Linux profile's menu font is the default one"        "$(decode "$(field "$FLINUX" menu)")" "Arial/16px"
check  "its small caption font"                                "$(decode "$(field "$FLINUX" smallCaption)")" "Arial/16px"
check  "its status bar font"                                   "$(decode "$(field "$FLINUX" statusBar)")" "Arial/16px"
check  "caption stays as it was"                               "$(field "$FLINUX" caption)" "$(field "$FPLAIN" caption)"
check  "a Windows profile keeps Windows' menu font"            "$(field "$FWIN" menu)" "$(field "$FPLAIN" menu)"

# An Android phone: Chrome there has the colours and fonts Linux has, but a highlight
# of its own.
echo '{"seed": "1", "mobile": {"viewWidth": 412, "viewHeight": 915, "deviceScaleFactor": 2.625, "maxTouchPoints": 5}, "uaData": {"platform": "Android"}}' > "$WORK/wcolphone.json"
PHONE=$(run syscolors.html --proteus-config="$WORK/wcolphone.json")
FPHONE=$(run sysfont.html --proteus-config="$WORK/wcolphone.json")
show "Android profile" "$PHONE"
check  "an Android profile's first eight colours are Linux's" "$(decode "$(field "$PHONE" light)" | cut -d'|' -f1-8)" "$(echo "$LINUX_LIGHT" | cut -d'|' -f1-8)"
differ "its highlight is not Linux's"                          "$(decode "$(field "$PHONE" light)" | cut -d'|' -f9)" "0,65,198,0.8"
# Patch 0077: the colours two phones were read to have where a computer's Chrome differs.
check  "an Android profile's highlight is a phone's"          "$(decode "$(field "$PHONE" light)" | cut -d'|' -f9)" "51,181,229,0.4"
check  "and its highlighted and selected text"               "$(decode "$(field "$PHONE" more)")" '0,0,0|51,181,229,0.4|0,0,0'
check  "its accent and borders are a phone's"                "$(decode "$(field "$PHONE" phone)")" '238,238,238|238,238,238|118,118,118|118,118,118|118,118,118|118,118,118'
check  "an Android profile's menu font is the default one"    "$(decode "$(field "$FPHONE" menu)")" "Arial/16px"

# Patch 0063: an Android profile's system-ui is Roboto, drawn here with Courier New,
# which every Windows has and which is not Segoe UI.
echo '{"seed": "1", "mobile": {"viewWidth": 412, "viewHeight": 915, "deviceScaleFactor": 2.625, "maxTouchPoints": 5}, "uaData": {"platform": "Android"}, "fonts": ["Roboto", "Arial"], "fontAliases": {"Roboto": ["Courier New"]}}' > "$WORK/wuiphone.json"
UPHONE=$(run sysfont.html --proteus-config="$WORK/wuiphone.json")
check  "an Android profile's system-ui is drawn as Roboto is" "$(field "$UPHONE" systemUi)" "$(field "$UPHONE" roboto)"
differ "control: on Windows system-ui is Segoe UI"            "$(field "$FPLAIN" systemUi)" "$(field "$UPHONE" roboto)"

# Patch 0065: an Android profile has Chrome on Android's sheets (linux.css among them).
check  "an Android profile's select has a button's face, as on a phone" "$(field "$PHONE" select)" "239,239,239"
check  "and its slider the phone's colour"                               "$(field "$PHONE" slider)" "157,150,142"

# Patch 0067: a Mac profile has the colours Chrome on a Mac was read to give (light scheme).
echo '{"seed": "1", "uaData": {"platform": "macOS"}}' > "$WORK/wcolmac.json"
MAC=$(run syscolors.html --proteus-config="$WORK/wcolmac.json")
show "Mac profile" "$MAC"
check  "a Mac profile has a Mac's colours"            "$(decode "$(field "$MAC" light)")" '255,0,0|0,0,238|85,26,139|239,239,239|239,239,239|239,239,239|239,239,239|128,128,128|128,188,254,0.6|255,255,255|0,0,0'
check  "and a Mac's highlighted and selected text"    "$(decode "$(field "$MAC" more)")" '0,0,0|179,215,255|0,0,0'
check  "in the dark scheme it keeps the machine's"    "$(field "$MAC" dark)" "$(field "$PLAIN" dark)"

# Patch 0084: a Mac profile has a Mac's system fonts: the default ones for menus, small
# captions and the status bar, and BlinkMacSystemFont is its system-ui.
FMAC=$(run sysfont.html --proteus-config="$WORK/wcolmac.json")
show "Mac profile's fonts" "$FMAC"
check  "a Mac profile's menu font is the default one"  "$(decode "$(field "$FMAC" menu)")" "Arial/16px"
check  "its small caption font"                        "$(decode "$(field "$FMAC" smallCaption)")" "Arial/16px"
check  "its status bar font"                           "$(decode "$(field "$FMAC" statusBar)")" "Arial/16px"
check  "BlinkMacSystemFont is its system-ui"           "$(field "$FMAC" blinkMac)" "$(field "$FMAC" systemUi)"
differ "control: not so without a Mac profile"         "$(field "$FPLAIN" blinkMac)" "$(field "$FPLAIN" systemUi)"
