"""Applies the in-place edit of patch 0057 to a Chromium checkout: on a Linux machine
without a graphics card, a profile that names a card has a WebGPU adapter.

Patch 0045 did this on Windows, where the system has a software device of its own
under Direct3D 12. A Linux server has no such device, and the browser there gives
WebGPU no backend at all unless it draws with Vulkan, so a page asking for an adapter
got none from a profile that claims a GeForce. iphey.com holds that against a Windows
profile ("an inconsistent browser fingerprint"), with the fonts of patch 0009 it was
one of two things that told a Windows profile on a Linux server.

The browser carries a software Vulkan device (SwiftShader), which it gives a page that
asks for the fallback adapter with unsafe features switched on. For a profile that
names its card's vendor, on a Linux machine where WebGPU would have no backend, that
device is now the adapter: WebGPU is switched on in the GPU process (on Linux it is off
unless asked for), the device is looked for under Vulkan and as the fallback, and being
a CPU adapter is the only reason to refuse an adapter that is set aside. That is a
server, and also a desktop whose card draws WebGL: its WebGPU is then slow, where
before there was none. A browser that draws with Vulkan keeps its card's adapter, and a
browser without a profile is not touched.
usage: 0057_adapter_without_a_card_on_linux.py <chromium-src-dir>"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
DECODER = "gpu/command_buffer/service/webgpu_decoder_impl.cc"
SERVICE = "gpu/command_buffer/service/service_utils.cc"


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


# WebGPU is off in the GPU process on Linux. A profile that names a card has it on.
edit(
    SERVICE,
    "  gpu_preferences.enable_webgpu =\n"
    "      command_line->HasSwitch(switches::kEnableUnsafeWebGPU) ||\n"
    "      base::FeatureList::IsEnabled(features::kWebGPUService);\n",
    "  gpu_preferences.enable_webgpu =\n"
    "      command_line->HasSwitch(switches::kEnableUnsafeWebGPU) ||\n"
    "      base::FeatureList::IsEnabled(features::kWebGPUService);\n"
    "#if BUILDFLAG(IS_LINUX)\n"
    "  // Proteus: see patch 0057.\n"
    "  if (base::proteus::GetConfig().active &&\n"
    "      !base::proteus::GetConfig().webgpu_vendor.empty()) {\n"
    "    gpu_preferences.enable_webgpu = true;\n"
    "  }\n"
    "#endif\n",
)
edit(
    SERVICE,
    '#include "base/memory_coordinator/utils.h"\n',
    '#include "base/memory_coordinator/utils.h"\n'
    '#include "base/proteus/proteus_config.h"\n',
)

# The profile of patch 0045, on a Linux machine where WebGPU has no backend of its
# own. The device is only listed when the fallback adapter is asked for, so it is.
edit(
    DECODER,
    "      use_webgpu_adapter_ != WebGPUAdapterName::kOpenGLES &&\n"
    "      !proteus_software_adapter_) {\n"
    "    force_fallback_adapter_ = true;\n"
    "  }\n",
    "      use_webgpu_adapter_ != WebGPUAdapterName::kOpenGLES &&\n"
    "      !proteus_software_adapter_) {\n"
    "    force_fallback_adapter_ = true;\n"
    "  }\n"
    "#if BUILDFLAG(IS_LINUX)\n"
    "  // Proteus: see patch 0057.\n"
    "  proteus_software_adapter_ =\n"
    "      use_webgpu_adapter_ == WebGPUAdapterName::kDefault &&\n"
    "      base::proteus::GetConfig().active &&\n"
    "      !base::proteus::GetConfig().webgpu_vendor.empty() &&\n"
    "      !shared_context_state_->GrContextIsVulkan() &&\n"
    "      !webgpu_on_vk_gl_interop_ &&\n"
    "      !shared_context_state_->IsGraphiteDawnVulkan();\n"
    "  if (proteus_software_adapter_) {\n"
    "    force_fallback_adapter_ = true;\n"
    "  }\n"
    "#endif\n",
)

# The fallback adapter is refused before it is looked for, unless unsafe features are
# on. For this profile on this machine it is the adapter, with the features a page of
# any site gets and no others.
edit(
    DECODER,
    "  const bool allow_fallback_adapter =\n"
    "      safety_level() == webgpu::SafetyLevel::kUnsafe;\n",
    "  bool allow_fallback_adapter = safety_level() == webgpu::SafetyLevel::kUnsafe;\n"
    "#if BUILDFLAG(IS_LINUX)\n"
    "  // Proteus: see patch 0057.\n"
    "  allow_fallback_adapter |= proteus_software_adapter_;\n"
    "#endif\n",
)

# It is a Vulkan device, and Linux gives WebGPU Vulkan only where the browser itself
# draws with it.
edit(
    DECODER,
    "      if (shared_context_state_->GrContextIsVulkan() ||\n"
    "          webgpu_on_vk_gl_interop_ ||\n",
    "      if (shared_context_state_->GrContextIsVulkan() ||\n"
    "          proteus_software_adapter_ || webgpu_on_vk_gl_interop_ ||\n",
)
