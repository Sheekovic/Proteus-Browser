# Patch 0071: with a UDP relay port in the config, a "proxyOnly" profile's WebRTC UDP
# goes through the relay (the manager's, in front of a SOCKS5 proxy) and nowhere else.
# Sourced by server-test.sh / win-test.sh, which provide run/field/check/differ/show and $WORK.
#
# A STUN server on a local, non-loopback address counts every packet it receives; a
# stand-in relay on 127.0.0.1 passes datagrams on from 127.0.0.1, as a proxy passes
# them on from its own address, and counts them. Every STUN packet must have come
# through the relay, and the public candidate must carry the relay's address.

VT_FLAGS=""   # ICE gathering needs real time.

STUN_IP=$(ip -4 -o addr show docker0 2>/dev/null | awk '{print $4}' | cut -d/ -f1)
[ -z "$STUN_IP" ] && STUN_IP=$(hostname -I 2>/dev/null | awk '{print $1}')
[ -z "$STUN_IP" ] && STUN_IP=$(python3 -c "import socket; s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.connect(('192.0.2.1', 9)); print(s.getsockname()[0])")
STUN_PORT=3481
RELAY_PORT=3482
# The relay sends on from 127.0.0.1, but Windows sends from there only to 127.0.0.1.
# And Windows' sandboxed network service may not send UDP to 127.0.0.1 at all: the
# manager starts a relayed profile there without that one sandbox (kernelConfig.ts).
OUT_IP=127.0.0.1
RELAY_FLAGS=""
case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) OUT_IP=$STUN_IP; RELAY_FLAGS="--disable-features=NetworkServiceSandbox" ;; esac
python3 "$STAGE/tests/stun.py" "$STUN_IP" $STUN_PORT "$WORK/relay-stun-count" &
STUN_PID=$!
python3 "$STAGE/tests/udprelay.py" $RELAY_PORT "$WORK/relay-count" $OUT_IP &
RELAY_PID=$!
sleep 1

echo "{\"seed\": \"1111111111111111111\", \"webRtcPolicy\": \"proxyOnly\", \"webRtcUdpRelayPort\": $RELAY_PORT}" > "$WORK/relayed.json"
echo "{\"seed\": \"1111111111111111111\", \"webRtcPolicy\": \"proxyOnly\"}" > "$WORK/norelay.json"
PAGE="webrtc.html?stun=$STUN_IP:$STUN_PORT&expect=$OUT_IP"

S0=$(cat "$WORK/relay-stun-count"); R0=$(cat "$WORK/relay-count")
RELAYED=$(run "$PAGE" --proteus-config="$WORK/relayed.json" $RELAY_FLAGS)
S1=$(cat "$WORK/relay-stun-count"); R1=$(cat "$WORK/relay-count")
NORELAY=$(run "$PAGE" --proteus-config="$WORK/norelay.json")
S2=$(cat "$WORK/relay-stun-count")
kill $STUN_PID $RELAY_PID 2>/dev/null

show "through the relay (STUN packets: $((S1 - S0)), relayed: $((R1 - R0)))" "$RELAYED"
show "without a relay (STUN packets: $((S2 - S1)))" "$NORELAY"

differ "the relay carried WebRTC's datagrams"            "$((R1 - R0))" "0"
check  "every STUN packet came through the relay"        "$((S1 - S0))" "$((R1 - R0))"
check  "the public candidate is the relay's address"     "$(field "$RELAYED" srflxIsExpected)" "true"
check  "no local address is shown"                       "$(field "$RELAYED" sdpIpLiterals)" "$(field "$RELAYED" types | grep -o 'srflx:[0-9]*' | cut -d: -f2)"
check  "control: without a relay no UDP leaves at all"   "$((S2 - S1))" "0"
