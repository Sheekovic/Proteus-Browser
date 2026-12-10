# Patch 0021: phone profiles.
# Sourced by server-test.sh / win-test.sh, which provide run/field/check/differ and $WORK.

cat > "$WORK/phone.json" <<'EOF'
{
  "seed": "1",
  "jsHeapSizeLimit": 2000945152,
  "userAgent": "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Mobile Safari/537.36",
  "platform": "Linux armv81",
  "uaData": {"brand": "Google Chrome", "fullVersion": "158.0.8127.37", "platform": "Android",
             "platformVersion": "15.0.0", "architecture": "", "bitness": "", "model": "Pixel 8",
             "mobile": true, "wow64": false},
  "screen": {"width": 412, "height": 915, "availWidth": 412, "availHeight": 915, "colorDepth": 24},
  "mobile": {"viewWidth": 412, "viewHeight": 785, "deviceScaleFactor": 2.625, "maxTouchPoints": 5}
}
EOF
echo '{"seed": "1"}' > "$WORK/bare.json"

VT_FLAGS=""
PLAIN=$(run mobile.html)
BARE=$(run mobile.html --proteus-config="$WORK/bare.json")
# The manager starts a phone profile with touch events switched on.
PHONE=$(run mobile.html --proteus-config="$WORK/phone.json" --touch-events=enabled)
show "plain" "$PLAIN"
show "phone" "$PHONE"

# (The outer window size is left out: a headless browser reports it unevenly.)
check  "a profile without phone settings changes nothing"        "$(echo "$BARE" | sed 's/ outer=[^ ]*//')" "$(echo "$PLAIN" | sed 's/ outer=[^ ]*//')"
check  "control: the plain browser has no touch"    "$(field "$PLAIN" touchPoints)" "0"
check  "control: the plain browser has plugins"     "$(field "$PLAIN" plugins)" "5"

check  "screen is the phone's"                      "$(field "$PHONE" screen)" "412x915"
check  "the page is laid out at the phone's width"  "$(field "$PHONE" inner)" "412x785"
# Patch 0083: Chrome's window on an Android phone is the screen, as wide as the page.
check  "the window is the phone's screen"           "$(field "$PHONE" outer)" "412x915"
check  "device pixel ratio"                         "$(field "$PHONE" dpr)" "2.625"
check  "five touch points"                          "$(field "$PHONE" touchPoints)" "5"
check  "touch events exist"                         "$(field "$PHONE" touchEvents)" "true"
check  "the pointer is coarse"                      "$(field "$PHONE" coarse)" "true"
check  "no fine pointer at all"                     "$(field "$PHONE" anyFine)" "false"
check  "nothing can hover"                          "$(field "$PHONE" hover)" "false"
check  "portrait orientation"                       "$(field "$PHONE" orientation)" "portrait-primary"
check  "portrait media query"                       "$(field "$PHONE" portraitQuery)" "true"
check  "no plugins"                                 "$(field "$PHONE" plugins)" "0"
check  "no MIME types"                              "$(field "$PHONE" mimeTypes)" "0"
check  "no PDF viewer"                              "$(field "$PHONE" pdf)" "false"
check  "scrollbars take no width"                   "$(field "$PHONE" scrollbarWidth)" "0"
check  "client hints say mobile"                    "$(field "$PHONE" mobileHint)" "true"
check  "navigator.platform"                         "$(field "$PHONE" platform)" "Linux%20armv81"

# Patch 0085 and the features the manager switches off for an Android profile
# (surface.ts, NOT_ON_ANDROID, given as --disable-blink-features): what Chrome on a
# phone lacks of a computer's. Started as the manager starts a profile: without
# Google's model service (QUIET_DISABLED_FEATURES), where a Chromium build has no
# language detector to offer.
VT_FLAGS="--virtual-time-budget=6000"
QUIET="--disable-features=OptimizationHints,Translate"
NOCHROME=$(run phonechrome.html $QUIET)
DESKCHROME=$(run phonechrome.html $QUIET --proteus-config="$WORK/bare.json")
PHONECHROME=$(run phonechrome.html $QUIET --proteus-config="$WORK/phone.json" --touch-events=enabled \
  --disable-blink-features=FontAccess,CapturedSurfaceControl,ComputePressure,WebAppInstallation,AIPromptAPI,AISummarizationAPI,TranslationAPI)
