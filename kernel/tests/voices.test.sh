# Patch 0012: speech synthesis voices and WebGPU adapter info.
# Sourced by server-test.sh, which provides run/field/check/differ/show and $WORK.

cat > "$WORK/voices.json" <<'EOF'
{
  "seed": "1",
  "voices": [
    {"name": "Microsoft David - English (United States)", "lang": "en-US", "local": true, "default": true},
    {"name": "Microsoft Zira - English (United States)", "lang": "en-US", "local": true, "uri": "com.example.voice.Zira"},
    {"name": "Google Deutsch", "lang": "de-DE", "local": false}
  ],
  "webgpu": {"vendor": "intel", "architecture": "gen-12lp"}
}
EOF
echo '{"seed": "1"}' > "$WORK/bare.json"

VT_FLAGS=""   # The voice list and GPU adapter need real time to arrive.

decode() { python3 -c 'import sys, urllib.parse; print(urllib.parse.unquote(sys.argv[1]))' "$1"; }

PLAIN=$(run voices.html)
BARE=$(run voices.html --proteus-config="$WORK/bare.json")
PROF=$(run voices.html --proteus-config="$WORK/voices.json")
echo "plain   voices: $(field "$PLAIN" voices)  $(decode "$(field "$PLAIN" voiceNames)")"
echo "profile voices: $(field "$PROF" voices)  $(decode "$(field "$PROF" voiceNames)")"
echo "profile detail: $(decode "$(field "$PROF" voiceDetail)")"

check  "profile without these settings changes the voice count nothing" "$(field "$BARE" voices)" "$(field "$PLAIN" voices)"
differ "control: the machine's own voices are not the profile's"         "$(decode "$(field "$PLAIN" voiceNames)")" \
       "Microsoft David - English (United States)|Microsoft Zira - English (United States)|Google Deutsch*"

check  "the profile's three voices are reported"   "$(field "$PROF" voices)" "3"
check  "names, in order, with remote voices marked" "$(decode "$(field "$PROF" voiceNames)")" \
       "Microsoft David - English (United States)|Microsoft Zira - English (United States)|Google Deutsch*"
check  "language, local, default and URI of each voice; a URI of its own when the profile gives one" "$(decode "$(field "$PROF" voiceDetail)")" \
       "Microsoft David - English (United States)~en-US~true~true~Microsoft David - English (United States)|Microsoft Zira - English (United States)~en-US~true~false~com.example.voice.Zira|Google Deutsch~de-DE~false~false~Google Deutsch"
# Patch 0030: as in Chrome, the first question is answered with nothing and the voices
# come with one event a little later.
check  "the first question gets an empty list"         "$(field "$PROF" voicesAtOnce)"   "0"
check  "the voices are announced once"                 "$(field "$PROF" voiceEvents)"    "1"
check  "and some milliseconds after the question"      "$(field "$PROF" voiceEventLate)" "true"

# Addresses by shape, for a browser whose addresses are not the names (Safari's).
cat > "$WORK/shapes.json" <<'EOF'
{
  "seed": "1",
  "voiceUris": ["com.example.compact.%l.%n", "com.example.voice.%n"],
  "voices": [
    {"name": "Bad News", "lang": "en-US", "default": true},
    {"name": "Wobble", "lang": "en-US", "uri": "#1:Deranged"},
    {"name": "Albert", "lang": "en-GB", "uri": "#1"},
    {"name": "Odd", "lang": "fr-FR", "uri": "#7"}
  ]
}
EOF
SHAPED=$(run voices.html --proteus-config="$WORK/shapes.json")
check  "no address written: the first shape, with the language and the name without spaces; a shape by number, with another name in it; a number that is no shape leaves the name" \
       "$(decode "$(field "$SHAPED" voiceDetail)")" \
       "Bad News~en-US~true~true~com.example.compact.en-US.BadNews|Wobble~en-US~true~false~com.example.voice.Deranged|Albert~en-GB~true~false~com.example.voice.Albert|Odd~fr-FR~true~false~Odd"

