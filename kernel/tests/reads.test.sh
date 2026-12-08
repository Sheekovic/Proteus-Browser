# Patch 0070: an active profile keeps the fingerprinting interfaces each site read, in
# "Proteus Reads.jsonl" in its profile folder; a browser without a profile keeps none.
# Sourced by server-test.sh / win-test.sh, which provide browse/check and $WORK.

echo '{"seed": "1"}' > "$WORK/reads.json"

browse 12 reads.html --proteus-config="$WORK/reads.json"
READS=$(cat "$BROWSED/Default/Proteus Reads.jsonl" 2>/dev/null)
echo "kept: $READS"
has() { case "$READS" in *"\"$1\""*) echo yes ;; *) echo no ;; esac; }

check "the site is named"                   "$(has "http://127.0.0.1:$PORT")" "yes"
check "a canvas image read is kept"         "$(has canvas.toDataURL)" "yes"
check "text measured is kept"               "$(has canvas.measureText)" "yes"
check "navigator's platform read is kept"   "$(has navigator.platform)" "yes"
check "the number of cores read is kept"    "$(has navigator.hardwareConcurrency)" "yes"
check "the screen read is kept"             "$(has screen.width)" "yes"
check "the voice list read is kept"         "$(has speechSynthesis.getVoices)" "yes"
check "what the page did not read is not"   "$(has webgl.getParameter)" "no"

browse 12 reads.html
check "control: without a profile nothing is kept" \
  "$(test -e "$BROWSED/Default/Proteus Reads.jsonl" && echo kept || echo none)" "none"
