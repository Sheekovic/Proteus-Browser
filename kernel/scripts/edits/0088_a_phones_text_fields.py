"""Applies the in-place edit of patch 0088 to a Chromium checkout: an Android profile's
text fields are as wide as on the phone.

A text field without a width of its own is sized from two numbers of its font
(patch 0060 says how): an <input> of 20 characters is 19 times the "average character
width" wide plus the "largest", and a <textarea> its columns times the average.
Chrome on Android reads both from the font file, as Chrome on Linux does: the average
the OS/2 table states and the width of the head table's glyph box, at the size the
text is set in on the screen (16 CSS pixels are 42 on a phone of scale 2.625), the
average rounded up when its fraction is a half or more. On Windows the kernel takes
the advance of x and DirectWrite's box instead.

Read on a Galaxy Z Fold7 (scale 2.625): an <input> in Roboto 220.57 wide and a
<textarea> 182.86, in regular and in bold alike. Android's own Roboto (the one that
comes with Proteus) states an average of 1161 units of 2048 and a box 6013 wide: 24
and 123 at 42 pixels, which make 220.571 and 182.857. An Android profile on Windows
gave 182 and 160. The two numbers are now read from the file of the field's font, for
any font. A family Chrome holds the average of to be wrong (kFontFamiliesWithInvalid-
CharWidth) is left to the width of "0", as everywhere.
usage: 0088_a_phones_text_fields.py <chromium-src-dir>   (after 0060 and 0076)"""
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
    '#include "base/proteus/proteus_config.h"\n',
    '#include "base/proteus/proteus_config.h"\n'
    '#include "third_party/skia/include/core/SkTypeface.h"\n',
)

edit(
    CONTROL,
    "bool ProteusWindowsCharWidths(const ComputedStyle& style,\n"
    "                              float* average,\n"
    "                              float* largest) {\n"
    "#if !BUILDFLAG(IS_MAC)\n"
    "  // Proteus: see patch 0076.\n",
    "bool ProteusWindowsCharWidths(const ComputedStyle& style,\n"
    "                              float* average,\n"
    "                              float* largest) {\n"
    "  // Proteus: see patch 0088. Chrome on Android reads both from the font\n"
    "  // file: the average its OS/2 table states and its head table's box.\n"
    "  {\n"
    "    const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "    if (proteus.active && proteus.mobile && proteus.ua_data &&\n"
    '        proteus.ua_data->platform == "Android") {\n'
    "      const Font* font = style.GetFont();\n"
    "      const SimpleFontData* primary = font ? font->PrimaryFont() : nullptr;\n"
    "      if (!primary || !HasValidAvgCharWidth(*font)) {\n"
    "        return false;\n"
    "      }\n"
    "      SkTypeface* typeface = primary->PlatformData().Typeface();\n"
    "      uint8_t head[54];\n"
    "      uint8_t os2[4];\n"
    "      if (!typeface ||\n"
    "          typeface->getTableData(SkSetFourByteTag('h', 'e', 'a', 'd'), 0,\n"
    "                                 sizeof(head), head) != sizeof(head) ||\n"
    "          typeface->getTableData(SkSetFourByteTag('O', 'S', '/', '2'), 0,\n"
    "                                 sizeof(os2), os2) != sizeof(os2)) {\n"
    "        return false;\n"
    "      }\n"
    "      const int units = (head[18] << 8) | head[19];\n"
    "      const int x_min = static_cast<int16_t>((head[36] << 8) | head[37]);\n"
    "      const int x_max = static_cast<int16_t>((head[40] << 8) | head[41]);\n"
    "      const int avg = static_cast<int16_t>((os2[2] << 8) | os2[3]);\n"
    "      if (units <= 0 || avg <= 0 || x_max <= x_min) {\n"
    "        return false;\n"
    "      }\n"
    "      const float size = style.GetFontDescription().ComputedSize();\n"
    "      *average = size * avg / units;\n"
    "      *largest = roundf(size * (x_max - x_min) / units);\n"
    "      return true;\n"
    "    }\n"
    "  }\n"
    "#if !BUILDFLAG(IS_MAC)\n"
    "  // Proteus: see patch 0076.\n",
)
