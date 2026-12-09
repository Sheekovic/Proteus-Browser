#!/usr/bin/env bash
# Runs on the Linux build server. Applies the staged Proteus sources and edit scripts
# to the Chromium checkout, without building anything. server-test.sh and
# server-release.sh start with it.
# usage: server-apply.sh
set -euo pipefail
ROOT=/opt/proteus
STAGE="$ROOT/stage"
SRC="$ROOT/chromium/src"
echo "== apply sources"
# Line endings are fixed in text files only (grep -I matches nothing in a binary
# one): doing it to a picture corrupts it.
find "$STAGE" -type f -exec grep -Iq . {} \; -exec sed -i 's/\r$//' {} +
# Only the files that differ are copied: a copy of an unchanged file looks new to the
# build, which then compiles everything that depends on it again, at every test.
(cd "$STAGE/src" && find . -type f -print0) | while IFS= read -r -d '' file; do
  if ! cmp -s "$STAGE/src/$file" "$SRC/$file"; then
    mkdir -p "$(dirname "$SRC/$file")"
    cp "$STAGE/src/$file" "$SRC/$file"
  fi
done
# Edit scripts build on one another (a later patch rewrites lines an earlier one
# added), so a script cannot be re-run once its successors have been applied.
# applied-edits.txt records which scripts this checkout already has; only newer
# ones run, in order. On a fresh checkout the file is absent and all of them run.
APPLIED="$ROOT/applied-edits.txt"
touch "$APPLIED"
LAST_APPLIED=$(tail -n 1 "$APPLIED")
for script in "$STAGE"/edits/*.py; do
  name=$(basename "$script")
  # The newest recorded script is re-run on purpose: it is the one under
  # development, and its edits are individually safe to repeat.
  if grep -qx "$name" "$APPLIED" && [ "$name" != "$LAST_APPLIED" ]; then
    continue
  fi
  # A failing edit script must stop the run: building a half-applied patch only
  # produces confusing compile errors.
  if ! python3 "$script" "$SRC" > "$ROOT/edit.log" 2>&1; then
    cat "$ROOT/edit.log"
    echo "EDIT-FAILED $name"
    exit 1
  fi
  grep -v 'already applied' "$ROOT/edit.log" || true
  grep -qx "$name" "$APPLIED" || echo "$name" >> "$APPLIED"
done

