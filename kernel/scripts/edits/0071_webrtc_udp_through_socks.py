"""Applies the in-place edit of patch 0071 to a Chromium checkout: WebRTC's UDP goes
through the profile's SOCKS5 proxy.

A SOCKS5 proxy relays UDP too (RFC 1928, UDP ASSOCIATE), but Chromium's proxy code
speaks only CONNECT, so a profile behind a proxy had no UDP at all: WebRTC was held to
the "proxied only" policy, found no candidates, and patch 0011 had to make some up.
Calls could not connect, and a page that compared the made-up address with a real
STUN answer could see through it.

The manager now holds the UDP association with the proxy and listens on a port of
127.0.0.1 (the config's webRtcUdpRelayPort). With that port set:
  - a profile asking for "proxyOnly" gets the "default public interface only" policy,
    so WebRTC makes UDP sockets on the default interface alone (local addresses stay
    hidden behind mDNS names, as in Google Chrome);
  - every datagram such a socket sends goes to the relay port instead, with the
    SOCKS5 UDP header (RSV, FRAG 0, the address and port it is for) in front, and the
    relay passes it to the proxy;
  - only datagrams from the relay port are taken in; their header names the sender,
    which WebRTC is told, and is taken off.
STUN therefore answers with the proxy's address, the real way, and calls connect
through it. A socket that is not IPv4 cannot reach the relay: what it would send is
dropped, never sent directly. The made-up candidates of patch 0011 are left for a
proxy without UDP (an HTTP proxy, or a SOCKS5 one that refuses to associate), where
the manager sets no port.
usage: 0071_webrtc_udp_through_socks.py <chromium-src-dir>"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
PREFS = "chrome/browser/renderer_preferences_util.cc"
UDP = "services/network/p2p/socket_udp.cc"
UDP_H = "services/network/p2p/socket_udp.h"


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


# The policy: with a relay, UDP on the default interface (sent through the relay).
edit(
    PREFS,
    "  if (base::proteus::GetConfig().webrtc_proxy_only) {\n"
    "    prefs->webrtc_ip_handling_policy = blink::ToWebRTCIPHandlingPolicy(\n"
    "        blink::kWebRTCIPHandlingDisableNonProxiedUdp);\n"
    "  }\n",
    "  if (base::proteus::GetConfig().webrtc_proxy_only) {\n"
    "    // Proteus: see patch 0071. With the manager's relay, UDP goes through the\n"
    "    // proxy, and WebRTC may use the default interface's.\n"
    "    prefs->webrtc_ip_handling_policy = blink::ToWebRTCIPHandlingPolicy(\n"
    "        base::proteus::GetConfig().webrtc_udp_relay_port != 0\n"
    "            ? blink::kWebRTCIPHandlingDefaultPublicInterfaceOnly\n"
    "            : blink::kWebRTCIPHandlingDisableNonProxiedUdp);\n"
    "  }\n",
)

edit(
    UDP_H,
    "  net::IPEndPoint recv_address_;\n",
    "  net::IPEndPoint recv_address_;\n"
    "  // Proteus: see patch 0071. Whether this socket can reach the manager's relay\n"
    "  // (an IPv4 socket); set by Init when a relay is configured.\n"
    "  bool proteus_relay_reachable_ = false;\n",
)

edit(
    UDP,
    '#include "base/metrics/histogram_macros.h"\n',
    '#include "base/metrics/histogram_macros.h"\n'
    '#include "base/proteus/proteus_config.h"\n'
    '#include "net/base/ip_address.h"\n',
)

edit(
    UDP,
    "void P2PSocketUdp::Init(\n",
    "// Proteus: see patch 0071. Datagrams through the manager's relay, wrapped as\n"
    "// SOCKS5 wraps UDP: RSV (2 bytes, 0), FRAG (0), ATYP, the address, the port.\n"
    "namespace {\n"
    "\n"
    "uint16_t ProteusRelayPort() {\n"
    "  return static_cast<uint16_t>(\n"
    "      base::proteus::GetConfig().webrtc_udp_relay_port);\n"
    "}\n"
    "\n"
    "net::IPEndPoint ProteusRelay() {\n"
    "  return net::IPEndPoint(net::IPAddress::IPv4Localhost(), ProteusRelayPort());\n"
    "}\n"
    "\n"
    "// The header for |to| followed by |size| bytes of |data|.\n"
    "scoped_refptr<net::IOBufferWithSize> ProteusWrap(const net::IPEndPoint& to,\n"
    "                                                 const net::IOBuffer& data,\n"
    "                                                 size_t size) {\n"
    "  const net::IPAddressBytes& address = to.address().bytes();\n"
    "  const size_t header = 4 + address.size() + 2;\n"
    "  auto wrapped = base::MakeRefCounted<net::IOBufferWithSize>(header + size);\n"
    "  uint8_t* out = reinterpret_cast<uint8_t*>(wrapped->data());\n"
    "  out[0] = 0;\n"
    "  out[1] = 0;\n"
    "  out[2] = 0;\n"
    "  out[3] = to.address().IsIPv4() ? 1 : 4;\n"
    "  memcpy(out + 4, address.data(), address.size());\n"
    "  out[4 + address.size()] = static_cast<uint8_t>(to.port() >> 8);\n"
    "  out[5 + address.size()] = static_cast<uint8_t>(to.port() & 0xFF);\n"
    "  memcpy(out + header, data.data(), size);\n"
    "  return wrapped;\n"
    "}\n"
    "\n"
    "// The length of the header at the start of |data|, with the sender it names in\n"
    "// |from|; 0 for what is not a whole, unfragmented datagram from an address.\n"
    "size_t ProteusUnwrap(base::span<const uint8_t> data, net::IPEndPoint* from) {\n"
    "  if (data.size() < 4 || data[0] != 0 || data[1] != 0 || data[2] != 0) {\n"
    "    return 0;\n"
    "  }\n"
    "  const size_t length = data[3] == 1 ? 4 : data[3] == 4 ? 16 : 0;\n"
    "  if (length == 0 || data.size() < 4 + length + 2) {\n"
    "    return 0;\n"
    "  }\n"
    "  const net::IPAddress address(data.subspan(4u, length));\n"
    "  const uint16_t port =\n"
    "      static_cast<uint16_t>((data[4 + length] << 8) | data[5 + length]);\n"
    "  *from = net::IPEndPoint(address, port);\n"
    "  return 4 + length + 2;\n"
    "}\n"
    "\n"
    "}  // namespace\n"
    "\n"
    "void P2PSocketUdp::Init(\n",
)

edit(
    UDP,
    "  VLOG(1) << \"Local address: \" << address.ToString();\n",
    "  VLOG(1) << \"Local address: \" << address.ToString();\n"
    "  proteus_relay_reachable_ = ProteusRelayPort() != 0 && address.address().IsIPv4();\n",
)

edit(
    UDP,
    "bool P2PSocketUdp::HandleReadResult(int result) {\n"
    "  if (result > 0) {\n",
    "bool P2PSocketUdp::HandleReadResult(int result) {\n"
    "  if (result > 0 && ProteusRelayPort() != 0) {\n"
    "    // Proteus: see patch 0071. Only the relay is listened to; the header names\n"
    "    // the sender, and is taken off.\n"
    "    net::IPEndPoint from;\n"
    "    const size_t header =\n"
    "        recv_address_ == ProteusRelay()\n"
    "            ? ProteusUnwrap(recv_buffer_->first(static_cast<size_t>(result)),\n"
    "                            &from)\n"
    "            : 0;\n"
    "    if (header == 0 || header >= static_cast<size_t>(result)) {\n"
    "      return true;\n"
    "    }\n"
    "    memmove(recv_buffer_->data(), recv_buffer_->data() + header,\n"
    "            static_cast<size_t>(result) - header);\n"
    "    result -= static_cast<int>(header);\n"
    "    recv_address_ = from;\n"
    "  }\n"
    "  if (result > 0) {\n",
)

edit(
    UDP,
    "  // TODO(crbug.com/40489281): Pass traffic annotation after\n"
    "  // DatagramSocketServer is updated.\n"
    "  int result = socket_->SendTo(packet.data.get(), packet.size, packet.to,\n"
    "                               base::BindOnce(callback_binding));\n"
    "\n"
    "  // sendto() may return an error, e.g. if we've received an ICMP Destination\n"
    "  // Unreachable message. When this happens try sending the same packet again,\n"
    "  // and just drop it if it fails again.\n"
    "  if (IsTransientError(result)) {\n"
    "    result = socket_->SendTo(packet.data.get(), packet.size, packet.to,\n"
    "                             std::move(callback_binding));\n"
    "  }\n",
    "  // Proteus: see patch 0071. With a relay, a datagram goes to it, wrapped, or,\n"
    "  // where the relay cannot be reached, nowhere: never directly.\n"
    "  scoped_refptr<net::IOBuffer> buffer = packet.data;\n"
    "  size_t size = packet.size;\n"
    "  net::IPEndPoint to = packet.to;\n"
    "  if (ProteusRelayPort() != 0) {\n"
    "    if (!proteus_relay_reachable_ || !packet.to.address().IsValid()) {\n"
    "      return HandleSendResult(packet.id, packet.packet_options.packet_id,\n"
    "                              send_time_ms, static_cast<int>(packet.size));\n"
    "    }\n"
    "    scoped_refptr<net::IOBufferWithSize> wrapped =\n"
    "        ProteusWrap(packet.to, *packet.data, packet.size);\n"
    "    size = wrapped->size();\n"
    "    buffer = std::move(wrapped);\n"
    "    to = ProteusRelay();\n"
    "  }\n"
    "\n"
    "  // TODO(crbug.com/40489281): Pass traffic annotation after\n"
    "  // DatagramSocketServer is updated.\n"
    "  int result = socket_->SendTo(buffer.get(), size, to,\n"
    "                               base::BindOnce(callback_binding));\n"
    "\n"
    "  // sendto() may return an error, e.g. if we've received an ICMP Destination\n"
    "  // Unreachable message. When this happens try sending the same packet again,\n"
    "  // and just drop it if it fails again.\n"
    "  if (IsTransientError(result)) {\n"
    "    result = socket_->SendTo(buffer.get(), size, to,\n"
    "                             std::move(callback_binding));\n"
    "  }\n",
)
