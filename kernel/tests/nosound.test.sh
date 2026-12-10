# Patch 0051: the speakers a profile names where the machine has none, and the keys of
# a US keyboard on Windows for a profile that claims Windows.
# Sourced by server-test.sh / win-test.sh, which provide run/field/check/differ and $WORK.

SPEAKERS='"mediaDevices": {"audioInput": [{"label": "Microphone"}], "videoInput": [], "audioOutput": [{"label": "Speakers"}]}'
echo '{"seed": "1"}' > "$WORK/ns-bare.json"
echo "{\"seed\": \"1\", \"platform\": \"Win32\", $SPEAKERS}" > "$WORK/ns-windows.json"
echo "{\"seed\": \"1\", \"platform\": \"Linux x86_64\", $SPEAKERS}" > "$WORK/ns-linux.json"
echo '{"seed": "1", "platform": "Win32", "mediaDevices": {"audioInput": [], "videoInput": [], "audioOutput": []}}' > "$WORK/ns-silent.json"

PLAIN=$(run nosound.html)
BARE=$(run nosound.html --proteus-config="$WORK/ns-bare.json")
WINDOWS=$(run nosound.html --proteus-config="$WORK/ns-windows.json")
LINUX=$(run nosound.html --proteus-config="$WORK/ns-linux.json")
SILENT=$(run nosound.html --proteus-config="$WORK/ns-silent.json")
echo "plain:   $PLAIN"
echo "bare:    $BARE"
echo "windows: $WINDOWS"
echo "linux:   $LINUX"
echo "silent:  $SILENT"

HERE=$(field "$PLAIN" rate)
check  "a profile without these settings changes nothing: rate"   "$(field "$BARE" rate)" "$HERE"
check  "a profile without these settings changes nothing: keys"   "$(field "$BARE" keys)" "$(field "$PLAIN" keys)"
check  "a profile without these settings changes nothing: yen"    "$(field "$BARE" yen)" "$(field "$PLAIN" yen)"

check  "a profile with speakers has a context"                    "$(field "$WINDOWS" channels)" "2"
check  "a profile with speakers: ten milliseconds"                "$(field "$WINDOWS" latency)" "10"
check  "a profile without speakers reads what the machine gives"  "$(field "$SILENT" rate)" "$HERE"
if [ "$HERE" = "44100" ]; then
  # This machine has no sound output: the control is the case the patch is for.
  check  "no sound here: a profile with speakers reads 48,000"    "$(field "$WINDOWS" rate)" "48000"
  check  "no sound here: so does a Linux profile with speakers"   "$(field "$LINUX" rate)" "48000"
else
  # A machine with sound keeps what its own output gives.
  check  "sound here: a profile with speakers reads the machine's" "$(field "$WINDOWS" rate)" "$HERE"
fi

if [ "$(uname -s)" = "Linux" ]; then
  check  "control: the built-in layout has a yen key"             "$(field "$PLAIN" yen)" "Ua5"
  check  "control: and 49 keys"                                   "$(field "$PLAIN" keys)" "49"
  check  "a Linux profile keeps the machine's keys"               "$(field "$LINUX" keys)" "$(field "$PLAIN" keys)"
  check  "a Linux profile keeps the key beside Shift"             "$(field "$LINUX" beside)" "$(field "$PLAIN" beside)"
fi
check  "a Windows profile has 48 keys"                            "$(field "$WINDOWS" keys)" "48"
check  "a Windows profile has no yen key"                         "$(field "$WINDOWS" yen)" "absent"
check  "a Windows profile: a backslash beside the left Shift"     "$(field "$WINDOWS" beside)" "U5c"
check  "a Windows profile: the letters are as they were"          "$(field "$WINDOWS" a)" "a"

# Patch 0111: on a Mac's US keyboard the key beside the left Shift types the section
# sign, where Windows' types a backslash; the other 47 keys agree.
echo "{\"seed\": \"1\", \"platform\": \"MacIntel\", \"uaData\": {\"platform\": \"macOS\"}, $SPEAKERS}" > "$WORK/ns-mac.json"
MAC=$(run nosound.html --proteus-config="$WORK/ns-mac.json")
echo "mac:     $MAC"
if [ "$(field "$WINDOWS" beside)" = "U5c" ] && [ "$(field "$WINDOWS" a)" = "a" ]; then
  check  "a Mac profile: the section sign beside the left Shift"  "$(field "$MAC" beside)" "Ua7"
  check  "a Mac profile: 48 keys, as on Windows"                  "$(field "$MAC" keys)" "$(field "$WINDOWS" keys)"
  check  "a Mac profile: the letters are as they were"            "$(field "$MAC" a)" "a"
fi
