"""Applies the in-place edit of patch 0073 to a Chromium checkout: HTTP/3 goes through
the profile's SOCKS5 proxy.

Chromium speaks QUIC only directly or to a QUIC proxy, so behind a SOCKS5 proxy a
profile never used HTTP/3, where Google Chrome on the same sites, without a proxy, does
once a site has said it can (Alt-Svc). A SOCKS5 proxy relays UDP too, and the manager
holds that association for WebRTC already (patch 0071, its relay on 127.0.0.1). With
the config's quicUdpRelayPort set:
  - an HTTP/3 attempt behind a SOCKS5 proxy is made as a direct one;
  - its site is not looked up on this machine: its name is given a stand-in address
    (base/proteus/proteus_stand_in_address.h), which QUIC sends to;
  - a UDP socket sent to a stand-in sends to the relay instead, each datagram with the
    SOCKS5 UDP header naming the site by its name (or its address, for an address),
    so the proxy finds it as it finds a TCP one; what comes back has the header taken
    off;
  - a QUIC socket sent anywhere else is refused: no QUIC datagram leaves directly.
Should the attempt fail (a proxy that relays UDP badly), the request goes on over TCP,
as Chrome's does when QUIC is blocked.
usage: 0073_http3_through_socks.py <chromium-src-dir>"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
JOB = "net/http/http_stream_factory_job.cc"
DIRECT = "net/quic/quic_session_pool_direct_job.cc"
POOL = "net/quic/quic_session_pool.cc"
READER = "net/quic/quic_chromium_packet_reader.cc"
UDP = "net/socket/udp_client_socket.cc"
UDP_H = "net/socket/udp_client_socket.h"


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


# The stand-in addresses are built with base.
edit(
    "base/BUILD.gn",
    '    "proteus/proteus_place.cc",\n    "proteus/proteus_place.h",\n',
    '    "proteus/proteus_place.cc",\n    "proteus/proteus_place.h",\n'
    '    "proteus/proteus_stand_in_address.cc",\n    "proteus/proteus_stand_in_address.h",\n',
)

# 1. An HTTP/3 attempt behind a SOCKS5 proxy is made directly (through the relay).
edit(
    JOB,
    '#include "net/http/http_stream_factory_job.h"\n',
    '#include "net/http/http_stream_factory_job.h"\n'
    '\n'
    '#include "base/proteus/proteus_config.h"\n',
)
edit(
    JOB,
    "namespace net {\n\nnamespace {\n",
    "namespace net {\n"
    "\n"
    "namespace {\n"
    "\n"
    "// Proteus: see patch 0073. Behind a SOCKS5 proxy, with the manager's relay, an\n"
    "// HTTP/3 attempt is a direct one: its datagrams go to the relay, never elsewhere.\n"
    "ProxyInfo ProteusQuicProxyInfo(const ProxyInfo& proxy_info,\n"
    "                               NextProto alternative_protocol) {\n"
    "  if (alternative_protocol != NextProto::kProtoQUIC ||\n"
    "      base::proteus::GetConfig().quic_udp_relay_port == 0 ||\n"
    "      proxy_info.is_empty() || proxy_info.is_direct() ||\n"
    "      !proxy_info.proxy_chain().is_single_proxy() ||\n"
    "      proxy_info.proxy_chain().First().scheme() != ProxyServer::SCHEME_SOCKS5) {\n"
    "    return proxy_info;\n"
    "  }\n"
    "  ProxyInfo direct = proxy_info;\n"
    "  direct.UseDirect();\n"
    "  return direct;\n"
    "}\n",
)
edit(
    JOB,
    "      proxy_info_(proxy_info),\n",
    "      proxy_info_(ProteusQuicProxyInfo(proxy_info, alternative_protocol)),\n",
)

# 2. Its site is given a stand-in address, not looked up here.
edit(
    DIRECT,
    '#include "net/quic/quic_session_pool_direct_job.h"\n',
    '#include "net/quic/quic_session_pool_direct_job.h"\n'
    '\n'
    '#include "base/proteus/proteus_config.h"\n'
    '#include "base/proteus/proteus_stand_in_address.h"\n'
    '#include "net/base/host_port_pair.h"\n'
    '#include "net/base/ip_address.h"\n',
)
edit(
    DIRECT,
    "  resolve_host_request_ = host_resolver_->CreateRequest(\n"
    "      key_.destination(), key_.session_key().network_anonymization_key(),\n"
    "      key_.session_key().target_network(), net_log_, parameters);\n",
    "  if (base::proteus::GetConfig().quic_udp_relay_port != 0) {\n"
    "    // Proteus: see patch 0073. Through the relay the proxy finds the site by its\n"
    "    // name; QUIC is given the name's stand-in address, which needs no lookup.\n"
    "    const uint32_t stand_in =\n"
    "        base::proteus::StandInAddressFor(key_.destination().host());\n"
    "    const IPAddress address(static_cast<uint8_t>(stand_in >> 24),\n"
    "                            static_cast<uint8_t>(stand_in >> 16),\n"
    "                            static_cast<uint8_t>(stand_in >> 8),\n"
    "                            static_cast<uint8_t>(stand_in));\n"
    "    resolve_host_request_ = host_resolver_->CreateRequest(\n"
    "        HostPortPair(address.ToString(), key_.destination().port()),\n"
    "        key_.session_key().network_anonymization_key(),\n"
    "        key_.session_key().target_network(), net_log_, parameters);\n"
    "  } else {\n"
    "    resolve_host_request_ = host_resolver_->CreateRequest(\n"
    "        key_.destination(), key_.session_key().network_anonymization_key(),\n"
    "        key_.session_key().target_network(), net_log_, parameters);\n"
    "  }\n",
)

# 3. With the relay, a QUIC socket is sent to stand-ins alone.
edit(
    POOL,
    '#include "net/quic/quic_session_pool.h"\n',
    '#include "net/quic/quic_session_pool.h"\n'
    '\n'
    '#include "base/proteus/proteus_config.h"\n'
    '#include "base/proteus/proteus_stand_in_address.h"\n'
    '#include "base/task/sequenced_task_runner.h"\n',
)
edit(
    POOL,
    "namespace net {\n\nnamespace {\n",
    "namespace net {\n"
    "\n"
    "namespace {\n"
    "\n"
    "// Proteus: see patch 0073. Whether QUIC may not send to `address`: with the\n"
    "// relay, anywhere but a stand-in would be directly, around the proxy.\n"
    "bool ProteusQuicRefused(const IPEndPoint& address) {\n"
    "  if (base::proteus::GetConfig().quic_udp_relay_port == 0) {\n"
    "    return false;\n"
    "  }\n"
    "  if (!address.address().IsIPv4()) {\n"
    "    return true;\n"
    "  }\n"
    "  const auto& bytes = address.address().bytes();\n"
    "  const uint32_t value = (uint32_t{bytes[0]} << 24) | (uint32_t{bytes[1]} << 16) |\n"
    "                        (uint32_t{bytes[2]} << 8) | uint32_t{bytes[3]};\n"
    "  return !base::proteus::NameForStandInAddress(value).has_value();\n"
    "}\n",
)
edit(
    POOL,
    "  int rv;\n"
    "  auto split_callback = base::SplitOnceCallback(std::move(callback));\n",
    "  if (ProteusQuicRefused(addr)) {\n"
    "    base::SequencedTaskRunner::GetCurrentDefault()->PostTask(\n"
    "        FROM_HERE,\n"
    "        base::BindOnce(&QuicSessionPool::OnFinishConnectAndConfigureSocketError,\n"
    "                       weak_factory_.GetWeakPtr(), std::move(callback),\n"
    "                       QuicSocketConfigStep::kConnect,\n"
    "                       ERR_ADDRESS_UNREACHABLE));\n"
    "    return;\n"
    "  }\n"
    "\n"
    "  int rv;\n"
    "  auto split_callback = base::SplitOnceCallback(std::move(callback));\n",
)
edit(
    POOL,
    "                                     const SocketTag& socket_tag) {\n"
    "  socket->UseNonBlockingIO();\n"
    "\n"
    "  int rv;\n"
    "  if (!params_.migrate_sessions_on_network_change_v2) {\n"
    "    rv = socket->Connect(addr);\n",
    "                                     const SocketTag& socket_tag) {\n"
    "  if (ProteusQuicRefused(addr)) {\n"
    "    HistogramCreateSessionFailure(CREATION_ERROR_CONNECTING_SOCKET);\n"
    "    return ERR_ADDRESS_UNREACHABLE;\n"
    "  }\n"
    "  socket->UseNonBlockingIO();\n"
    "\n"
    "  int rv;\n"
    "  if (!params_.migrate_sessions_on_network_change_v2) {\n"
    "    rv = socket->Connect(addr);\n",
)

# 4. Its datagrams are read one at a time, each with its header to take off.
edit(
    READER,
    '#include "net/quic/quic_chromium_packet_reader.h"\n',
    '#include "net/quic/quic_chromium_packet_reader.h"\n'
    '\n'
    '#include "base/proteus/proteus_config.h"\n',
)
edit(
    READER,
    "      use_read_multiple_(\n"
    "          base::FeatureList::IsEnabled(features::kQuicUseReadMultiple)),\n",
    "      // Proteus: see patch 0073. Not through the relay, whose header each\n"
    "      // datagram has.\n"
    "      use_read_multiple_(\n"
    "          base::FeatureList::IsEnabled(features::kQuicUseReadMultiple) &&\n"
    "          base::proteus::GetConfig().quic_udp_relay_port == 0),\n",
)

# 5. A UDP socket sent to a stand-in sends to the relay, naming the site.
edit(
    UDP_H,
    "#include <stdint.h>\n",
    "#include <stdint.h>\n"
    "\n"
    "#include <optional>\n"
    "#include <string>\n",
)
edit(
    UDP_H,
    "  bool adopted_opened_socket_ = false;\n"
    "  bool connect_called_ = false;\n",
    "  // Proteus: see patch 0073. For an address that stands in for a site's name:\n"
    "  // the relay's address, with the header each datagram is sent with and the\n"
    "  // stand-in kept, which is what the socket says it is connected to. Any other\n"
    "  // address as it is.\n"
    "  IPEndPoint ProteusRelayed(const IPEndPoint& address);\n"
    "  int ProteusUnwrap(IOBuffer* buf, int result);\n"
    "  void ProteusOnRead(scoped_refptr<IOBuffer> buf,\n"
    "                     CompletionOnceCallback callback,\n"
    "                     int result);\n"
    "  void ProteusOnWrite(int header, CompletionOnceCallback callback, int result);\n"
    "  std::string proteus_header_;\n"
    "  std::optional<IPEndPoint> proteus_peer_;\n"
    "\n"
    "  bool adopted_opened_socket_ = false;\n"
    "  bool connect_called_ = false;\n",
)

edit(
    UDP,
    '#include "net/socket/udp_client_socket.h"\n',
    '#include "net/socket/udp_client_socket.h"\n'
    '\n'
    '#include <algorithm>\n'
    '\n'
    '#include "base/containers/span.h"\n'
    '#include "base/functional/bind.h"\n'
    '#include "base/proteus/proteus_config.h"\n'
    '#include "base/proteus/proteus_stand_in_address.h"\n'
    '#include "net/base/io_buffer.h"\n'
    '#include "net/base/ip_address.h"\n',
)
edit(
    UDP,
    "int UDPClientSocket::Connect(const IPEndPoint& address) {\n"
    "  CHECK(!connect_called_);\n",
    "IPEndPoint UDPClientSocket::ProteusRelayed(const IPEndPoint& address) {\n"
    "  const int relay = base::proteus::GetConfig().quic_udp_relay_port;\n"
    "  if (relay == 0 || !address.address().IsIPv4()) {\n"
    "    return address;\n"
    "  }\n"
    "  const auto& bytes = address.address().bytes();\n"
    "  const uint32_t value = (uint32_t{bytes[0]} << 24) | (uint32_t{bytes[1]} << 16) |\n"
    "                        (uint32_t{bytes[2]} << 8) | uint32_t{bytes[3]};\n"
    "  std::optional<std::string> name = base::proteus::NameForStandInAddress(value);\n"
    "  if (!name) {\n"
    "    return address;\n"
    "  }\n"
    "  // RSV, FRAG 0, then the site: its address when the name is one, else the name.\n"
    "  std::string header(3, '\\0');\n"
    "  IPAddress literal;\n"
    "  if (ParseURLHostnameToAddress(*name, &literal)) {\n"
    "    header.push_back(literal.IsIPv4() ? 1 : 4);\n"
    "    for (uint8_t byte : literal.bytes()) {\n"
    "      header.push_back(static_cast<char>(byte));\n"
    "    }\n"
    "  } else if (!name->empty() && name->size() <= 255) {\n"
    "    header.push_back(3);\n"
    "    header.push_back(static_cast<char>(name->size()));\n"
    "    header.append(*name);\n"
    "  } else {\n"
    "    return IPEndPoint();\n"
    "  }\n"
    "  header.push_back(static_cast<char>(address.port() >> 8));\n"
    "  header.push_back(static_cast<char>(address.port() & 0xff));\n"
    "  proteus_header_ = std::move(header);\n"
    "  proteus_peer_ = address;\n"
    "  return IPEndPoint(IPAddress::IPv4Localhost(), static_cast<uint16_t>(relay));\n"
    "}\n"
    "\n"
    "int UDPClientSocket::ProteusUnwrap(IOBuffer* buf, int result) {\n"
    "  if (result <= 0) {\n"
    "    return result;\n"
    "  }\n"
    "  base::span<uint8_t> data = buf->first(static_cast<size_t>(result));\n"
    "  // RSV and FRAG 0 (a fragment is not put together: it is dropped).\n"
    "  if (data.size() < 4 || data[0] != 0 || data[1] != 0 || data[2] != 0) {\n"
    "    return 0;\n"
    "  }\n"
    "  size_t length;\n"
    "  if (data[3] == 1) {\n"
    "    length = 4;\n"
    "  } else if (data[3] == 4) {\n"
    "    length = 16;\n"
    "  } else if (data[3] == 3 && data.size() > 4) {\n"
    "    length = 1u + data[4];\n"
    "  } else {\n"
    "    return 0;\n"
    "  }\n"
    "  const size_t header = 4 + length + 2;\n"
    "  if (data.size() < header) {\n"
    "    return 0;\n"
    "  }\n"
    "  // A packet QUIC reads is 0 long when it is none of its own.\n"
    "  std::ranges::copy(data.subspan(header), data.begin());\n"
    "  return static_cast<int>(data.size() - header);\n"
    "}\n"
    "\n"
    "void UDPClientSocket::ProteusOnRead(scoped_refptr<IOBuffer> buf,\n"
    "                                    CompletionOnceCallback callback,\n"
    "                                    int result) {\n"
    "  std::move(callback).Run(ProteusUnwrap(buf.get(), result));\n"
    "}\n"
    "\n"
    "void UDPClientSocket::ProteusOnWrite(int header,\n"
    "                                     CompletionOnceCallback callback,\n"
    "                                     int result) {\n"
    "  std::move(callback).Run(result > 0 ? std::max(result - header, 0) : result);\n"
    "}\n"
    "\n"
    "int UDPClientSocket::Connect(const IPEndPoint& given_address) {\n"
    "  CHECK(!connect_called_);\n"
    "  const IPEndPoint address = ProteusRelayed(given_address);\n",
)
edit(
    UDP,
    "int UDPClientSocket::ConnectUsingNetwork(handles::NetworkHandle network,\n"
    "                                         const IPEndPoint& address) {\n"
    "  CHECK(!connect_called_);\n",
    "int UDPClientSocket::ConnectUsingNetwork(handles::NetworkHandle network,\n"
    "                                         const IPEndPoint& given_address) {\n"
    "  CHECK(!connect_called_);\n"
    "  const IPEndPoint address = ProteusRelayed(given_address);\n",
)
edit(
    UDP,
    "int UDPClientSocket::ConnectUsingDefaultNetwork(const IPEndPoint& address) {\n"
    "  CHECK(!connect_called_);\n",
    "int UDPClientSocket::ConnectUsingDefaultNetwork(\n"
    "    const IPEndPoint& given_address) {\n"
    "  CHECK(!connect_called_);\n"
    "  const IPEndPoint address = ProteusRelayed(given_address);\n",
)
edit(
    UDP,
    "                          CompletionOnceCallback callback) {\n"
    "  return socket_.Read(buf, buf_len, std::move(callback));\n"
    "}\n",
    "                          CompletionOnceCallback callback) {\n"
    "  if (proteus_peer_) {\n"
    "    const int result = socket_.Read(\n"
    "        buf, buf_len,\n"
    "        base::BindOnce(&UDPClientSocket::ProteusOnRead, base::Unretained(this),\n"
    "                       base::WrapRefCounted(buf), std::move(callback)));\n"
    "    return result == ERR_IO_PENDING ? result : ProteusUnwrap(buf, result);\n"
    "  }\n"
    "  return socket_.Read(buf, buf_len, std::move(callback));\n"
    "}\n",
)
edit(
    UDP,
    "        callback) {\n"
    "  return socket_.ReadMultiple(buf, buf_len, maximum_packet_size,\n",
    "        callback) {\n"
    "  if (proteus_peer_) {\n"
    "    return base::unexpected(ERR_NOT_IMPLEMENTED);\n"
    "  }\n"
    "  return socket_.ReadMultiple(buf, buf_len, maximum_packet_size,\n",
)
edit(
    UDP,
    "    const NetworkTrafficAnnotationTag& traffic_annotation) {\n"
    "  return socket_.Write(buf, buf_len, std::move(callback), traffic_annotation);\n"
    "}\n",
    "    const NetworkTrafficAnnotationTag& traffic_annotation) {\n"
    "  if (proteus_peer_ && buf_len >= 0) {\n"
    "    const int header = static_cast<int>(proteus_header_.size());\n"
    "    auto wrapped = base::MakeRefCounted<IOBufferWithSize>(\n"
    "        static_cast<size_t>(header + buf_len));\n"
    "    wrapped->span().copy_prefix_from(base::as_byte_span(proteus_header_));\n"
    "    wrapped->span().subspan(static_cast<size_t>(header)).copy_from(\n"
    "        buf->first(static_cast<size_t>(buf_len)));\n"
    "    const int result = socket_.Write(\n"
    "        wrapped.get(), header + buf_len,\n"
    "        base::BindOnce(&UDPClientSocket::ProteusOnWrite, base::Unretained(this),\n"
    "                       header, std::move(callback)),\n"
    "        traffic_annotation);\n"
    "    return result > 0 ? std::max(result - header, 0) : result;\n"
    "  }\n"
    "  return socket_.Write(buf, buf_len, std::move(callback), traffic_annotation);\n"
    "}\n",
)
edit(
    UDP,
    "int UDPClientSocket::GetPeerAddress(IPEndPoint* address) const {\n",
    "int UDPClientSocket::GetPeerAddress(IPEndPoint* address) const {\n"
    "  if (proteus_peer_) {\n"
    "    *address = *proteus_peer_;\n"
    "    return OK;\n"
    "  }\n",
)
