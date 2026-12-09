# A Windows profile on a machine that is not Windows has Windows' CSS system colours.
# Sourced by server-test.sh, which provides run/field/check/differ/show and $WORK.
#
# Patch 0059. A page reads a system colour by giving it to an element and asking for
# the computed style. Read on Windows 11 and on a Linux server, the same Windows
# profile differed in nine names of the light scheme and one of the dark; a red
# ActiveText is one of creepjs.com's signs of a browser without a window. Linux only:
# on Windows the colours are the machine's.

decode() { python3 -c 'import sys, urllib.parse; print(urllib.parse.unquote(sys.argv[1]))' "$1"; }

echo '{"seed": "1", "uaData": {"platform": "Windows"}}' > "$WORK/colwin.json"
echo '{"seed": "1", "uaData": {"platform": "Linux"}}' > "$WORK/collinux.json"

PLAIN=$(run syscolors.html)
WIN=$(run syscolors.html --proteus-config="$WORK/colwin.json")
LINUX=$(run syscolors.html --proteus-config="$WORK/collinux.json")
show "no profile"      "$PLAIN"
show "Windows profile" "$WIN"

# ActiveText LinkText VisitedText ButtonFace ButtonHighlight ButtonShadow ThreeDFace GrayText Highlight Canvas CanvasText
WINDOWS_LIGHT='0,102,204|0,102,204|0,102,204|240,240,240|240,240,240|240,240,240|240,240,240|109,109,109|0,120,215|255,255,255|0,0,0'
differ "control: this machine's colours are not Windows'" "$(decode "$(field "$PLAIN" light)")" "$WINDOWS_LIGHT"
check  "a Windows profile has Windows' colours"            "$(decode "$(field "$WIN" light)")" "$WINDOWS_LIGHT"
check  "a Linux profile keeps the machine's"               "$(field "$LINUX" light)" "$(field "$PLAIN" light)"
case "$(decode "$(field "$WIN" dark)")" in
  *'|25,103,210|18,18,18|255,255,255') echo "ok   in the dark scheme the highlight is Windows' too" ;;
  *) echo "FAIL the dark scheme ($(decode "$(field "$WIN" dark)"))"; FAIL=1 ;;
esac
check  "and a Linux profile's dark scheme is the machine's" "$(field "$LINUX" dark)" "$(field "$PLAIN" dark)"

# The sheet only Chrome on Linux has (html/resources/linux.css).
check  "control: on Linux a select has a button's face"      "$(field "$PLAIN" select)" "239,239,239"
check  "control: and a slider Linux's colour"                "$(field "$PLAIN" slider)" "157,150,142"
check  "a Windows profile's select has a field's white"      "$(field "$WIN" select)" "255,255,255"
check  "and its slider the colour it has everywhere else"    "$(field "$WIN" slider)" "16,16,16"
check  "a Linux profile keeps the select"                    "$(field "$LINUX" select)" "239,239,239"
check  "and the slider"                                      "$(field "$LINUX" slider)" "157,150,142"

# Patch 0065: an Android profile has Chrome on Android's sheets, linux.css among them,
# though 0059 takes that sheet from other systems' profiles.
echo '{"seed": "1", "mobile": {"viewWidth": 412, "viewHeight": 915, "deviceScaleFactor": 2.625, "maxTouchPoints": 5}, "uaData": {"platform": "Android"}}' > "$WORK/colphone.json"
PHONE=$(run syscolors.html --proteus-config="$WORK/colphone.json")
check  "an Android profile's select has a button's face, as on a phone" "$(field "$PHONE" select)" "239,239,239"
check  "and its slider the phone's colour"                               "$(field "$PHONE" slider)" "157,150,142"
# Patch 0077: and the colours two phones were read to have where a computer's Chrome differs.
check  "an Android profile's highlight is a phone's"     "$(decode "$(field "$PHONE" light)" | cut -d'|' -f9)" "51,181,229,0.4"
check  "and its highlighted and selected text"          "$(decode "$(field "$PHONE" more)")" '0,0,0|51,181,229,0.4|0,0,0'
check  "its accent and borders are a phone's"           "$(decode "$(field "$PHONE" phone)")" '238,238,238|238,238,238|118,118,118|118,118,118|118,118,118|118,118,118'

# Patch 0067: a Mac profile has the colours Chrome on a Mac was read to give (light scheme).
echo '{"seed": "1", "uaData": {"platform": "macOS"}}' > "$WORK/colmac.json"
MAC=$(run syscolors.html --proteus-config="$WORK/colmac.json")
check  "a Mac profile has a Mac's colours"            "$(decode "$(field "$MAC" light)")" '255,0,0|0,0,238|85,26,139|239,239,239|239,239,239|239,239,239|239,239,239|128,128,128|128,188,254,0.6|255,255,255|0,0,0'
check  "and a Mac's highlighted and selected text"    "$(decode "$(field "$MAC" more)")" '0,0,0|179,215,255|0,0,0'
check  "in the dark scheme it keeps the machine's"    "$(field "$MAC" dark)" "$(field "$PLAIN" dark)"
