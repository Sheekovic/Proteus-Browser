"""Applies the in-place edit of patch 0090 to a Chromium checkout: a profile's WebGPU
adapter states its card's limits and a Qualcomm card's subgroup size.

A WebGPU adapter tells a page what the card can do: adapter.limits, some forty numbers
(how many values pass between a shader's stages, how large a texture, ...), and in
adapter.info the size of the groups a shader's work is split into. A profile that
names a phone's card stated this machine's: read on a Galaxy Z Fold7 (Adreno 830),
maxInterStageShaderVariables 16 and subgroups of 64, where the profile had 28 and 32.

- The profile can give its card's limits (webgpuLimits in the config, by their names
  in GPUSupportedLimits): each limit the adapter states is the smaller of the card's
  and the machine's. Only lowered: a limit the machine cannot reach is not claimed,
  as a page that asks for it would be refused.
- Patch 0045 states the subgroup size of the claimed vendor's cards; Qualcomm's are
  now among them, 64 and 64 as both Adrenos read.
usage: 0090_a_phones_webgpu_limits.py <chromium-src-dir>   (after 0045)"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
LIMITS = "third_party/blink/renderer/modules/webgpu/gpu_supported_limits.cc"
INFO = "third_party/blink/renderer/modules/webgpu/gpu_adapter_info.cc"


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
    LIMITS,
    '#include "third_party/blink/renderer/modules/webgpu/gpu_supported_limits.h"\n',
    '#include "third_party/blink/renderer/modules/webgpu/gpu_supported_limits.h"\n'
    "\n"
    '#include "base/proteus/proteus_config.h"\n',
)

edit(
    LIMITS,
    "GPUSupportedLimits::GPUSupportedLimits(const ComboLimits& limits) {\n"
    "  limits.UnlinkedCopyTo(&limits_);\n"
    "}\n",
    "GPUSupportedLimits::GPUSupportedLimits(const ComboLimits& limits) {\n"
    "  limits.UnlinkedCopyTo(&limits_);\n"
    "  // Proteus: see patch 0090. The smaller of each limit of the profile's card\n"
    "  // and the machine's.\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  if (!proteus.active) {\n"
    "    return;\n"
    "  }\n"
    "  for (const auto& [limit_name, card_value] : proteus.webgpu_limits) {\n"
    "#define X(name)                                                    \\\n"
    "  if (limit_name == #name) {                                       \\\n"
    "    using T = decltype(limits_.name);                              \\\n"
    "    if (limits_.name != UndefinedLimitValue<T>() &&                \\\n"
    "        static_cast<uint64_t>(limits_.name) > card_value) {        \\\n"
    "      limits_.name = static_cast<T>(card_value);                   \\\n"
    "    }                                                              \\\n"
    "    continue;                                                      \\\n"
    "  }\n"
    "    SUPPORTED_LIMITS(X)\n"
    "#undef X\n"
    "  }\n"
    "}\n",
)

edit(
    INFO,
    "  if (vendor == \"amd\") {\n"
    "    return 64;\n"
    "  }\n",
    "  if (vendor == \"amd\") {\n"
    "    return 64;\n"
    "  }\n"
    "  // Proteus: see patch 0090. Adreno 830 and 840, as read.\n"
    "  if (vendor == \"qualcomm\") {\n"
    "    return 64;\n"
    "  }\n",
)
