# A profile that blocks the canvas and audio surfaces (Profile.block, kernel config
# canvasBlock / audioBlock) gives a blank picture of drawn text and a silent offline
# render; one that protects them, and one that blocks nothing, give real ones.
# Sourced by server-test.sh / win-test.sh, which provide run/field/check/differ/show and $WORK.

echo '{"seed": "1", "canvasNoise": true, "audioNoise": true}' > "$WORK/protected.json"
echo '{"seed": "1", "canvasBlock": true, "audioBlock": true}' > "$WORK/blocked.json"

PROTECTED=$(run blocks.html --proteus-config="$WORK/protected.json")
BLOCKED=$(run blocks.html --proteus-config="$WORK/blocked.json")
NOWEBGL=$(run blocks.html --proteus-config="$WORK/protected.json" --disable-webgl --disable-webgl2)
show "protected" "$PROTECTED"
show "blocked" "$BLOCKED"

differ "control: protected text is inked"       "$(field "$PROTECTED" inked)" "0"
check  "control: its picture is not blank"      "$(field "$PROTECTED" blank)" "false"
differ "control: its render has sound"          "$(field "$PROTECTED" sound)" "0"
check  "blocked: drawn text reads back blank"   "$(field "$BLOCKED" inked)" "0"
check  "blocked: its picture is an empty one"   "$(field "$BLOCKED" blank)" "true"
check  "blocked: an offline render is silent"   "$(field "$BLOCKED" sound)" "0"
check  "the manager's WebGL block leaves no context" "$(field "$NOWEBGL" webgl)" "false"
