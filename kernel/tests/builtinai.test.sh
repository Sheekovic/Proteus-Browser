# Patch 0050: Chrome's built-in AI answered for as Google Chrome answers for it.
# Sourced by server-test.sh / win-test.sh, which provide run/field/check/differ and $WORK.

echo '{"seed": "1"}' > "$WORK/ai-desk.json"
echo '{"seed": "1", "deviceMemory": 16}' > "$WORK/ai-big.json"
echo '{"seed": "1", "deviceMemory": 4}' > "$WORK/ai-small.json"
echo '{"seed": "1", "mobile": {"viewWidth": 412, "viewHeight": 915, "deviceScaleFactor": 2.625, "maxTouchPoints": 5}}' > "$WORK/ai-phone.json"
echo '{"seed": "1", "chromeObject": false}' > "$WORK/ai-other.json"

VT_FLAGS=""   # The answers come from the browser process in real time.

PLAIN=$(run builtinai.html)
DESK=$(run builtinai.html --proteus-config="$WORK/ai-desk.json")
BIG=$(run builtinai.html --proteus-config="$WORK/ai-big.json")
SMALL=$(run builtinai.html --proteus-config="$WORK/ai-small.json")
PHONE=$(run builtinai.html --proteus-config="$WORK/ai-phone.json")
OTHER=$(run builtinai.html --proteus-config="$WORK/ai-other.json")
echo "plain:  $PLAIN"
echo "desk:   $DESK"
echo "small:  $SMALL"
echo "phone:  $PHONE"
echo "other:  $OTHER"

check  "control: this browser has the language model interface"   "$(field "$PLAIN" lmThere)" "true"
check  "control: without a profile it has no model to offer"      "$(field "$PLAIN" lm)" "unavailable"
check  "control: nor a summarizer"                                "$(field "$PLAIN" sum)" "unavailable"

check  "a computer's Chrome: the language model can be fetched"   "$(field "$DESK" lm)" "downloadable"
check  "the summarizer can be fetched"                            "$(field "$DESK" sum)" "downloadable"
check  "the language detector can be fetched"                     "$(field "$DESK" ld)" "downloadable"
check  "a language Chrome's model does not know is still refused" "$(field "$DESK" lmStrange)" "unavailable"
check  "a picture as output is still refused"                     "$(field "$DESK" lmPicture)" "unavailable"
check  "the summarizer refuses that language too"                 "$(field "$DESK" sumStrange)" "unavailable"
check  "and so does the language detector"                        "$(field "$DESK" ldStrange)" "unavailable"
check  "creating a model without a click is not allowed"          "$(field "$DESK" lmCreate)" "NotAllowedError"
check  "nor a summarizer"                                         "$(field "$DESK" sumCreate)" "NotAllowedError"
check  "nor a language detector"                                  "$(field "$DESK" ldCreate)" "NotAllowedError"

check  "a computer with much memory: the same"                    "$(field "$BIG" lm)" "downloadable"
check  "a small computer has no language model, as in Chrome"     "$(field "$SMALL" lm)" "unavailable"
check  "nor a summarizer"                                         "$(field "$SMALL" sum)" "unavailable"
check  "but the small model that detects a language"              "$(field "$SMALL" ld)" "downloadable"

check  "a phone profile is not touched: language model"           "$(field "$PHONE" lm)" "$(field "$PLAIN" lm)"
check  "a phone profile is not touched: language detector"        "$(field "$PHONE" ld)" "$(field "$PLAIN" ld)"
check  "another vendor's browser is not touched"                  "$(field "$OTHER" lm)" "$(field "$PLAIN" lm)"
