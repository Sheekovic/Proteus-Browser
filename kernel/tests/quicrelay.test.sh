# Patch 0073: with a UDP relay port for QUIC in the config, a profile behind a SOCKS5
# proxy uses HTTP/3 where a site offers it, through the relay (the manager's, in front
# of the proxy), naming the site by its name for the proxy to find; no QUIC datagram
# leaves directly, and without the port none is sent at all.
# Sourced by server-test.sh / win-test.sh, which provide check/differ, $WORK, $GPU_FLAGS
# and $STAGE.
#
# The site (h3origin.py) is reached through a SOCKS5 proxy of the test's own by the
# name quic.test, and says it speaks HTTP/3 on its port. A UDP counter listens on that
# port where the stand-in relay finds quic.test: every datagram it gets must have come
# through the relay. No HTTP/3 server answers there, so the browser goes on over TCP,
# as Chrome does where QUIC is blocked.

# The relay sends on from 127.0.0.1, but Windows sends from there only to 127.0.0.1,
# and its sandboxed network service may not send UDP to 127.0.0.1 at all: the manager
# starts a relayed profile there without that one sandbox (kernelConfig.ts).
OUT_IP=127.0.0.1
RELAY_FLAGS=""
# win-test.sh names its kernel; server-test.sh's runs as root, without the sandbox.
BIN=${KERNEL:-./out/Linux/chrome}
[ -z "${KERNEL:-}" ] && RELAY_FLAGS="--no-sandbox"
case "$(uname -s)" in
  MINGW*|MSYS*|CYGWIN*)
    OUT_IP=$(python3 -c "import socket; s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.connect(('192.0.2.1', 9)); print(s.getsockname()[0])")
    RELAY_FLAGS="--disable-features=NetworkServiceSandbox" ;;
esac
SITE_PORT=8799
SOCKS_PORT=1089
RELAY_PORT=3483

MSYS2_ARG_CONV_EXCL='*' openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -days 2 \
  -keyout "$WORK/quic.key" -out "$WORK/quic.crt" -subj "/CN=quic.test" \
  -addext "subjectAltName=DNS:quic.test" > /dev/null 2>&1
# The certificate is taken as a valid one (an error would keep its Alt-Svc unused).
SPKI=$(openssl x509 -in "$WORK/quic.crt" -pubkey -noout | openssl pkey -pubin -outform der |
  openssl dgst -sha256 -binary | openssl base64 -A)

python3 "$STAGE/tests/h3origin.py" "$WORK/quic.crt" "$WORK/quic.key" $SITE_PORT $SOCKS_PORT "$WORK/quic-hits" &
SITE_PID=$!
python3 "$STAGE/tests/stun.py" "$OUT_IP" $SITE_PORT "$WORK/quic-udp" &
UDP_PID=$!
python3 "$STAGE/tests/udprelay.py" $RELAY_PORT "$WORK/quic-relayed" "$OUT_IP" &
RELAY_PID=$!
sleep 1

echo "{\"seed\": \"1\", \"quicUdpRelayPort\": $RELAY_PORT}" > "$WORK/quic-relayed.json"
echo '{"seed": "1"}' > "$WORK/quic-plain.json"
visit() {  # visit <config> [chrome flags...]: the site stays open 15 seconds
  N=$((N + 1))
  local config=$1; shift
  timeout 15 "$BIN" --headless=new $GPU_FLAGS --user-data-dir="$(mktemp -d "$WORK/profile-XXXXXX")" \
    --proteus-config="$config" --proxy-server="socks5://127.0.0.1:$SOCKS_PORT" \
    --ignore-certificate-errors-spki-list="$SPKI" "$@" \
    "https://quic.test:$SITE_PORT/" > /dev/null 2>&1
}

H0=$(cat "$WORK/quic-hits"); U0=$(cat "$WORK/quic-udp"); R0=$(cat "$WORK/quic-relayed")
visit "$WORK/quic-relayed.json" $RELAY_FLAGS
H1=$(cat "$WORK/quic-hits"); U1=$(cat "$WORK/quic-udp"); R1=$(cat "$WORK/quic-relayed")
NAMES=$(cat "$WORK/quic-relayed.names")
visit "$WORK/quic-plain.json" $RELAY_FLAGS
H2=$(cat "$WORK/quic-hits"); U2=$(cat "$WORK/quic-udp"); R2=$(cat "$WORK/quic-relayed")
kill $SITE_PID $UDP_PID $RELAY_PID 2>/dev/null

echo "through the relay: requests $((H1 - H0)), QUIC datagrams relayed $((R1 - R0)), arrived $((U1 - U0)), names: $(echo $NAMES)"
echo "without it: requests $((H2 - H1)), relayed $((R2 - R1)), arrived $((U2 - U1))"

differ "the site was loaded through the proxy"            "$((H1 - H0))" "0"
differ "HTTP/3 was tried through the relay"               "$((R1 - R0))" "0"
check  "every QUIC datagram came through the relay"       "$((U1 - U0))" "$((R1 - R0))"
check  "the proxy was given the site's name"              "$(echo "$NAMES" | grep -cx "quic.test:$SITE_PORT")" "1"
differ "control: the site loads without the relay too"    "$((H2 - H1))" "0"
check  "control: without the relay no QUIC leaves at all" "$((U2 - U1)) $((R2 - R1))" "0 0"
