#!/usr/bin/env bash
# Runs kernel tests against a Windows kernel on this machine, from Git Bash.
# The same tests/<name>.test.sh files the Linux build server runs are sourced here;
# unlike there, the browser runs with its sandbox on.
# usage: win-test.sh <folder with chrome.exe> [test-name...]      (without names: all)
set -uo pipefail

KERNEL="$(cygpath -m "$1")/chrome.exe"; shift
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
STAGE="$REPO/kernel"          # The tests refer to $STAGE/tests.
WORK=$(cygpath -m "$(mktemp -d)")
PORT=8790
# The tests call python3. A real executable of that name (not a shell function), so a
# helper a test starts in the background can be stopped by its process id.
SHIM=$(mktemp -d)
printf '#!/bin/sh\nexec python "$@"\n' > "$SHIM/python3"
chmod +x "$SHIM/python3"
PATH="$SHIM:$PATH"

cp "$STAGE"/tests/*.html "$WORK/"
python "$(cygpath -m "$STAGE/tests/serve.py")" "$WORK" $PORT &
SERVER=$!
trap 'kill $SERVER 2>/dev/null' EXIT
sleep 2

N=0
GPU_FLAGS="--disable-gpu"
VT_FLAGS="--virtual-time-budget=6000"
run() {  # run <page> [chrome flags...]  -> prints the page's RESULT line
  N=$((N + 1))
  local page=$1; shift
  timeout 90 "$KERNEL" --headless=new $GPU_FLAGS \
    --user-data-dir="$(mktemp -d "$WORK/profile-XXXXXX")" $VT_FLAGS "$@" \
    --dump-dom "http://127.0.0.1:$PORT/$page" 2>/dev/null |
    grep -o 'RESULT [^<]*' || echo "RESULT (none)"
}
browse() {  # browse <seconds> <page> [chrome flags...]: the page stays open that long;
  # its profile folder is then $BROWSED
  N=$((N + 1))
  local seconds=$1 page=$2; shift 2
  BROWSED=$(mktemp -d "$WORK/profile-XXXXXX")
  timeout "$seconds" "$KERNEL" --headless=new $GPU_FLAGS \
    --user-data-dir="$BROWSED" "$@" "http://127.0.0.1:$PORT/$page" >/dev/null 2>&1
}
field() { echo "$1" | tr ' ' '\n' | grep "^$2=" | cut -d= -f2-; }
FAIL=0
check() { if [ "$2" = "$3" ]; then echo "ok   $1"; else echo "FAIL $1 ($2 vs $3)"; FAIL=1; fi; }
differ() { if [ "$2" != "$3" ]; then echo "ok   $1"; else echo "FAIL $1 (both $2)"; FAIL=1; fi; }
show() { echo "$1: $(echo "$2" | tr ' ' '\n' | sed 's/^/    /')"; }

# Tests of what only the Linux build server has: its fonts, the kernel at out/Linux
# with openssl beside it, and a STUN server a browser on this machine can reach (here
# the firewall stands between). Their Windows counterparts, where there are any, are
# tests of their own (fonts-win).
LINUX_ONLY=" fonts fontsubs fontways fieldwidth syscolors sysfont shippedfonts safari webrtc webrtcspoof "
# Without names: every test there is.
if [ $# -eq 0 ]; then
  set -- $(ls "$STAGE"/tests/*.test.sh | xargs -n1 basename | sed 's/[.]test[.]sh$//')
fi

for NAME in "$@"; do
  echo "== $NAME"
  case "$LINUX_ONLY" in *" $NAME "*) echo "skip: a test for the Linux build server"; continue ;; esac
  GPU_FLAGS="--disable-gpu"; VT_FLAGS="--virtual-time-budget=6000"
  . "$STAGE/tests/$NAME.test.sh"
done

if [ $FAIL -eq 0 ]; then echo "TEST-OK"; else echo "TEST-FAIL"; exit 1; fi
