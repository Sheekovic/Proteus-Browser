"""Applies the in-place edit of patch 0048 to a Chromium checkout: video a profile's
card would decode is called power-efficient.

A page that asks whether a video can be played is also told whether playing it is
power-efficient: whether the graphics card decodes it. On a machine without a card
(a server, a virtual machine) the processor decodes, and the answer was "no" for VP9
and AV1 on a profile that names a card which decodes both. For a computer profile
that names a card, video the browser can always play is now answered as that card
would. What the browser cannot play without a card's help (HEVC) is left as the
machine has it: saying yes would promise a video that then does not play.
usage: 0048_video_of_the_card.py <chromium-src-dir>"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
CAPABILITIES = "third_party/blink/renderer/modules/media_capabilities/media_capabilities.cc"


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
    CAPABILITIES,
    '#include "base/numerics/safe_conversions.h"\n',
    '#include "base/numerics/safe_conversions.h"\n'
    '#include "base/proteus/proteus_config.h"\n',
)

edit(
    CAPABILITIES,
    "    info->setPowerEfficient(*pending_cb->is_gpu_factories_supported);\n"
    "    // Builtin video codec guarantee",
    "    // Proteus: see patch 0048.\n"
    "    bool proteus_efficient = *pending_cb->is_gpu_factories_supported;\n"
    "    const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "    if (proteus.active && !proteus.mobile && !proteus.webgpu_vendor.empty() &&\n"
    "        pending_cb->is_builtin_video_codec.value_or(true)) {\n"
    "      proteus_efficient = true;\n"
    "    }\n"
    "    info->setPowerEfficient(proteus_efficient);\n"
    "    // Builtin video codec guarantee",
)
