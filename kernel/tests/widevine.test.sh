# Patch 0054: the Widevine module's first message, as Google Chrome's on Windows.
# Sourced by win-test.sh, which provides run/field/check and $KERNEL.
# The module is Google's and is not part of the kernel: the manager copies it from a
# Chrome or Edge on the machine into a folder WidevineCdm beside the kernel. Without
# that folder there is nothing to read, and the test says so.

# Windows only: on the Linux build server there is nothing to read.
case "$(uname -s)" in
  MINGW*|MSYS*) ;;
  *) echo "skip: a test of the Windows kernel"; return 0 ;;
esac

# The module does its work in real time, in a process of its own.
VT_FLAGS=""
if [ ! -d "$(dirname "$KERNEL")/WidevineCdm" ]; then
  echo "skip the Widevine message: no WidevineCdm folder beside the kernel"
else
  WV=$(run widevine.html)
  echo "widevine: $WV"
  check "the key system answers"                              "$(field "$WV" has)" "true"
  check "the first message is a licence request"              "$(field "$WV" type)" "license-request"
  # 08 04: a request for the service's certificate, which is all Chrome writes first.
  check "it is two bytes long"                                "$(field "$WV" length)" "2"
  check "and asks for the service's certificate"              "$(field "$WV" head)" "8.4"
  check "the client is not described where a page can read it" "$(field "$WV" names)" "false"
fi