# Patch 0048: the processor decodes video here, and a browser says so; a profile that
# names a card says what that card would.
check "control: this machine does not decode VP9 power-efficiently" "$(field "$PLAIN" vp9)" "true/false"
check "a profile that names a card decodes VP9 power-efficiently" "$(field "$PROF" vp9)" "true/true"

# WebGPU needs a GPU adapter. The build server has no GPU, so try a software one;
# if the unmodified browser cannot get an adapter either, this part cannot be
# checked here and is reported as skipped rather than passed.
GPU_FLAGS="--enable-unsafe-webgpu --use-webgpu-adapter=swiftshader --use-angle=swiftshader --enable-unsafe-swiftshader --enable-features=Vulkan"
GPLAIN=$(run voices.html)
GPROF=$(run voices.html --proteus-config="$WORK/voices.json")
# A phone's card (patch 0090, checked below).
echo '{"seed": "1", "webgpu": {"vendor": "qualcomm", "architecture": "adreno-8xx"},
       "webgpuLimits": {"maxInterStageShaderVariables": 3, "maxTextureDimension2D": 999999999}}' > "$WORK/adreno.json"
GADRENO=$(run voices.html --proteus-config="$WORK/adreno.json")
# Patch 0104: a phone's card lists only its own features and asks the larger alignment,
# and an iPhone's names its card as Safari does.
echo '{"seed": "1", "webgpu": {"vendor": "qualcomm", "architecture": "adreno-8xx"},
       "webgpuFeatures": ["depth-clip-control", "texture-compression-etc2"],
       "webgpuLimits": {"minStorageBufferOffsetAlignment": 4096}}' > "$WORK/adrenofeat.json"
GFEAT=$(run voices.html --proteus-config="$WORK/adrenofeat.json")
echo '{"seed": "1", "mobile": {"viewWidth": 440, "viewHeight": 956, "deviceScaleFactor": 3, "maxTouchPoints": 5},
       "userAgent": "Mozilla/5.0 (iPhone; CPU iPhone OS 26_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.2 Mobile/15E148 Safari/604.1",
       "webgpu": {"vendor": "apple", "architecture": "apple"}}' > "$WORK/iphonegpu.json"
GIPH=$(run voices.html --proteus-config="$WORK/iphonegpu.json")
GPU_FLAGS="--disable-gpu"
echo "plain   webgpu: $(decode "$(field "$GPLAIN" webgpu)")"
echo "profile webgpu: $(decode "$(field "$GPROF" webgpu)")"
case "$(decode "$(field "$GPLAIN" webgpu)")" in
  *'|'*)
    differ "control: the real adapter is not the profile's" "$(decode "$(field "$GPLAIN" webgpu)")" "intel|gen-12lp||"
    case "$(decode "$(field "$GPROF" webgpu)")" in
      'intel|gen-12lp|'*) echo "ok   WebGPU vendor and architecture come from the profile" ;;
      *) echo "FAIL WebGPU adapter info ($(decode "$(field "$GPROF" webgpu)"))"; FAIL=1 ;;
    esac
    # Patch 0044: the software adapter this machine has says what it is, and the
    # adapter of a profile that names a card does not.
    check "control: this machine's adapter is a software one" "$(field "$GPLAIN" webgpuFallback)" "true"
    check "a profile's adapter does not call itself a fallback" "$(field "$GPROF" webgpuFallback)" "false"
    # Patch 0045: a software adapter's subgroups are small ones; a profile that names
    # a card states the sizes of that vendor's cards.
    differ "control: this machine's adapter states its own subgroup sizes" "$(field "$GPLAIN" webgpuSubgroups)" "8-32"
    check "a profile's adapter states its vendor's subgroup sizes" "$(field "$GPROF" webgpuSubgroups)" "8-32"
    # Patch 0090: a phone's card. Its limits lower the machine's, and never raise them;
    # its subgroups are the Adreno's.
    REAL_TEX=$(field "$GPLAIN" webgpuLimits | cut -d- -f2)
    check "a phone's card states the smaller limit, not a larger one" "$(field "$GADRENO" webgpuLimits)" "3-$REAL_TEX"
    check "an Adreno's subgroups are of 64" "$(field "$GADRENO" webgpuSubgroups)" "64-64"
    echo "phone card's features: $(field "$GFEAT" webgpuFeatures)"
    differ "control: the machine lists features the phone's card does not" "$(field "$GPLAIN" webgpuFeatures)" "$(field "$GFEAT" webgpuFeatures)"
    case "$(field "$GFEAT" webgpuFeatures)" in
      empty|depth-clip-control|depth-clip-control,texture-compression-etc2|texture-compression-etc2) echo "ok   a phone's card lists only the features it was read to have" ;;
      *) echo "FAIL a phone's card's features ($(field "$GFEAT" webgpuFeatures))"; FAIL=1 ;;
    esac
    check "a phone's card asks the larger storage alignment" "$(field "$GFEAT" webgpuMinAlign)" "4096"
    check "an iPhone's card is named as Safari names it" "$(decode "$(field "$GIPH" webgpu)")" "apple|apple|apple|apple"
    ;;
  *) echo "SKIP WebGPU adapter info: no adapter available on this machine ($(decode "$(field "$GPLAIN" webgpu)"))" ;;
