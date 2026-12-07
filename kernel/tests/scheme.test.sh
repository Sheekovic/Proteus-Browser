# Patch 0053: prefers-color-scheme from the profile.
# Sourced by server-test.sh / win-test.sh, which provide run/field/check/differ and $WORK.

echo '{"seed": "1"}' > "$WORK/cs-bare.json"
echo '{"seed": "1", "colorScheme": "light"}' > "$WORK/cs-light.json"
echo '{"seed": "1", "colorScheme": "dark"}' > "$WORK/cs-dark.json"
echo '{"seed": "1", "colorScheme": "sepia"}' > "$WORK/cs-bad.json"

PLAIN=$(run scheme.html)
BARE=$(run scheme.html --proteus-config="$WORK/cs-bare.json")
LIGHT=$(run scheme.html --proteus-config="$WORK/cs-light.json")
DARK=$(run scheme.html --proteus-config="$WORK/cs-dark.json")
BAD=$(run scheme.html --proteus-config="$WORK/cs-bad.json")
# The machine's own setting turned to dark: the profile's choice still holds.
FORCED=$(run scheme.html --force-dark-mode)
FORCED_LIGHT=$(run scheme.html --force-dark-mode --proteus-config="$WORK/cs-light.json")
echo "plain:  $PLAIN"
echo "light:  $LIGHT"
echo "dark:   $DARK"
echo "forced: $FORCED"
echo "forced, light profile: $FORCED_LIGHT"

check  "a profile without the setting changes nothing"        "$(field "$BARE" dark)" "$(field "$PLAIN" dark)"
check  "a setting that is neither is no setting"              "$(field "$BAD" dark)" "$(field "$PLAIN" dark)"
check  "a light profile: not dark"                            "$(field "$LIGHT" dark)" "false"
check  "a light profile: light"                               "$(field "$LIGHT" light)" "true"
check  "a dark profile: dark"                                 "$(field "$DARK" dark)" "true"
check  "a dark profile: not light"                            "$(field "$DARK" light)" "false"
differ "a dark profile's page is painted for the dark"        "$(field "$DARK" text)" "$(field "$LIGHT" text)"
check  "control: the machine set to dark tells a page so"     "$(field "$FORCED" dark)" "true"
check  "on a dark machine a light profile is light"           "$(field "$FORCED_LIGHT" dark)" "false"
check  "on a dark machine a light profile is painted light"   "$(field "$FORCED_LIGHT" text)" "$(field "$LIGHT" text)"
