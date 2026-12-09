#!/usr/bin/env bash
# Runs on the Linux build server. Applies the staged Proteus sources and edits,
# incrementally rebuilds the Linux kernel, then runs one test from stage/tests.
# usage: server-test.sh <test-name> <jobs>      (runs stage/tests/<test-name>.test.sh)
set -uo pipefail

ROOT=/opt/proteus
STAGE="$ROOT/stage"
SRC="$ROOT/chromium/src"
NAME="$1"
DONE="$ROOT/test-$NAME.done"
rm -f "$DONE"
SERVER=
trap 'CODE=$?; [ -n "$SERVER" ] && kill $SERVER 2>/dev/null; echo $CODE > "$DONE"' EXIT
set -e

export PATH="$ROOT/depot_tools:$PATH"
export DEPOT_TOOLS_UPDATE=0

# The staged sources and edit scripts go into the checkout first (server-apply.sh).
bash "$ROOT/server-apply.sh" || exit 1
cd "$SRC"
echo "== incremental build started $(date -u +%FT%TZ)"
autoninja -j "$2" -C out/Linux chrome > "$ROOT/test-$NAME-build.log" 2>&1 || {
  grep -a -A30 'FAILED' "$ROOT/test-$NAME-build.log" | cut -c1-600 | head -120
  exit 1
}
echo "== build ok $(date -u +%FT%TZ)"

WORK=$(mktemp -d)
cp "$STAGE"/tests/*.html "$WORK/"
PORT=8790
python3 "$STAGE/tests/serve.py" "$WORK" $PORT &
SERVER=$!
sleep 1

# Helpers for the test files -------------------------------------------------
N=0
GPU_FLAGS="--disable-gpu"
# Virtual time makes page timers finish instantly. A test that depends on real
# network time (WebRTC) clears this and holds the page's load event instead.
VT_FLAGS="--virtual-time-budget=6000"
run() {  # run <page> [chrome flags...]  -> prints the page's RESULT line
  N=$((N + 1))
  local page=$1; shift
  timeout 90 ./out/Linux/chrome --headless=new --no-sandbox $GPU_FLAGS \
    --user-data-dir="$(mktemp -d "$WORK/profile-XXXXXX")" $VT_FLAGS "$@" \
    --dump-dom "http://127.0.0.1:$PORT/$page" 2>/dev/null |
    grep -o 'RESULT [^<]*' || echo "RESULT (none)"
}
browse() {  # browse <seconds> <page> [chrome flags...]: the page stays open that long;
  # its profile folder is then $BROWSED
  N=$((N + 1))
  local seconds=$1 page=$2; shift 2
  BROWSED=$(mktemp -d "$WORK/profile-XXXXXX")
  timeout "$seconds" ./out/Linux/chrome --headless=new --no-sandbox $GPU_FLAGS \
    --user-data-dir="$BROWSED" "$@" "http://127.0.0.1:$PORT/$page" >/dev/null 2>&1
}
field() { echo "$1" | tr ' ' '\n' | grep "^$2=" | cut -d= -f2-; }
FAIL=0
check() { if [ "$2" = "$3" ]; then echo "ok   $1"; else echo "FAIL $1 ($2 vs $3)"; FAIL=1; fi; }
differ() { if [ "$2" != "$3" ]; then echo "ok   $1"; else echo "FAIL $1 (both $2)"; FAIL=1; fi; }
show() { echo "$1: $(echo "$2" | tr ' ' '\n' | sed 's/^/    /')"; }

set +e
. "$STAGE/tests/$NAME.test.sh"
set -e

if [ $FAIL -eq 0 ]; then echo "TEST-OK"; else echo "TEST-FAIL"; exit 1; fi
