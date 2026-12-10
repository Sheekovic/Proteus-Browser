# Patch 0050: Chrome's built-in AI answered for as Google Chrome answers for it; patch
# 0099: its language detector there, with Chromium's model beside the kernel.
# Sourced by server-test.sh / win-test.sh, which provide run/field/check/differ and $WORK.

echo '{"seed": "1"}' > "$WORK/ai-desk.json"
echo '{"seed": "1", "deviceMemory": 16}' > "$WORK/ai-big.json"
echo '{"seed": "1", "deviceMemory": 4}' > "$WORK/ai-small.json"
echo '{"seed": "1", "mobile": {"viewWidth": 412, "viewHeight": 915, "deviceScaleFactor": 2.625, "maxTouchPoints": 5}}' > "$WORK/ai-phone.json"
echo '{"seed": "1", "chromeObject": false}' > "$WORK/ai-other.json"
echo '{"seed": "1", "uaData": {"platform": "Android", "mobile": true}, "mobile": {"viewWidth": 412, "viewHeight": 915, "deviceScaleFactor": 2.625, "maxTouchPoints": 5}}' > "$WORK/ai-android.json"

VT_FLAGS=""   # The answers come from the browser process in real time.

PLAIN=$(run builtinai.html)
DESK=$(run builtinai.html --proteus-config="$WORK/ai-desk.json")
BIG=$(run builtinai.html --proteus-config="$WORK/ai-big.json")
SMALL=$(run builtinai.html --proteus-config="$WORK/ai-small.json")
PHONE=$(run builtinai.html --proteus-config="$WORK/ai-phone.json")
OTHER=$(run builtinai.html --proteus-config="$WORK/ai-other.json")
ANDROID=$(run builtinai.html --proteus-config="$WORK/ai-android.json")
echo "plain:  $PLAIN"
echo "desk:   $DESK"
echo "small:  $SMALL"
echo "phone:  $PHONE"
echo "other:  $OTHER"
echo "android: $ANDROID"

check  "control: this browser has the language model interface"   "$(field "$PLAIN" lmThere)" "true"
check  "control: without a profile it has no model to offer"      "$(field "$PLAIN" lm)" "unavailable"
check  "control: nor a summarizer"                                "$(field "$PLAIN" sum)" "unavailable"

check  "a computer's Chrome: the language model can be fetched"   "$(field "$DESK" lm)" "downloadable"
check  "the summarizer can be fetched"                            "$(field "$DESK" sum)" "downloadable"
check  "the language detector is there, as in every Chrome read" "$(field "$DESK" ld)" "available"
check  "a language Chrome's model does not know is still refused" "$(field "$DESK" lmStrange)" "unavailable"
check  "a picture as output is still refused"                     "$(field "$DESK" lmPicture)" "unavailable"
check  "the summarizer refuses that language too"                 "$(field "$DESK" sumStrange)" "unavailable"
check  "and so does the language detector"                        "$(field "$DESK" ldStrange)" "unavailable"
check  "creating a model without a click is not allowed"          "$(field "$DESK" lmCreate)" "NotAllowedError"
check  "nor a summarizer"                                         "$(field "$DESK" sumCreate)" "NotAllowedError"
check  "a language detector is made without a click, as there"   "$(field "$DESK" ldCreate)" "made"
check  "and finds English and Arabic (patch 0099)"                "$(field "$DESK" ldDetect)" "en/ar"

check  "a computer with much memory: the same"                    "$(field "$BIG" lm)" "downloadable"
check  "a small computer has no language model, as in Chrome"     "$(field "$SMALL" lm)" "unavailable"
check  "nor a summarizer"                                         "$(field "$SMALL" sum)" "unavailable"
check  "but the small model that detects a language"              "$(field "$SMALL" ld)" "available"

check  "a phone profile is not touched: language model"           "$(field "$PHONE" lm)" "$(field "$PLAIN" lm)"
check  "a phone profile is not touched: language detector"        "$(field "$PHONE" ld)" "$(field "$PLAIN" ld)"
check  "another vendor's browser is not touched"                  "$(field "$OTHER" lm)" "$(field "$PLAIN" lm)"
check  "an Android phone's Chrome has the detector too"           "$(field "$ANDROID" ld)" "available"
check  "and it detects there"                                     "$(field "$ANDROID" ldDetect)" "en/ar"
check  "without a profile there is still no detector"            "$(field "$PLAIN" ldDetect)" "$(field "$PLAIN" ldCreate)"
