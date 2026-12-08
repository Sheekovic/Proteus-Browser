"""Applies the in-place edit of patch 0074 to a Chromium checkout: the second kind of
QUIC job gives a site its stand-in address too.

Patch 0073 gave the site of an HTTP/3 attempt through the relay a stand-in address in
the QUIC job that looks a name up all at once. Chromium has a second kind, which takes
a name's addresses as they come (kAsyncDnsQuicJob); a Chromium build switches it on
with its test settings. That one still looked the site up on this machine: a name the
machine cannot find (one only the proxy knows) got no HTTP/3 at all, and any name was
asked of the machine's DNS, though patch 0073 let no datagram go to what it answered.
It now gives the stand-in address as the other does.
usage: 0074_http3_async_job_stand_in.py <chromium-src-dir>"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
ASYNC = "net/quic/quic_session_pool_async_dns_job.cc"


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
    ASYNC,
    '#include "net/quic/quic_session_pool_async_dns_job.h"\n',
    '#include "net/quic/quic_session_pool_async_dns_job.h"\n'
    '\n'
    '#include "base/proteus/proteus_config.h"\n'
    '#include "base/proteus/proteus_stand_in_address.h"\n'
    '#include "net/base/host_port_pair.h"\n'
    '#include "net/base/ip_address.h"\n',
)
edit(
    ASYNC,
    "int QuicSessionPool::AsyncDnsJob::DoResolveHost() {\n",
    "namespace {\n"
    "\n"
    "// Proteus: see patches 0073 and 0074. Through the relay the proxy finds the site\n"
    "// by its name; QUIC is given the name's stand-in address, which needs no lookup.\n"
    "HostResolver::Host ProteusQuicHost(const url::SchemeHostPort& destination) {\n"
    "  if (base::proteus::GetConfig().quic_udp_relay_port == 0) {\n"
    "    return HostResolver::Host(destination);\n"
    "  }\n"
    "  const uint32_t stand_in =\n"
    "      base::proteus::StandInAddressFor(destination.host());\n"
    "  const IPAddress address(static_cast<uint8_t>(stand_in >> 24),\n"
    "                          static_cast<uint8_t>(stand_in >> 16),\n"
    "                          static_cast<uint8_t>(stand_in >> 8),\n"
    "                          static_cast<uint8_t>(stand_in));\n"
    "  return HostResolver::Host(\n"
    "      HostPortPair(address.ToString(), destination.port()));\n"
    "}\n"
    "\n"
    "}  // namespace\n"
    "\n"
    "int QuicSessionPool::AsyncDnsJob::DoResolveHost() {\n",
)
edit(
    ASYNC,
    "  service_endpoint_request_ = host_resolver_->CreateServiceEndpointRequest(\n"
    "      HostResolver::Host(key_.destination()),\n",
    "  service_endpoint_request_ = host_resolver_->CreateServiceEndpointRequest(\n"
    "      ProteusQuicHost(key_.destination()),\n",
)