echo "no profile:          $NOCHROME"
echo "a computer's Chrome: $DESKCHROME"
echo "a phone's Chrome:    $PHONECHROME"
check  "control: without a profile no language detector"    "$(field "$NOCHROME" detector)" "unavailable"
check  "control: a computer's Chrome has chrome.app"      "$(field "$DESKCHROME" chromeApp)" "object"
check  "control: a computer's Chrome has keyboard lock"     "$(field "$DESKCHROME" keyboardLock)" "granted"
check  "the phone has window.chrome"                         "$(field "$PHONECHROME" chrome)" "object"
check  "but no chrome.app"                                   "$(field "$PHONECHROME" chromeApp)" "undefined"
check  "no keyboard-lock permission"                         "$(field "$PHONECHROME" keyboardLock)" "TypeError"
check  "no pointer-lock permission"                          "$(field "$PHONECHROME" pointerLock)" "TypeError"
check  "no local-fonts permission"                           "$(field "$PHONECHROME" localFonts)" "TypeError"
check  "no web-app-installation permission"                  "$(field "$PHONECHROME" webAppInstallation)" "TypeError"
check  "local-fonts not in the permissions policy"           "$(field "$PHONECHROME" policyLocalFonts)" "false"
check  "compute-pressure not in the permissions policy"      "$(field "$PHONECHROME" policyComputePressure)" "false"
check  "language-model not in the permissions policy"        "$(field "$PHONECHROME" policyLanguageModel)" "false"
# Patch 0099: there, as on every phone read.
check  "the language detector answers as Google Chrome's"    "$(field "$PHONECHROME" detector)" "available"
# Patch 0086: an 8 GB phone's heap limit (androidHeapLimit(8) in the manager), on the
# step Chrome rounds it to, and every size rounded as on a phone.
check  "control: a computer's sizes are exact"                "$(field "$DESKCHROME" heapRounded)" "false"
check  "the heap limit is an 8 GB phone's, rounded"          "$(field "$PHONECHROME" heapLimit)" "2060000000"
check  "the heap sizes are rounded, as on a phone"            "$(field "$PHONECHROME" heapRounded)" "true"
# Patch 0087: the phone's keyboard is on its screen, and Chrome gives it no layout map.
check  "control: a computer's keyboard has its keys"         "$(field "$DESKCHROME" keys)" "48"
check  "the phone's keyboard has no layout map"              "$(field "$PHONECHROME" keys)" "0"
# Patch 0092: NFC is asked for on a phone; a computer's Chrome blocks it.
NFC_DESK=$(run phonechrome.html $QUIET --proteus-config="$WORK/bare.json" --enable-blink-features=WebNFC)
NFC_PHONE=$(run phonechrome.html $QUIET --proteus-config="$WORK/phone.json" --touch-events=enabled --enable-blink-features=WebNFC)
check  "control: a computer's Chrome blocks NFC"             "$(field "$NFC_DESK" nfc)" "denied"
check  "the phone's NFC is asked for"                        "$(field "$NFC_PHONE" nfc)" "prompt"
# Patch 0093: a phone with a pen (a Galaxy S Ultra's) has a fine pointer besides its screen.
python3 -c 'import json, sys; c = json.load(open(sys.argv[1])); c["mobile"]["pen"] = True; json.dump(c, open(sys.argv[2], "w"))'   "$WORK/phone.json" "$WORK/pen.json"
PEN_PHONE=$(run phonechrome.html $QUIET --proteus-config="$WORK/pen.json" --touch-events=enabled)
check  "control: a phone without a pen has no fine pointer" "$(field "$NFC_PHONE" anyFine)/$(field "$NFC_PHONE" fine)" "false/false"
check  "a phone with a pen has one, its screen the primary"  "$(field "$PEN_PHONE" anyFine)/$(field "$PEN_PHONE" fine)" "true/false"
VT_FLAGS=""
# Patch 0096: a page narrower than the screen (a Galaxy Z Fold7: 749 on 750) sits in a
# window as wide as the screen.
python3 -c 'import json, sys; c = json.load(open(sys.argv[1])); c["screen"].update(width=750, height=832, availWidth=750, availHeight=785); c["mobile"].update(viewWidth=749, viewHeight=687); json.dump(c, open(sys.argv[2], "w"))' \
  "$WORK/phone.json" "$WORK/fold.json"
