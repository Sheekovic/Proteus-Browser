# Every way a page looks for a font finds the same fonts.
# Sourced by server-test.sh, which provides run/field/check/differ/show and $WORK.
#
# A page looks for a font by measuring text set in it before each generic family, and
# by asking for it by name (local()). On the machine the font is on, all of them find
# it. A claimed font drawn with a stand-in was found by measuring and not by name when
# the stand-in's full name is not its family's ("Gelasio Regular"), and a face that
# Windows answers to as a family ("Segoe UI Light") was found by name and not by
# measuring. iphey.com looks in three ways and holds a difference against the browser.
#
# The stand-in is Gelasio, from the fonts the browser's own tests use: its plain face is
# named "Gelasio Regular", and it has a bold face and no light one.

mkdir -p "$WORK/ways"
cp third_party/test_fonts/test_fonts/Gelasio-*.ttf "$WORK/ways/"
CANDIDATES='Segoe UI|Segoe UI Light|Segoe UI Semibold|Segoe UI Bold|Segoe UI Historic|Proteus Missing Font'
PAGE="fontways.html?candidates=$(python3 -c 'import sys, urllib.parse; print(urllib.parse.quote(sys.argv[1]))' "$CANDIDATES")"
echo "{\"seed\": \"1\", \"fonts\": [\"Segoe UI\"], \"fontDir\": \"$WORK/ways\", \"fontAliases\": {\"Segoe UI\": [\"Gelasio\"]}}" > "$WORK/ways.json"

decode() { python3 -c 'import sys, urllib.parse; print(urllib.parse.unquote(sys.argv[1]))' "$1"; }

WAYS=$(run "$PAGE" --proteus-config="$WORK/ways.json")
show "a claimed font on a stand-in" "$WAYS"

check "no font is found in one way and not in another"   "$(decode "$(field "$WAYS" disagree)")" "none"
check "the font and its faces are found in every way"    "$(field "$WAYS" everyWay)" "4"
check "asked for by name, the plain face is found"       "$(field "$WAYS" local)" "4"
check "what the profile does not have is found in none"  "$(decode "$(field "$WAYS" noWay)")" "Segoe UI Historic|Proteus Missing Font"
