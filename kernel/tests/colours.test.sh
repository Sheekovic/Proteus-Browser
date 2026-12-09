# Patch 0042: the screen's colours follow the system a profile claims, and a profile
# without a window has a window's bars.
# Sourced by server-test.sh, which provides run/field/check/differ/show and $WORK.
#
# The tests run without a window, which is the case the bars are about.

SCREEN='"screen": {"width": 1536, "height": 864, "availWidth": 1536, "availHeight": 824}'
echo "{\"seed\": \"1\", \"platform\": \"Win32\", $SCREEN}" > "$WORK/col-win.json"
echo "{\"seed\": \"1\", \"platform\": \"Linux x86_64\", $SCREEN}" > "$WORK/col-linux.json"
echo "{\"seed\": \"1\", \"platform\": \"MacIntel\", $SCREEN}" > "$WORK/col-mac.json"
echo "{\"seed\": \"1\", \"platform\": \"iPhone\", $SCREEN}" > "$WORK/col-iphone.json"
echo "{\"seed\": \"1\", \"platform\": \"Win32\", \"screen\": {\"width\": 1536, \"height\": 864, \"availWidth\": 1536, \"availHeight\": 824, \"pixelRatio\": 1.25}}" > "$WORK/col-scaled.json"
echo "{\"seed\": \"1\", \"platform\": \"Win32\", \"screen\": {\"width\": 1280, \"height\": 720, \"availWidth\": 1280, \"availHeight\": 680, \"pixelRatio\": 2}}" > "$WORK/col-two.json"
echo '{"seed": "1"}' > "$WORK/bare.json"

BARE=$(run colours.html --proteus-config="$WORK/bare.json" --window-size=1000,700)
WIN=$(run colours.html --proteus-config="$WORK/col-win.json" --window-size=1000,700)
LINUX=$(run colours.html --proteus-config="$WORK/col-linux.json" --window-size=1000,700)
MAC=$(run colours.html --proteus-config="$WORK/col-mac.json" --window-size=1000,700)
IPHONE=$(run colours.html --proteus-config="$WORK/col-iphone.json" --window-size=1000,700)
SCALED=$(run colours.html --proteus-config="$WORK/col-scaled.json" --window-size=1000,700)
TWO=$(run colours.html --proteus-config="$WORK/col-two.json" --window-size=1280,680)
show "without a profile's screen" "$BARE"
show "a Windows profile" "$WIN"

check "a Windows computer's screen: the usual colours, the usual range" "$(field "$WIN" gamut)/$(field "$WIN" range)" "100/10"
check "a Linux computer's the same"                                     "$(field "$LINUX" gamut)/$(field "$LINUX" range)" "100/10"
check "a Mac's shows P3"                                                "$(field "$MAC" gamut)/$(field "$MAC" range)" "110/10"
check "an iPhone's shows P3 and a high range"                           "$(field "$IPHONE" gamut)/$(field "$IPHONE" range)" "110/11"
# Patch 0078: a read screen says what it shows, before the system's rule: two Galaxy
# phones read a high range on the sRGB gamut, and a Mac's may say it has no P3.
echo '{"seed": "1", "platform": "Linux armv81", "mobile": {"viewWidth": 384, "viewHeight": 832, "deviceScaleFactor": 2.8125, "maxTouchPoints": 5}, "uaData": {"platform": "Android"}, "screen": {"width": 384, "height": 832, "availWidth": 384, "availHeight": 832, "dynamicRange": "high", "colorGamut": "srgb"}}' > "$WORK/col-phone.json"
echo "{\"seed\": \"1\", \"platform\": \"MacIntel\", \"screen\": {\"width\": 1536, \"height\": 864, \"availWidth\": 1536, \"availHeight\": 824, \"dynamicRange\": \"standard\", \"colorGamut\": \"srgb\"}}" > "$WORK/col-mac-srgb.json"
PHONE=$(run colours.html --proteus-config="$WORK/col-phone.json")
MAC_SRGB=$(run colours.html --proteus-config="$WORK/col-mac-srgb.json" --window-size=1000,700)
# A phone without an HDR screen (a Galaxy A14's is an LCD), as the manager gives it.
sed 's/"dynamicRange": "high"/"dynamicRange": "standard"/' "$WORK/col-phone.json" > "$WORK/col-phone-sdr.json"
PHONE_SDR=$(run colours.html --proteus-config="$WORK/col-phone-sdr.json")
check "a read phone's screen: a high range on the sRGB gamut"          "$(field "$PHONE" gamut)/$(field "$PHONE" range)" "100/11"
check "a phone without an HDR screen: a standard range on the sRGB gamut" "$(field "$PHONE_SDR" gamut)/$(field "$PHONE_SDR" range)" "100/10"
check "a screen that says it has no P3 comes before a Mac's rule"      "$(field "$MAC_SRGB" gamut)/$(field "$MAC_SRGB" range)" "100/10"
differ "control: without a window the frame is not a window's"          "$(field "$BARE" bars)" "16x95"
check "a profile without a window has a window's bars"                  "$(field "$WIN" bars)" "16x95"
check "and those of its scale"                                          "$(field "$SCALED" bars)" "14x94"
# A window as large as the profile's work area, on a machine at half the profile's scale.
TWO_BARS=$(field "$TWO" bars)
check "at twice the machine's scale the bars are a window's too"        "$TWO_BARS" "13x93"
# Patch 0068: a Mac's window has no frame and 87 points of tabs and toolbar, as Google
# Chrome on a Mac was read to have, whatever the scale.
check "a Mac profile without a window has a Mac window's bars"          "$(field "$MAC" bars)" "0x87"
