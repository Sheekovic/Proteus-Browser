"""Applies the in-place edit of patch 0095 to a Chromium checkout: a phone's text field
is as wide as on the phone whatever this machine's screen scale.

Patch 0088 sizes an Android profile's text field from the font file in the phone's
device pixels. It took the font's size from ComputedSize(), which is in layout pixels:
the CSS size times the page's zoom, and the page is laid out at this machine's screen
scale. On a screen at 100% the two are one; at 150% a Galaxy S26 Ultra profile's field
in Roboto was 219.97 by 181.57 where the phone has 222.58 by 184.89 (at 125%, 219.59 by
182.05), as the font was taken half again too large and rounded there.

The size is now the CSS size (ComputedSize() over the effective zoom) in the phone's
device pixels, and the width found goes back to layout pixels at that zoom.
usage: 0095_a_phones_text_fields_at_any_zoom.py <chromium-src-dir>   (after 0088)"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
CONTROL = "third_party/blink/renderer/core/layout/forms/layout_text_control.cc"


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
    CONTROL,
    "  // Device pixels to a layout pixel: a phone lays a page out in device pixels.\n"
    "  const float scale = proteus.mobile_device_scale_factor;\n",
    "  // Device pixels to a layout pixel: a phone lays a page out in device pixels.\n"
    "  const float scale = proteus.mobile_device_scale_factor;\n"
    "  // Proteus: see patch 0095. Layout pixels per CSS pixel here: this machine's\n"
    "  // screen scale, which the phone's numbers must not take.\n"
    "  const float zoom = style.EffectiveZoom() > 0 ? style.EffectiveZoom() : 1.0f;\n",
)
edit(
    CONTROL,
    "        const float size = style.GetFontDescription().ComputedSize() * scale;\n",
    "        const float size =\n"
    "            style.GetFontDescription().ComputedSize() / zoom * scale;\n",
)
edit(
    CONTROL,
    "    average = GetAvgCharWidth(style) * scale;\n",
    "    average = GetAvgCharWidth(style) / zoom * scale;\n",
)
edit(
    CONTROL,
    "  *width = LayoutUnit::FromFloatRound(ceilf(device) / scale);\n",
    "  *width = LayoutUnit::FromFloatRound(ceilf(device) / scale * zoom);\n",
)
