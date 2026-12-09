#!/usr/bin/env bash
# Pulls the readings donated since the last pull from the receiver
# (services/readings-receiver) into a folder of the build server, one file each.
#
# The receiver's address and token are not in the repository: they are read from a
# file of the server's own (default /opt/proteus/readings.env) holding
#   READINGS_URL=https://proteus-browser.com/readings
#   READINGS_TOKEN=<the receiver's pull-token, a file of the web host beside public_html>
# A pulled reading is anyone's word; nothing takes from it until it has been looked at.
#
# usage: pull-readings.sh [env file] [folder, default /opt/proteus/readings]
#        (from cron, once a day: 17 4 * * * bash /opt/proteus/pull-readings.sh)
set -euo pipefail
ENV_FILE=${1:-/opt/proteus/readings.env}
DEST=${2:-/opt/proteus/readings}
# shellcheck disable=SC1090
. "$ENV_FILE"
: "${READINGS_URL:?READINGS_URL is not set in $ENV_FILE}" "${READINGS_TOKEN:?READINGS_TOKEN is not set in $ENV_FILE}"
mkdir -p "$DEST"
LAST="$DEST/.last"
after=$(cat "$LAST" 2>/dev/null || true)
pulled=0
while :; do
  listing=$(curl -fsS -H "Authorization: Bearer $READINGS_TOKEN" --get --data-urlencode "after=$after" "$READINGS_URL/list")
  keys=$(printf '%s' "$listing" | python3 -c 'import json, sys; print("\n".join(json.load(sys.stdin)["keys"]))')
  [ -z "$keys" ] && break
  while IFS= read -r key; do
    file="$DEST/$(echo "$key" | sed 's|^readings/||; s|/|-|')"
    curl -fsS -H "Authorization: Bearer $READINGS_TOKEN" --get --data-urlencode "key=$key" "$READINGS_URL/get" -o "$file.part"
    mv "$file.part" "$file"
    after=$key; echo "$after" > "$LAST"; pulled=$((pulled + 1))
  done <<< "$keys"
  more=$(printf '%s' "$listing" | python3 -c 'import json, sys; print(json.load(sys.stdin)["more"])')
  [ "$more" = "True" ] || break
done
echo "pulled $pulled reading(s) into $DEST"
