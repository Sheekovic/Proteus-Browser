# Patch 0055: the PlayReady key systems, as Google Chrome has them on Windows.
# Sourced by win-test.sh, which provides field/check, $KERNEL, $WORK, $PORT and $STAGE.
# Windows does the work, and only where it can: Windows 11 with its PlayReady module
# and a card that protects video. Chrome on a machine without those answers nothing
# either, so there the test only says what it read.
# A browser without a window has no protected video at all, so this one test opens a
# window (off the screen's corner, small) and reads the page through DevTools.

# Windows only: on the Linux build server there is nothing to read.
case "$(uname -s)" in
  MINGW*|MSYS*) ;;
  *) echo "skip: a test of the Windows kernel"; return 0 ;;
esac

windowed() {  # windowed <page> [chrome flags...]  -> prints the page's RESULT line
  N=$((N + 1))
  local page=$1; shift
  local debug=$((PORT + 50))
  "$KERNEL" --user-data-dir="$(mktemp -d "$WORK/profile-XXXXXX")" --remote-debugging-port=$debug \
    --no-first-run --no-default-browser-check --window-size=500,400 "$@" about:blank >/dev/null 2>&1 &
  local browser=$!
  local ws="" tries=0
  while [ -z "$ws" ] && [ $tries -lt 30 ]; do
    sleep 1; tries=$((tries + 1))
    ws=$(curl -s "http://127.0.0.1:$debug/json/version" | grep -o 'ws://[^"]*')
  done
  if [ -n "$ws" ]; then
    # The reader prints one "  name = value" line per field.
    echo "RESULT $(timeout 60 node "$STAGE/tests/probe-browser.mjs" "$ws" "http://127.0.0.1:$PORT" "$page" 2>/dev/null |
      grep '^  [a-z]* = ' | sed 's/^  //; s/ = /=/' | tr '\n' ' ')"
  else
    echo "RESULT (none)"
  fi
  # Closed through DevTools: the browser's processes are not this shell's to signal.
  node -e "const s = new WebSocket(process.argv[1]); s.onopen = () => s.send(JSON.stringify({ id: 1, method: 'Browser.close' })); setTimeout(() => process.exit(0), 3000);" "$ws" 2>/dev/null
  kill $browser 2>/dev/null
  wait $browser 2>/dev/null
}

PR=$(windowed playready.html)
OFF=$(windowed playready.html --disable-features=HardwareSecureDecryption)
echo "playready: $PR"
echo "switched off: $OFF"
check "a PlayReady name Chrome does not have stays unanswered"   "$(field "$PR" other)" "NotSupportedError"
check "control: with protected decoding off nothing answers"     "$(field "$OFF" plain)" "NotSupportedError"
if [ -n "${PROTEUS_NO_PLAYREADY:-}" ] || [ ! -f "$(cygpath -m "${SYSTEMROOT:-C:/Windows}")/System32/Windows.Media.Protection.PlayReady.dll" ]; then
  echo "skip the PlayReady answers: this machine is said or seen not to have them"
else
  check "the recommendation key system answers robustness 3000"  "$(field "$PR" plain)" "yes,required"
  check "the hardware-secure key system answers"                 "$(field "$PR" secure)" "yes,required"
fi
