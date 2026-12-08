"""Applies the in-place edit of patch 0058 to a Chromium checkout: the WebGPU adapter of
a desktop profile on Linux reads less like the software device it is.

Patch 0057 gave a profile that names a card the browser's software Vulkan device as
its adapter on a Linux machine. Two things a page reads without drawing still told it
from a card of a Windows or macOS computer:

- its features had `texture-compression-astc`, `texture-compression-astc-sliced-3d`
  and `texture-compression-etc2`, which a phone's card and Apple's have and no other
  desktop card does. A desktop profile whose card is not Apple's no longer lists them,
  and a device cannot be asked for with them, as with a card that lacks them;
- `navigator.gpu.getPreferredCanvasFormat()` is `rgba8unorm` in Chrome on Linux and
  Android and `bgra8unorm` everywhere else. A profile of another system answers as
  that system's Chrome does. Only the answer changes: both formats can be given to a
  canvas on every system, and the browser's own buffers keep this machine's.

A browser without a profile is not touched, nor a profile that names no card.
usage: 0058_adapter_reads_as_a_desktop_cards.py <chromium-src-dir>"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
ADAPTER = "third_party/blink/renderer/modules/webgpu/gpu_adapter.cc"
GPU = "third_party/blink/renderer/modules/webgpu/gpu.cc"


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
    ADAPTER,
    '#include "third_party/blink/renderer/modules/webgpu/gpu_adapter.h"\n',
    '#include "third_party/blink/renderer/modules/webgpu/gpu_adapter.h"\n'
    "\n"
    '#include "base/proteus/proteus_config.h"\n',
)
edit(
    ADAPTER,
    "  for (const auto& f : features_span) {\n"
    "    auto feature_name_enum_optional =\n"
    "        GPUSupportedFeatures::ToV8FeatureNameEnum(f);\n",
    "  // Proteus: see patch 0058.\n"
    "  const auto& proteus = base::proteus::GetConfig();\n"
    "  const bool proteus_desktop_card =\n"
    "      proteus.active && !proteus.mobile && !proteus.webgpu_vendor.empty() &&\n"
    '      proteus.webgpu_vendor != "apple";\n'
    "  for (const auto& f : features_span) {\n"
    "    if (proteus_desktop_card &&\n"
    "        (f == wgpu::FeatureName::TextureCompressionASTC ||\n"
    "         f == wgpu::FeatureName::TextureCompressionASTCSliced3D ||\n"
    "         f == wgpu::FeatureName::TextureCompressionETC2)) {\n"
    "      continue;\n"
    "    }\n"
    "    auto feature_name_enum_optional =\n"
    "        GPUSupportedFeatures::ToV8FeatureNameEnum(f);\n",
)

edit(
    GPU,
    '#include "third_party/blink/renderer/modules/webgpu/gpu.h"\n',
    '#include "third_party/blink/renderer/modules/webgpu/gpu.h"\n'
    "\n"
    '#include "base/proteus/proteus_config.h"\n',
)
edit(
    GPU,
    "V8GPUTextureFormat GPU::getPreferredCanvasFormat() {\n",
    "V8GPUTextureFormat GPU::getPreferredCanvasFormat() {\n"
    "  // Proteus: see patch 0058. Only what a page is told: the browser's own\n"
    "  // buffers keep this machine's format.\n"
    "  const auto& proteus = base::proteus::GetConfig();\n"
    "  if (proteus.active && proteus.ua_data && !proteus.ua_data->platform.empty()) {\n"
    '    return FromDawnEnum(proteus.mobile || proteus.ua_data->platform == "Linux" ||\n'
    '                                proteus.ua_data->platform == "Android"\n'
    "                            ? wgpu::TextureFormat::RGBA8Unorm\n"
    "                            : wgpu::TextureFormat::BGRA8Unorm);\n"
    "  }\n",
)
