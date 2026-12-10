#!/usr/bin/env bash
# Assembles the release bundles on the build server from kernels that are already
# built (out/Win) and from the staged repository files. Proteus is released for
# Windows only.
#
# The bundle is one folder that runs as it is: the kernel, the manager, and the
# Node.js runtime the manager needs.
#
#   Proteus-<version>-win-x64.zip
#   SHA256SUMS.txt
#
# usage: package.sh <version> <stage dir> <output dir> [official]
#   <stage dir> holds manager/, release/ and LICENSE from the repository.
#   official    take the optimised kernel (out/WinOfficial, see server-build.sh)
#               instead of the fast one
set -euo pipefail

VERSION=$1
STAGE=$(realpath "$2")
OUT=$(realpath -m "$3")
FLAVOUR=${4:-}
SRC=/opt/proteus/chromium/src
case "$FLAVOUR" in
  "")       KERNEL_WIN="$SRC/out/Win" ;;
  official) KERNEL_WIN="$SRC/out/WinOfficial" ;;
  *) echo "unknown flavour $FLAVOUR" >&2; exit 2 ;;
esac
[ -f "$KERNEL_WIN/chrome.exe" ] && [ -f "$KERNEL_WIN/chromedriver.exe" ] || { echo "there is no built kernel in $KERNEL_WIN" >&2; exit 1; }
echo "kernel: $KERNEL_WIN"
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
mkdir -p "$OUT"
# Only this version's files: "0.1.0" is also part of every preview's name.
rm -f "$OUT/Proteus-$VERSION-win-x64.zip" "$OUT/Proteus-$VERSION-linux-x64.tar.xz" "$OUT/SHA256SUMS.txt"

# --- Node.js: the newest 24.x release, checked against the checksums published with it.
NODE_DIST=https://nodejs.org/dist/latest-v24.x
curl -fsSL "$NODE_DIST/SHASUMS256.txt" -o "$WORK/SHASUMS256.txt"
node_file() {  # node_file <suffix>  -> downloads and verifies, prints the path
  local name
  name=$(grep -E " node-v24\.[0-9.]+-$1\$" "$WORK/SHASUMS256.txt" | awk '{print $2}')
  [ -n "$name" ] || { echo "no Node.js build for $1" >&2; exit 1; }
  curl -fsSL "$NODE_DIST/$name" -o "$WORK/$name"
  (cd "$WORK" && grep " $name\$" SHASUMS256.txt | sha256sum -c --quiet -)
  echo "$WORK/$name"
}

# --- What the bundle holds besides the kernel.
common() {  # common <bundle dir>
  local dir=$1
  mkdir -p "$dir/manager" "$dir/kernel" "$dir/node" "$dir/licenses"
  cp -r "$STAGE/manager/src" "$STAGE/manager/ui" "$STAGE/manager/package.json" "$dir/manager/"
  cp "$STAGE/LICENSE" "$dir/LICENSE.txt"
  # The skill that teaches an AI assistant to drive Proteus; Settings shows where it is.
  mkdir -p "$dir/skill" && cp -r "$STAGE/.claude/skills/proteus" "$dir/skill/proteus"
  sed "s/@VERSION@/$VERSION/g" "$STAGE/release/README.txt" > "$dir/README.txt"
  cp "$SRC/LICENSE" "$dir/licenses/Chromium-LICENSE.txt"
  # Licences of what the manager includes (the readings its identities are drawn from).
  cp "$STAGE/manager/licenses/"* "$dir/licenses/"
  # The fonts that come with Proteus, each checked against release/fonts.txt, and
  # their licences (fetched once; later runs take them from the cache).
  bash "$STAGE/release/fetch-fonts.sh" "$STAGE/release/fonts.txt" "$dir" /opt/proteus/fonts-cache/files
  # Which version this folder is: the manager reads it when asked whether there is a newer one.
  echo "$VERSION" > "$dir/VERSION.txt"
}

# --- Windows
WIN="$WORK/win/Proteus"
common "$WIN"
# The manifest named after the version, the newest one only: a build folder that was
# used for an earlier Chromium still has that one's, and the manager, which reads the
# kernel's version from the name, would not know which of two to believe.
(cd "$KERNEL_WIN" && cp --parents chrome.exe chromedriver.exe chrome.dll chrome_elf.dll chrome_wer.dll ./*.pak icudtl.dat \
    snapshot_blob.bin "$(ls -t ./*.manifest | head -n 1)" d3dcompiler_47.dll dxcompiler.dll libEGL.dll libGLESv2.dll \
    vk_swiftshader.dll vk_swiftshader_icd.json vulkan-1.dll msvcp140*.dll vcruntime140*.dll \
    vccorlib140.dll locales/*.pak "$WIN/kernel/")
cp -r "$KERNEL_WIN/MEIPreload" "$WIN/kernel/"
# The ICU data Chrome on Android has, for an Android profile (kernel patch 0091).
cp "$SRC/third_party/icu/android/icudtl.dat" "$WIN/kernel/icudtl-android.dat"
# Chromium's own language detection model, which a Chrome profile's built-in language
# detector runs (kernel patch 0099).
cp "$SRC/components/test/data/translate/valid_model.tflite" "$WIN/kernel/proteus_language_detection.tflite"
NODE_WIN=$(node_file "win-x64.zip")
unzip -q "$NODE_WIN" -d "$WORK/node-win"
cp "$WORK"/node-win/node-*/node.exe "$WIN/node/"
cp "$WORK"/node-win/node-*/LICENSE "$WIN/licenses/Node.js-LICENSE.txt"
# CRLF line endings, as Windows' command interpreter expects.
sed 's/\r$//; s/$/\r/' "$STAGE/release/Start Proteus.cmd" > "$WIN/Start Proteus.cmd"
sed 's/\r$//; s/$/\r/' "$STAGE/release/Install Proteus.cmd" > "$WIN/Install Proteus.cmd"
sed 's/\r$//; s/$/\r/' "$STAGE/release/install.ps1" > "$WIN/install.ps1"
# The icon of the shortcuts an install makes.
cp "$STAGE/branding/proteus.ico" "$WIN/proteus.ico"
(cd "$WORK/win" && zip -q -r -9 "$OUT/Proteus-$VERSION-win-x64.zip" Proteus)

(cd "$OUT" && sha256sum Proteus-"$VERSION"-* > SHA256SUMS.txt && cat SHA256SUMS.txt && ls -la)
