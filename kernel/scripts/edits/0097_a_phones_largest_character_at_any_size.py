"""Applies the in-place edit of patch 0097 to a Chromium checkout: an Android profile's
<input> is as wide as on the phone when its text is a fraction of a device pixel.

Patch 0088 sizes an <input> as 19 average characters and the largest, the largest being
the width of the font's glyph box (head table) at the text's size in device pixels. It
rounded that size to a whole pixel first. A phone does not: read on a Galaxy S26 Ultra
(scale 2.8125), an unstyled <input> (13.33 CSS pixels, 37.5 device pixels, Roboto) is
182.76 wide, 514 device pixels: 19 times 21.26 and 110, which is Roboto's box of 6013
units of 2048 at 37.5. At 38, as the profile had it, the box is 112 and the field 516
device pixels, 183.47. On a Galaxy Z Fold7 (scale 2.625) the same text is 35 device
pixels, a whole number, and was right.
usage: 0097_a_phones_largest_character_at_any_size.py <chromium-src-dir>   (after 0088)"""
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
    "        largest = roundf(static_cast<float>(x_max - x_min) * roundf(size) /\n"
    "                         units);\n",
    "        // Proteus: see patch 0097. At the size as it is, not rounded.\n"
    "        largest = roundf(static_cast<float>(x_max - x_min) * size / units);\n",
)
