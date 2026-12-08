# Patch 0056: a link's hrefTranslate in a Chrome profile.
# Sourced by server-test.sh / win-test.sh, which provide run/field/check and $WORK.

echo '{"seed": "1"}' > "$WORK/ht-chrome.json"
echo '{"seed": "1", "chromeObject": false}' > "$WORK/ht-safari.json"

PLAIN=$(run hreftranslate.html)
# The profile is started as the manager starts it: with the translating service off.
CHROME=$(run hreftranslate.html --disable-features=Translate --proteus-config="$WORK/ht-chrome.json")
SAFARI=$(run hreftranslate.html --disable-features=Translate --proteus-config="$WORK/ht-safari.json")
OFF=$(run hreftranslate.html --disable-features=Translate)
echo "plain:  $PLAIN"
echo "chrome: $CHROME"
echo "safari: $SAFARI"

check "control: with the service off, a browser without a profile has no such member" "$(field "$OFF" member)" "false"
check "a Chrome profile's link has the member"                                         "$(field "$CHROME" member)" "true"
check "it reads the attribute"                                                         "$(field "$CHROME" value)" "fr"
check "and can be set"                                                                 "$(field "$CHROME" set)" "de"
check "a profile of a browser that is not Chrome has none"                             "$(field "$SAFARI" member)" "false"
