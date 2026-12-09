# Patches 0079 and 0080: a page driven through DevTools, as Puppeteer, Playwright and
# Selenium drive one. The code a script has run in the page is not in the stacks of
# the page's functions, and a page that is shown keeps the focus with keepFocus.
# Sourced by server-test.sh or win-test.sh, which provide field/check/show, $WORK,
# $PORT and $STAGE ($KERNEL on Windows).
#
# The page is read through DevTools by cdp_probe.py. On Linux the browser has no
# window; on Windows it has one, and a second browser's window covers it.

CHROME=${KERNEL:-./out/Linux/chrome}
case "$(uname -s)" in
  MINGW*|MSYS*) WINDOWED=1; PY=python ;;
  *) WINDOWED=0; PY=python3 ;;
esac
echo '{"seed": "1", "keepFocus": true}' > "$WORK/driven-keep.json"
echo '{"seed": "1"}' > "$WORK/driven-bare.json"

driven() {  # driven <debug port> <config> [newtab] [more chrome flags]: the RESULT line
  N=$((N + 1))
  local debug=$1 config=$2 newtab=$3; shift 3
  local mode="--headless=new --no-sandbox"
  # In a window, as the manager starts a profile: a covered window is still shown
  # (COVERED_IS_SHOWN in kernelConfig.ts). Without it, what else is on the screen
  # at that moment decides whether the page is shown.
  [ $WINDOWED -eq 1 ] && mode="--window-position=60,60 --window-size=700,500 --disable-backgrounding-occluded-windows"
  "$CHROME" $mode --user-data-dir="$(mktemp -d "$WORK/profile-XXXXXX")" --remote-debugging-port=$debug \
    --no-first-run --no-default-browser-check --proteus-config="$config" "$@" about:blank >/dev/null 2>&1 &
  local browser=$! tries=0
  while ! curl -s "http://127.0.0.1:$debug/json/version" >/dev/null && [ $tries -lt 30 ]; do sleep 1; tries=$((tries + 1)); done
  timeout 90 $PY "$STAGE/tests/cdp_probe.py" $debug "http://127.0.0.1:$PORT/driven.html" $newtab 2>&1 | grep -o 'RESULT .*' || echo "RESULT (none)"
}
closeall() {  # Closed through DevTools: on Windows the processes are not this shell's to signal.
  for debug in "$@"; do
    local ws=$(curl -s "http://127.0.0.1:$debug/json/version" | grep -o 'ws://[^"]*')
    [ -n "$ws" ] && $PY -c "
import socket,sys,os,base64
h,p=sys.argv[1].split('://')[1].split('/',1); host,port=h.split(':')
s=socket.create_connection((host,int(port)),5)
s.sendall(('GET /%s HTTP/1.1\r\nHost: %s\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\n\r\n'%(p,h,base64.b64encode(os.urandom(16)).decode())).encode())
s.recv(1024); d=b'{\"id\":1,\"method\":\"Browser.close\"}'; m=os.urandom(4)
s.sendall(bytes([0x81,0x80|len(d)])+m+bytes(b^m[i%4] for i,b in enumerate(d)))
" "$ws" 2>/dev/null
  done
  sleep 2
}

KEEP=$(driven 9531 "$WORK/driven-keep.json" newtab)
BARE=$(driven 9532 "$WORK/driven-bare.json" -)
show "keepFocus" "$KEEP"
show "without" "$BARE"
closeall 9531 9532

check "a function called from callFunctionOn sees no frame of the caller's"   "$(field "$KEEP" pptr)" "clean,1,null"
check "the same from Runtime.evaluate"                                       "$(field "$KEEP" evaluate)" "clean,1,null"
check "the same from code that evaluate ran through eval"                    "$(field "$KEEP" eval)" "clean,1,null"
check "control: the page's own caller is still seen, in the stack and as caller" "$(field "$KEEP" page)" "clean,2,fn"
check "with keepFocus a shown page has the focus"                            "$(field "$KEEP" focus)" "true/visible"
check "and a page behind a new tab has lost it, as in any browser"           "$(field "$KEEP" behind)" "false/hidden"

if [ $WINDOWED -eq 1 ]; then
  # Two windows, the second over the first, both started as the manager starts a
  # profile: the one behind is still a shown page with the focus.
  BACK=$(driven 9533 "$WORK/driven-keep.json" -)
  FRONT=$(driven 9534 "$WORK/driven-keep.json" - --window-position=40,40 --window-size=760,560)
  sleep 1
  BACK=$(timeout 60 $PY "$STAGE/tests/cdp_probe.py" 9533 "http://127.0.0.1:$PORT/driven.html" 2>&1 | grep -o 'RESULT .*')
  show "the window behind" "$BACK"
  closeall 9533 9534
  check "a window under another, as the manager starts it, is shown and has the focus" "$(field "$BACK" focus)" "true/visible"
fi
