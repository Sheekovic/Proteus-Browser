"""Applies the in-place edit of patch 0045 to a Chromium checkout: on a Windows machine
without a graphics card, a profile that names a card has a WebGPU adapter.

Where the browser draws in software, Chrome gives WebGPU only its own software
renderer, and that only when asked for unsafe features: a page asking for an adapter
got none, on a profile that claims a card. Windows has a software device of its own
under Direct3D 12, the same Direct3D 12 a card's driver sits under. Chrome lists it
and then refuses it as an untested CPU adapter. For a profile that names its card's
vendor, on a machine that draws in software, that adapter is now the one given: no
other reason to refuse an adapter is set aside, and a machine with a card is not
touched.
usage: 0045_adapter_without_a_card.py <chromium-src-dir>"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
DECODER = "gpu/command_buffer/service/webgpu_decoder_impl.cc"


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
    DECODER,
    '#include "base/power_monitor/power_monitor.h"\n',
    '#include "base/power_monitor/power_monitor.h"\n'
    '#include "base/proteus/proteus_config.h"\n',
)

edit(
    DECODER,
    "  bool force_fallback_adapter_ = false;\n"
    "  bool webgpu_on_vk_gl_interop_ = false;\n",
    "  bool force_fallback_adapter_ = false;\n"
    "  // Proteus: see patch 0045. Whether the adapter given is the system's own\n"
    "  // software one, for a profile that names a card on a machine without one.\n"
    "  bool proteus_software_adapter_ = false;\n"
    "  bool webgpu_on_vk_gl_interop_ = false;\n",
)

edit(
    DECODER,
    "  if (kGpuFeatureStatusSoftware ==\n"
    "          gpu_feature_info.status_values[GPU_FEATURE_TYPE_ACCELERATED_WEBGPU] &&\n"
    "      use_webgpu_adapter_ != WebGPUAdapterName::kOpenGLES) {\n"
    "    force_fallback_adapter_ = true;\n"
    "  }\n",
    "  // Proteus: see patch 0045.\n"
    "#if BUILDFLAG(IS_WIN)\n"
    "  proteus_software_adapter_ =\n"
    "      kGpuFeatureStatusSoftware ==\n"
    "          gpu_feature_info.status_values[GPU_FEATURE_TYPE_ACCELERATED_WEBGPU] &&\n"
    "      use_webgpu_adapter_ == WebGPUAdapterName::kDefault &&\n"
    "      base::proteus::GetConfig().active &&\n"
    "      !base::proteus::GetConfig().webgpu_vendor.empty();\n"
    "#endif\n"
    "  if (kGpuFeatureStatusSoftware ==\n"
    "          gpu_feature_info.status_values[GPU_FEATURE_TYPE_ACCELERATED_WEBGPU] &&\n"
    "      use_webgpu_adapter_ != WebGPUAdapterName::kOpenGLES &&\n"
    "      !proteus_software_adapter_) {\n"
    "    force_fallback_adapter_ = true;\n"
    "  }\n",
)

edit(
    DECODER,
    "    if (use_blocklist() && IsWebGPUAdapterBlocklisted(adapter).blocked) {\n"
    "      return false;\n"
    "    }\n"
    "\n"
    "    const bool is_swiftshader =\n",
    "    // Proteus: see patch 0045.\n"
    "    if (proteus_software_adapter_) {\n"
    "      WebGPUBlocklistOptions software_options;\n"
    "      software_options.ignores = WebGPUBlocklistReason::CPUAdapter;\n"
    "      if (adapter_info.adapterType != wgpu::AdapterType::CPU ||\n"
    "          (use_blocklist() &&\n"
    "           IsWebGPUAdapterBlocklisted(adapter, software_options).blocked)) {\n"
    "        return false;\n"
    "      }\n"
    "    } else if (use_blocklist() &&\n"
    "               IsWebGPUAdapterBlocklisted(adapter).blocked) {\n"
    "      return false;\n"
    "    }\n"
    "\n"
    "    const bool is_swiftshader =\n",
)

# That adapter splits a shader's work into groups of 4, where a card's are of 8 to 64
# by its maker. The two sizes an adapter states are the claimed vendor's, on any
# machine: a profile that names an Intel card on a machine with another maker's
# stated that maker's sizes.
INFO = "third_party/blink/renderer/modules/webgpu/gpu_adapter_info.cc"

edit(
    INFO,
    "// Proteus: |real| unless the profile overrides this field.\n",
    "// Proteus: see patch 0045. The subgroup size a card of the profile's vendor\n"
    "// states; |real| where the profile names none of these.\n"
    "static uint32_t ProteusSubgroupSize(uint32_t real, bool largest) {\n"
    "  const std::string& vendor = base::proteus::GetConfig().webgpu_vendor;\n"
    "  if (vendor == \"nvidia\") {\n"
    "    return 32;\n"
    "  }\n"
    "  if (vendor == \"amd\") {\n"
    "    return 64;\n"
    "  }\n"
    "  if (vendor == \"intel\") {\n"
    "    return largest ? 32 : 8;\n"
    "  }\n"
    "  return real;\n"
    "}\n"
    "\n"
    "// Proteus: |real| unless the profile overrides this field.\n",
)

edit(
    INFO,
    "      subgroup_min_size_(subgroup_min_size),\n"
    "      subgroup_max_size_(subgroup_max_size),\n",
    "      subgroup_min_size_(ProteusSubgroupSize(subgroup_min_size, false)),\n"
    "      subgroup_max_size_(ProteusSubgroupSize(subgroup_max_size, true)),\n",
)
