"""Applies the in-place edit of patch 0044 to a Chromium checkout: the WebGPU adapter of a
profile that names a graphics card does not call itself a fallback.

On a machine without a graphics card (a server, a virtual machine, a remote desktop
with only the basic display adapter) the manager lets the browser draw in software,
so that a profile that claims a card has WebGL and a WebGPU adapter at all. That
adapter took the profile's vendor and architecture (patch 0012) and then said, in the
same object, that it is a fallback: a software one. A profile that names its card's
vendor now answers as the card would.
usage: 0044_adapter_of_the_card.py <chromium-src-dir>"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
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
    INFO,
    "      is_fallback_adapter_(is_fallback_adapter),\n",
    "      // Proteus: see patch 0044.\n"
    "      is_fallback_adapter_(\n"
    "          is_fallback_adapter &&\n"
    "          base::proteus::GetConfig().webgpu_vendor.empty()),\n",
)