FOLD=$(run mobile.html --proteus-config="$WORK/fold.json" --touch-events=enabled)
check  "a page narrower than the screen is in a window as wide as the screen" "$(field "$FOLD" outer)/$(field "$FOLD" inner | cut -dx -f1)" "750x832/749"

# Patch 0108: an iPhone profile refuses the permission names Safari on an iPhone
# refuses, with the same kind of error, and still answers for the ones it knows.
echo '{"seed": "1", "mobile": {"viewWidth": 440, "viewHeight": 956, "deviceScaleFactor": 3, "maxTouchPoints": 5},
       "userAgent": "Mozilla/5.0 (iPhone; CPU iPhone OS 26_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.2 Mobile/15E148 Safari/604.1"}' > "$WORK/iphoneperm.json"
IPHONEPERM=$(run phonechrome.html $QUIET --proteus-config="$WORK/iphoneperm.json" --touch-events=enabled)
echo "an iPhone's Safari:  $IPHONEPERM"
check  "control: a computer's Chrome answers for the sensors" "$(field "$DESKCHROME" accelerometer)" "granted"
check  "an iPhone refuses the sensors as unsupported"          "$(field "$IPHONEPERM" accelerometer)" "NotSupportedError"
check  "and MIDI"                                               "$(field "$IPHONEPERM" midi)" "NotSupportedError"
check  "it knows no clipboard-write permission"                 "$(field "$IPHONEPERM" clipboardWrite)" "TypeError"
check  "nor persistent-storage"                                 "$(field "$IPHONEPERM" persistentStorage)" "TypeError"
check  "nor keyboard-lock"                                      "$(field "$IPHONEPERM" keyboardLock)" "TypeError"
check  "and answers for the camera as Safari does"              "$(field "$IPHONEPERM" camera)" "prompt"
check  "its notifications are denied, as Safari's outside a home-screen app" "$(field "$IPHONEPERM" notifications)" "denied"
check  "and the screen wake lock is asked for"                  "$(field "$IPHONEPERM" wakeLock)" "prompt"
differ "control: a computer's Chrome grants the wake lock"      "$(field "$DESKCHROME" wakeLock)" "prompt"

# Patch 0113: an iPhone profile's gamepad list, clocks and recordable types are Safari's.
IPHONEMISC=$(run safarimisc.html $QUIET --proteus-config="$WORK/iphoneperm.json" --touch-events=enabled)
DESKMISC=$(run safarimisc.html $QUIET)
echo "an iPhone's Safari:  $IPHONEMISC"
echo "a computer's Chrome: $DESKMISC"
check  "control: a computer's Chrome has eight gamepad places"  "$(field "$DESKMISC" gamepads)" "8"
check  "an iPhone's list is empty with no gamepad"              "$(field "$IPHONEMISC" gamepads)" "0"
check  "control: a computer's Chrome steps a tenth of a millisecond" "$(field "$DESKMISC" step)" "0.1"
check  "an iPhone's clock steps a millisecond"                  "$(field "$IPHONEMISC" step)" "1"
check  "and its timeOrigin is whole milliseconds"               "$(field "$IPHONEMISC" originfraction)" "false"
check  "an iPhone records what Safari records"                  "$(field "$IPHONEMISC" recorded)" "video/webm;codecs=vp8|video/webm;codecs=vp9|video/mp4|audio/webm;codecs=opus"
differ "control: a computer's Chrome records more"              "$(field "$DESKMISC" recorded)" "$(field "$IPHONEMISC" recorded)"
