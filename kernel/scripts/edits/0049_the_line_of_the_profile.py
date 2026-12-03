"""Applies the in-place edits of patch 0049 to a Chromium checkout: how fast a page is
told the connection is comes from the profile.

Chrome measures the connection as it is used and tells a page the result:
navigator.connection.effectiveType, .rtt and .downlink, and the ECT, RTT and Downlink
request headers for a site that asks for them. Through a proxy every request takes a
detour, and what is measured is the detour: a profile on a residential proxy read
"3g", 750 ms and 0.45 megabits where Chrome on the same machine read "4g" and 100 ms,
and the numbers moved as the proxy did. A profile now states the line of its device
(a round trip in milliseconds and a speed in kilobits per second, of a "4g"
connection), and that is what is told, rounded and blurred per site as Chrome does
it. Nothing changes afterwards, so no "change" event tells of the proxy's moods.
usage: 0049_the_line_of_the_profile.py <chromium-src-dir>"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
CONFIG_H = "base/proteus/proteus_config.h"
CONFIG_CC = "base/proteus/proteus_config.cc"
NOTIFIER_H = "third_party/blink/renderer/platform/network/network_state_notifier.h"
NOTIFIER_CC = "third_party/blink/renderer/platform/network/network_state_notifier.cc"
HINTS_CC = "content/browser/client_hints/client_hints.cc"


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


# 1. The configuration: "connection": {"rtt": 100, "downlinkKbps": 10000}.
edit(
    CONFIG_H,
    "  std::string connection_type;\n"
    "  double connection_downlink_max = 0;\n",
    "  std::string connection_type;\n"
    "  double connection_downlink_max = 0;\n"
    "\n"
    "  // The line of the profile's device, told instead of what is measured (patch\n"
    "  // 0049): a round trip in milliseconds and a speed in kilobits per second, of\n"
    "  // a connection Chrome calls \"4g\". 0 means what is measured is told.\n"
    "  int connection_rtt_ms = 0;\n"
    "  int connection_downlink_kbps = 0;\n",
)

edit(
    CONFIG_CC,
    '  if (const DictValue* connection = dict->FindDict("connection")) {\n'
    '    const std::string type = StringOrEmpty(*connection, "type");\n',
    '  if (const DictValue* connection = dict->FindDict("connection")) {\n'
    "    // Patch 0049: only what Chrome would call \"4g\" (a round trip under 270\n"
    "    // milliseconds), since that is what is then said.\n"
    '    const double rtt = connection->FindDouble("rtt").value_or(0.0);\n'
    '    const double kbps = connection->FindDouble("downlinkKbps").value_or(0.0);\n'
    "    if (rtt >= 1 && rtt <= 270 && kbps >= 50 && kbps <= 1000000) {\n"
    "      config.connection_rtt_ms = static_cast<int>(rtt);\n"
    "      config.connection_downlink_kbps = static_cast<int>(kbps);\n"
    "    }\n"
    '    const std::string type = StringOrEmpty(*connection, "type");\n',
)

# 2. In a page's process: the state every reader takes the quality from starts as the
#    profile's line and stays it, whatever the browser measures.
edit(
    NOTIFIER_H,
    "  NetworkStateNotifier() : has_override_(false) {}\n",
    "  // Proteus: defined in the .cc file, see patch 0049.\n"
    "  NetworkStateNotifier();\n",
)

edit(
    NOTIFIER_CC,
    '#include "base/synchronization/lock.h"\n',
    '#include "base/proteus/proteus_config.h"\n'
    '#include "base/synchronization/lock.h"\n',
)

edit(
    NOTIFIER_CC,
    "NetworkStateNotifier::ScopedNotifier::ScopedNotifier(\n"
    "    NetworkStateNotifier& notifier)\n",
    "// Proteus: see patch 0049.\n"
    "NetworkStateNotifier::NetworkStateNotifier() : has_override_(false) {\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  if (proteus.connection_rtt_ms > 0) {\n"
    "    state_.effective_type = WebEffectiveConnectionType::kType4G;\n"
    "    state_.http_rtt = base::Milliseconds(proteus.connection_rtt_ms);\n"
    "    state_.transport_rtt = base::Milliseconds(proteus.connection_rtt_ms);\n"
    "    state_.downlink_throughput_mbps =\n"
    "        static_cast<double>(proteus.connection_downlink_kbps) / 1000;\n"
    "  }\n"
    "}\n"
    "\n"
    "NetworkStateNotifier::ScopedNotifier::ScopedNotifier(\n"
    "    NetworkStateNotifier& notifier)\n",
)

edit(
    NOTIFIER_CC,
    "                                             int downlink_throughput_kbps) {\n"
    "  DCHECK(IsMainThread());\n",
    "                                             int downlink_throughput_kbps) {\n"
    "  DCHECK(IsMainThread());\n"
    "  // Proteus: see patch 0049.\n"
    "  if (const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "      proteus.connection_rtt_ms > 0) {\n"
    "    type = WebEffectiveConnectionType::kType4G;\n"
    "    http_rtt = base::Milliseconds(proteus.connection_rtt_ms);\n"
    "    transport_rtt = http_rtt;\n"
    "    downlink_throughput_kbps = proteus.connection_downlink_kbps;\n"
    "  }\n",
)

# 3. In the browser: the same in the request headers of a navigation.
edit(
    HINTS_CC,
    "    http_rtt = network_quality_tracker->GetHttpRTT();\n",
    "    http_rtt = network_quality_tracker->GetHttpRTT();\n"
    "    // Proteus: see patch 0049.\n"
    "    if (base::proteus::GetConfig().connection_rtt_ms > 0) {\n"
    "      http_rtt =\n"
    "          base::Milliseconds(base::proteus::GetConfig().connection_rtt_ms);\n"
    "    }\n",
)

edit(
    HINTS_CC,
    "        network_quality_tracker->GetDownstreamThroughputKbps();\n",
    "        network_quality_tracker->GetDownstreamThroughputKbps();\n"
    "    // Proteus: see patch 0049.\n"
    "    if (base::proteus::GetConfig().connection_rtt_ms > 0) {\n"
    "      downlink_throughput_kbps =\n"
    "          base::proteus::GetConfig().connection_downlink_kbps;\n"
    "    }\n",
)

edit(
    HINTS_CC,
    "        static_cast<int>(network_quality_tracker->GetEffectiveConnectionType());\n",
    "        static_cast<int>(network_quality_tracker->GetEffectiveConnectionType());\n"
    "    // Proteus: see patch 0049.\n"
    "    if (base::proteus::GetConfig().connection_rtt_ms > 0) {\n"
    "      effective_connection_type =\n"
    "          static_cast<int>(net::EFFECTIVE_CONNECTION_TYPE_4G);\n"
    "    }\n",
)
