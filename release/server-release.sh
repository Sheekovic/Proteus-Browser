#!/usr/bin/env bash
# Runs on the Linux build server, started by make-release.ps1. Turns the staged
# repository into release bundles in one go:
#
#   1. applies the staged kernel sources and edits to the Chromium checkout;
#   2. records kernel changes that are not committed yet as one commit in the Chromium
#      checkout and exports the whole patch series;
#   3. builds the Windows kernel (the optimised one for an official release);
#   4. assembles the Windows bundle (package.sh).
#
# Proteus is released for Windows only. The kernel tests are run on the Windows kernel
# (kernel/scripts/win-test.sh) before a release is published.
#
# A failing step stops the run.
#
# usage: server-release.sh <version> <jobs> [commit message for uncommitted kernel changes] [official]
#   official   the bundle holds the optimised kernel, built in a folder of its own
#              (many hours when the kernel changed).
#   /opt/proteus/stage          kernel src/, tests/, edits/  (as push-and-test.ps1 stages them)
#   /opt/proteus/release-stage  manager/, release/, LICENSE
# Writes /opt/proteus/release.log (by its caller), release-apply.log and, when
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
BASE_COMMIT=feb46ee808
# BoringSSL is a repository of its own inside the checkout (third_party/boringssl/src),
# with patches of its own: the commit Chromium pins, which they start from.
BORINGSSL=third_party/boringssl/src
BORINGSSL_BASE=7968531b8f8
# So is ANGLE, which draws WebGL (third_party/angle): patch 0037 changes it.
ANGLE=third_party/angle
ANGLE_BASE=2ec7b6db14f
# And V8, which runs a page's scripts (v8): patch 0080 changes it.
V8=v8
V8_BASE=f2f87d7723b
TOOLCHAIN_UPSTREAM=3bfcb536c8
TOOLCHAIN_OURS=e1fc4eb033

rm -f "$ROOT/release.done"
trap 'echo $? > "$ROOT/release.done"' EXIT
set -e
cd "$ROOT"

echo "== 1. Proteus sources and edits  $(date -u +%FT%TZ)"
# The kernel tests run on the Windows kernel itself (kernel/scripts/win-test.sh), on
# a Windows machine before the release is published: there is no Linux kernel any more.
if ! bash ./server-apply.sh > release-apply.log 2>&1; then
  tail -n 40 release-apply.log
  exit 1
fi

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
# The optimised kernel when the release is official, the fast one otherwise.
LOG="build-win${FLAVOUR:+-$FLAVOUR}"
bash ./server-build.sh win "$JOBS" "$TOOLCHAIN_UPSTREAM" "$TOOLCHAIN_OURS" $FLAVOUR > "$LOG.log" 2>&1 || true
if [ "$(cat "$LOG.done")" != "0" ]; then
  grep -a -A14 'FAILED' "$LOG.log" | cut -c1-500 | head -60
  exit 1
fi

echo "== 4. bundles  $(date -u +%FT%TZ)"
sed -i 's/\r$//' release-stage/release/*.sh release-stage/release/README.txt
bash release-stage/release/package.sh "$VERSION" "$ROOT/release-stage" "$ROOT/release-out" $FLAVOUR
echo "RELEASE-OK $VERSION $(date -u +%FT%TZ)"
