"""Applies the in-place edit of patch 0072 to a Chromium checkout: two fixes to patches
0070 and 0071, found by their tests on Windows.

The fingerprint reads of patch 0070 were written by a "best effort" task. The browser
holds such tasks back until it thinks startup is over, and longer when it is busy, so a
browser closed soon after a page had read the fingerprint could keep nothing. The write
is now an ordinary task, and the browser waits for it when it closes.

The relayed UDP of patch 0071 was sent from a socket bound to the address WebRTC asked
for. Under the "default public interface only" policy that is the wildcard address,
which may send to 127.0.0.1; but a socket bound to one interface's address may not on
Windows (WSAEADDRNOTAVAIL), though it may on Linux. With a relay, the socket is now
bound to 127.0.0.1 itself (it sends to nothing else), whatever WebRTC asked for, and
WebRTC is told of the address it asked for, with the port that was bound: what WebRTC
sees is as before. (On Windows the sandboxed network service may not send UDP to
127.0.0.1 at all; the manager starts a relayed profile there without that sandbox.)
usage: 0072_reads_and_relay_on_windows.py <chromium-src-dir>"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
TRACKER = "components/page_load_metrics/browser/page_load_tracker.cc"
UDP = "services/network/p2p/socket_udp.cc"


def edit(rel, old, new):
    path = SRC / rel
    text = path.read_text(encoding="utf-8")
    if new in text:
        print("already applied:", rel)
        return
    if text.count(old) != 1:
        sys.exit("anchor not found exactly once in %s: %r" % (rel, old))
    path.write_text(text.replace(old, new), encoding="utf-8", newline="\n")
    print("edited:", rel)


edit(
    TRACKER,
    "          {base::MayBlock(), base::TaskPriority::BEST_EFFORT,\n"
    "           base::TaskShutdownBehavior::CONTINUE_ON_SHUTDOWN}));\n",
    "          // Proteus: see patch 0072. Not best effort, which waits for startup.\n"
    "          {base::MayBlock(), base::TaskPriority::USER_VISIBLE,\n"
    "           base::TaskShutdownBehavior::BLOCK_SHUTDOWN}));\n",
)

edit(
    UDP,
    "  socket_ = socket_factory_.Run(net_log());\n"
    "\n"
    "  int result = -1;\n"
    "  if (min_port == 0) {\n"
    "    result = socket_->Listen(local_address);\n"
    "  } else if (local_address.port() == 0) {\n"
    "    for (unsigned port = min_port; port <= max_port && result < 0; ++port) {\n"
    "      result = socket_->Listen(net::IPEndPoint(local_address.address(), port));\n",
    "  socket_ = socket_factory_.Run(net_log());\n"
    "\n"
    "  // Proteus: see patch 0072. With a relay the socket sends only to the relay, on\n"
    "  // 127.0.0.1, which Windows lets a socket do only when it is bound there too.\n"
    "  const bool proteus_relay =\n"
    "      ProteusRelayPort() != 0 && local_address.address().IsIPv4();\n"
    "  const net::IPEndPoint bind_address =\n"
    "      proteus_relay\n"
    "          ? net::IPEndPoint(net::IPAddress::IPv4Localhost(), local_address.port())\n"
    "          : local_address;\n"
    "\n"
    "  int result = -1;\n"
    "  if (min_port == 0) {\n"
    "    result = socket_->Listen(bind_address);\n"
    "  } else if (local_address.port() == 0) {\n"
    "    for (unsigned port = min_port; port <= max_port && result < 0; ++port) {\n"
    "      result = socket_->Listen(net::IPEndPoint(bind_address.address(), port));\n",
)

edit(
    UDP,
    "  } else if (local_address.port() >= min_port &&\n"
    "             local_address.port() <= max_port) {\n"
    "    result = socket_->Listen(local_address);\n"
    "  }\n",
    "  } else if (local_address.port() >= min_port &&\n"
    "             local_address.port() <= max_port) {\n"
    "    result = socket_->Listen(bind_address);\n"
    "  }\n",
)

edit(
    UDP,
    "  proteus_relay_reachable_ = ProteusRelayPort() != 0 && address.address().IsIPv4();\n",
    "  proteus_relay_reachable_ = proteus_relay;\n"
    "  if (proteus_relay) {\n"
    "    // WebRTC is told of the address it asked for, with the port bound here.\n"
    "    address = net::IPEndPoint(local_address.address(), address.port());\n"
    "  }\n",
)
