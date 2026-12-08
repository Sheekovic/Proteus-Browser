# A Mac profile's WebRTC video codecs have a Mac's shape.
# Sourced by win-test.sh, which provides run/field/check/differ/show and $WORK.
#
# Patch 0069. Google Chrome on an Apple-silicon Mac lists H.264 High at level 5.2
# (640034) and H.265 Main at level 6.2 (186), and no H.265 Main 10; a Mac profile on
# a Windows machine listed that machine's card's levels and its Main 10. Needs a card
# that encodes H.264 High (the graphics process on): skipped on a machine without one.

GPU_FLAGS=""
echo '{"seed": "1", "platform": "MacIntel", "uaData": {"platform": "macOS"}}' > "$WORK/codmac.json"
echo '{"seed": "1", "platform": "Win32", "uaData": {"platform": "Windows"}}' > "$WORK/codwin.json"

PLAIN=$(run rtccodecs.html)
show "no profile" "$PLAIN"
if [ "$(field "$PLAIN" high)" = "none" ] || [ -z "$(field "$PLAIN" high)" ]; then
  echo "skip: this machine's card encodes no H.264 High"
else
  MAC=$(run rtccodecs.html --proteus-config="$WORK/codmac.json")
  WIN=$(run rtccodecs.html --proteus-config="$WORK/codwin.json")
  show "Mac profile" "$MAC"
  check "a Mac profile's H.264 High is at a Mac's level"    "$(field "$MAC" high)" "640034"
  check "a Windows profile keeps the machine's"             "$(field "$WIN" high)" "$(field "$PLAIN" high)"
  if [ "$(field "$PLAIN" h265)" = "none" ]; then
    check "the machine encodes no H.265: none is added"     "$(field "$MAC" h265)" "none"
  else
    check "a Mac profile's H.265 is Main at a Mac's level"  "$(field "$MAC" h265)" "level-id=186;profile-id=1;tier-flag=0;tx-mode=SRST"
    check "and its offer has no H.265 Main 10"              "$(field "$MAC" offeredmain10)" "0"
    check "a Windows profile keeps the machine's H.265"     "$(field "$WIN" h265)" "$(field "$PLAIN" h265)"
  fi
fi
