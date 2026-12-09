#!/usr/bin/env bash
# Runs on the Linux build server, started by make-release.ps1. Turns the staged
# repository into release bundles in one go:
#
#   1. applies the staged kernel sources and edits, rebuilds the Linux kernel and
#      runs every kernel test on it;
#   2. records kernel changes that are not committed yet as one commit in the Chromium
#      checkout and exports the whole patch series;
#   3. builds the Windows kernel;
#   4. assembles the bundles (package.sh).
#
# A failing step stops the run: no bundle is made from a kernel that failed a test.
#
# usage: server-release.sh <version> <jobs> [commit message for uncommitted kernel changes] [official]
#   official   the bundles hold the optimised kernels: after the steps above, both are
#              built in folders of their own (many hours when the kernel changed) and
#              the bundles are made from those. The tests of step 1 ran on the fast
#              Linux build of the same sources.
#   /opt/proteus/stage          kernel src/, tests/, edits/  (as push-and-test.ps1 stages them)
#   /opt/proteus/release-stage  manager/, release/, LICENSE
# Writes /opt/proteus/release.log (by its caller), release-tests.log and, when
# finished, release.done holding the exit code. Bundles land in /opt/proteus/release-out.
set -uo pipefail

ROOT=/opt/proteus
VERSION=$1
JOBS=$2
MESSAGE=${3:-}
FLAVOUR=${4:-}
[ -z "$FLAVOUR" ] || [ "$FLAVOUR" = official ] || { echo "unknown flavour $FLAVOUR"; exit 2; }
SRC="$ROOT/chromium/src"
# The commit the patch series starts from, and the Windows toolchain package the
# cross-build uses (upstream's hash, and the hash of the package made on this server).
BASE_COMMIT=5ff9b21a37
# BoringSSL is a repository of its own inside the checkout (third_party/boringssl/src),
# with patches of its own: the commit Chromium pins, which they start from.
BORINGSSL=third_party/boringssl/src
BORINGSSL_BASE=ea9f3a34c3
# So is ANGLE, which draws WebGL (third_party/angle): patch 0037 changes it.
ANGLE=third_party/angle
ANGLE_BASE=5325970247
# And V8, which runs a page's scripts (v8): patch 0080 changes it.
V8=v8
V8_BASE=87d7094b57e
TOOLCHAIN_UPSTREAM=3bfcb536c8
TOOLCHAIN_OURS=e1fc4eb033

rm -f "$ROOT/release.done"
trap 'echo $? > "$ROOT/release.done"' EXIT
set -e
cd "$ROOT"

echo "== 1. Linux kernel and its tests  $(date -u +%FT%TZ)"
: > release-tests.log
FAILED=0
for file in stage/tests/*.test.sh; do
  name=$(basename "$file" .test.sh)
  case "$name" in *-win) continue ;; esac       # Tests for the Windows kernel.
  # The first run applies the sources and rebuilds; the others find nothing to build.
  if ./server-test.sh "$name" "$JOBS" > "release-test-$name.log" 2>&1; then result=ok; else result=FAILED; FAILED=1; fi
  echo "$name $result ok=$(grep -ac '^ok' "release-test-$name.log") fail=$(grep -ac '^FAIL' "release-test-$name.log")" | tee -a release-tests.log
  grep -a '^FAIL\|EDIT-FAILED' "release-test-$name.log" | cut -c1-200 | tee -a release-tests.log || true
  if grep -aq 'EDIT-FAILED\|^FAILED:' "release-test-$name.log"; then
    # The kernel itself did not build: the remaining tests would only repeat that.
    grep -a -A20 '^FAILED:' "release-test-$name.log" | cut -c1-400 | head -60
    exit 1
  fi
done
[ $FAILED -eq 0 ] || { echo "kernel tests failed: no release"; exit 1; }

echo "== 2. patch series  $(date -u +%FT%TZ)"
cd "$SRC"
G="git -c user.name=Proteus -c user.email=proteus@localhost"
git add -A -- $(cd "$ROOT/stage/src" && find . -type f | sed 's|^\./||')
# Not BoringSSL's pointer: its changes are commits in its own repository, exported below.
git add -u -- . ":(exclude)$BORINGSSL" ":(exclude)$V8"
for inner in "$BORINGSSL" "$ANGLE" "$V8"; do
  if [ -n "$(git -C "$inner" status --short --untracked-files=no)" ]; then
    [ -n "$MESSAGE" ] || { echo "$inner has uncommitted changes: give a commit message"; exit 1; }
    git -C "$inner" add -u
    $G -C "$inner" commit -q -m "proteus: $MESSAGE"
  fi
done
if ! git diff --cached --quiet; then
  [ -n "$MESSAGE" ] || { echo "the kernel has uncommitted changes: give a commit message"; exit 1; }
  $G commit -q -m "proteus: $MESSAGE"
fi
git log --oneline -3
rm -rf "$ROOT/patches" && mkdir -p "$ROOT/patches/boringssl" "$ROOT/patches/angle" "$ROOT/patches/v8"
$G format-patch -q "$BASE_COMMIT" -o "$ROOT/patches"
$G -C "$BORINGSSL" format-patch -q "$BORINGSSL_BASE" -o "$ROOT/patches/boringssl"
$G -C "$ANGLE" format-patch -q "$ANGLE_BASE" -o "$ROOT/patches/angle"
$G -C "$V8" format-patch -q "$V8_BASE" -o "$ROOT/patches/v8"
tar -cf "$ROOT/patches.tar" -C "$ROOT/patches" .
echo "patches: $(ls "$ROOT/patches"/*.patch | wc -l), for BoringSSL: $(ls "$ROOT/patches/boringssl" | wc -l), for ANGLE: $(ls "$ROOT/patches/angle" | wc -l), for V8: $(ls "$ROOT/patches/v8" | wc -l)"

echo "== 3. Windows kernel  $(date -u +%FT%TZ)"
cd "$ROOT"
bash ./server-build.sh win "$JOBS" "$TOOLCHAIN_UPSTREAM" "$TOOLCHAIN_OURS" > build-win.log 2>&1 || true
if [ "$(cat build-win.done)" != "0" ]; then
  grep -a -A14 'FAILED' build-win.log | cut -c1-500 | head -60
  exit 1
fi

if [ "$FLAVOUR" = official ]; then
  # Windows first: it is the kernel most of the people who use this run.
  for target in win linux; do
    echo "== 3b. official $target kernel  $(date -u +%FT%TZ)"
    bash ./server-build.sh "$target" "$JOBS" "$TOOLCHAIN_UPSTREAM" "$TOOLCHAIN_OURS" official > "build-$target-official.log" 2>&1 || true
    if [ "$(cat "build-$target-official.done")" != "0" ]; then
      grep -a -A14 'FAILED' "build-$target-official.log" | cut -c1-500 | head -60
      exit 1
    fi
  done
fi

echo "== 4. bundles  $(date -u +%FT%TZ)"
sed -i 's/\r$//' release-stage/release/*.sh release-stage/release/README.txt
bash release-stage/release/package.sh "$VERSION" "$ROOT/release-stage" "$ROOT/release-out" $FLAVOUR
echo "RELEASE-OK $VERSION $(date -u +%FT%TZ)"
