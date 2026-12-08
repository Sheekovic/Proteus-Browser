# Patch 0035: a page is laid out at the scale of the profile's system while the window
# is drawn at the machine's.
# Sourced by server-test.sh / win-test.sh, which provide run/field/check/differ and $WORK.
#
# The truth is the browser really started at a scale (--force-device-scale-factor),
# which is what a machine set to that scale is. A profile with that scale, on a
# browser at the machine's own, must read the same in everything a page can measure.

echo '{"seed": "1", "screen": {"width": 1536, "height": 864, "availWidth": 1536, "availHeight": 824}}' > "$WORK/screen.json"
SCALE_KEYS="ratio media mediaDpi width screen place pageBar boxBar box boxBorder lines text measure checkbox radio field range number date color button select list area progress meter rule summary fieldStyle areaStyle canvas ownClick frameRatio frameBorder image"

# Windows puts a window that has no screen a few units higher or lower at each start,
# the browser as it comes included: how far down the window is (the second and fourth
# number of "place", the fourth of "ownClick") is left out of the comparison there.
steady() {  # steady <key> <value>
  case "$(uname -s)" in MINGW*|MSYS*) ;; *) echo "$2"; return ;; esac
  case $1 in
    place)    echo "$2" | awk -F/ '{print $1 "/-/" $3 "/-"}' ;;
    ownClick) echo "$2" | awk -F/ '{print $1 "/" $2 "/" $3 "/-"}' ;;
    *)        echo "$2" ;;
  esac
}

PLAIN=$(run scale.html --proteus-config="$WORK/screen.json" --window-position=60,60 --window-size=800,600)
show "the machine's scale" "$PLAIN"
check "control: the machine's scale is 1" "$(field "$PLAIN" ratio)" "1"

for RATIO in 1.25 1.5 2; do
  echo "{\"seed\": \"1\", \"screen\": {\"width\": 1536, \"height\": 864, \"availWidth\": 1536, \"availHeight\": 824, \"pixelRatio\": $RATIO}}" > "$WORK/scale-$RATIO.json"
  # Every window is put at the same place on the machine's screen, 60 device pixels in:
  # a browser started at a scale is told the place in its own units.
  case $RATIO in 1.25) AT=48 ;; 1.5) AT=40 ;; 2) AT=30 ;; esac
  REAL=$(run scale.html --proteus-config="$WORK/screen.json" --window-position=$AT,$AT --window-size=800,600 --force-device-scale-factor=$RATIO)
  # A profile's first window leaves room for its bars, which do not grow with the
  # page (patch 0042): asked for this much more, it is as large as the other.
  case $RATIO in 1.25) SIZE=808,632 ;; 1.5) SIZE=813,653 ;; 2) SIZE=820,680 ;; esac
  OURS=$(run scale.html --proteus-config="$WORK/scale-$RATIO.json" --window-position=60,60 --window-size=$SIZE)
  # Those sizes are for the bars of the Linux build server. Where the bars are another
  # width (Windows), the window is asked for again, as much narrower or wider as it
  # came out: the comparison is of two windows of one size, however that is reached.
  for TRY in 1 2; do
    OURS_WIDE=$(field "$OURS" width); REAL_WIDE=$(field "$REAL" width)
    OFF=$(( ${OURS_WIDE%%/*} - ${REAL_WIDE%%/*} ))
    [ $OFF -eq 0 ] && break
    SIZE=$(( ${SIZE%,*} - OFF )),${SIZE#*,}
    OURS=$(run scale.html --proteus-config="$WORK/scale-$RATIO.json" --window-position=60,60 --window-size=$SIZE)
  done
  show "started at $RATIO" "$REAL"
  show "a profile at $RATIO" "$OURS"
  check  "control: started at $RATIO the page reads $RATIO" "$(field "$REAL" ratio)" "$RATIO"
  differ "control: at $RATIO borders are not the machine's" "$(field "$REAL" lines)" "$(field "$PLAIN" lines)"
  # The browser's own bars are drawn at the machine's scale. How thick a page finds
  # them (the window's size less its own) is so many units on any machine, give or
  # take the one device pixel their drawing is rounded by at each scale.
  OURS_BARS=$(field "$OURS" bars); REAL_BARS=$(field "$REAL" bars)
  check "at $RATIO: the window is as much wider than the page" "${OURS_BARS%x*}" "${REAL_BARS%x*}"
  APART=$(( ${OURS_BARS#*x} - ${REAL_BARS#*x} ))
  check "at $RATIO: its bars are as thick, within a pixel ($OURS_BARS, $REAL_BARS)" "$([ ${APART#-} -le 1 ] && echo yes || echo no)" "yes"
  for KEY in $SCALE_KEYS; do
    check "at $RATIO: $KEY is what a machine at that scale has" "$(steady $KEY "$(field "$OURS" $KEY)")" "$(steady $KEY "$(field "$REAL" $KEY)")"
  done
done