esac

# Patch 0057: started as the manager starts a profile on a machine without a card
# (no unsafe WebGPU, no adapter named), a Linux browser has no adapter, and a profile
# that names a card has one. Windows has patch 0045 for this.
case "$(uname -s)" in
  Linux)
    GPU_FLAGS="--enable-unsafe-swiftshader"
    NPLAIN=$(run voices.html)
    NPROF=$(run voices.html --proteus-config="$WORK/voices.json")
    GPU_FLAGS="--disable-gpu"
    echo "as started by the manager, plain   webgpu: $(decode "$(field "$NPLAIN" webgpu)")"
    echo "as started by the manager, profile webgpu: $(decode "$(field "$NPROF" webgpu)")"
    case "$(decode "$(field "$NPLAIN" webgpu)")" in
      *'|'*) echo "SKIP the adapter of a machine without a card: this machine has one" ;;
      *)
        case "$(decode "$(field "$NPROF" webgpu)")" in
          'intel|gen-12lp|'*) echo "ok   a profile that names a card has an adapter on a machine without one" ;;
          *) echo "FAIL no adapter for a profile that names a card ($(decode "$(field "$NPROF" webgpu)"))"; FAIL=1 ;;
        esac
        check "and it does not call itself a fallback" "$(field "$NPROF" webgpuFallback)" "false"
        # Patch 0058: it lists no feature of a phone's card, and a profile of another
        # system is told the canvas format that system's Chrome prefers.
        check "and it lists no texture compression of a phone's card" "$(field "$NPROF" webgpuPhone)" "0"
        check "control: without a claimed system the format is Linux's" "$(field "$NPROF" webgpuFormat)" "rgba8unorm"
        echo '{"seed": "1", "uaData": {"platform": "Windows"}, "webgpu": {"vendor": "intel", "architecture": "gen-12lp"}}' > "$WORK/wincard.json"
        echo '{"seed": "1", "uaData": {"platform": "macOS"}, "webgpu": {"vendor": "apple", "architecture": "metal-3"}}' > "$WORK/maccard.json"
        GPU_FLAGS="--enable-unsafe-swiftshader"
        NWIN=$(run voices.html --proteus-config="$WORK/wincard.json")
        NMAC=$(run voices.html --proteus-config="$WORK/maccard.json")
        GPU_FLAGS="--disable-gpu"
        check "a Windows profile is told bgra8unorm" "$(field "$NWIN" webgpuFormat)" "bgra8unorm"
        check "a Mac profile is told bgra8unorm" "$(field "$NMAC" webgpuFormat)" "bgra8unorm"
        differ "an Apple card keeps the texture compression it has" "$(field "$NMAC" webgpuPhone)" "0"
        ;;
    esac
    ;;
esac
