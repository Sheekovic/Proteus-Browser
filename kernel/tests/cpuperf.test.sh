# Patch 0052: navigator.cpuPerformance from the cores the profile states.
# Sourced by server-test.sh / win-test.sh, which provide run/field/check/differ and $WORK.

echo '{"seed": "1"}' > "$WORK/cp-bare.json"
for cores in 1 2 4 6 8 10 12 24; do
  echo "{\"seed\": \"1\", \"hardwareConcurrency\": $cores, \"platform\": \"Win32\"}" > "$WORK/cp-$cores.json"
done
MAC='"platform": "MacIntel", "uaData": {"brands": [{"brand": "Chromium", "version": "158"}], "fullVersionList": [{"brand": "Chromium", "version": "158.0.8127.108"}], "fullVersion": "158.0.8127.108", "platform": "macOS", "platformVersion": "15.0.0", "architecture": "arm", "bitness": "64", "model": "", "mobile": false}'
echo "{\"seed\": \"1\", \"hardwareConcurrency\": 8, $MAC}" > "$WORK/cp-mac8.json"
echo "{\"seed\": \"1\", \"hardwareConcurrency\": 4, $MAC}" > "$WORK/cp-mac4.json"

PLAIN=$(run cpuperf.html)
BARE=$(run cpuperf.html --proteus-config="$WORK/cp-bare.json")
echo "plain: $PLAIN"
echo "bare:  $BARE"

differ "control: this browser tells a page of its processor"    "$(field "$PLAIN" tier)" "absent"
check  "a profile that states no cores changes nothing"         "$(field "$BARE" tier)" "$(field "$PLAIN" tier)"

expect() {  # expect <config name> <tier> <what>
  local result
  result=$(run cpuperf.html --proteus-config="$WORK/cp-$1.json")
  echo "$1: $result"
  check "$3" "$(field "$result" tier)" "$2"
}
expect 1    1 "one core: 1"
expect 2    2 "two cores: 2"
expect 4    2 "four cores: 2"
expect 6    3 "six cores: 3"
expect 8    3 "eight cores: 3"
expect 10   3 "ten cores: 3"
expect 12   4 "twelve cores: 4"
expect 24   4 "twenty-four cores: 4"
expect mac8 4 "an Apple processor of eight cores: 4"
expect mac4 2 "an Apple processor of four cores: 2"
