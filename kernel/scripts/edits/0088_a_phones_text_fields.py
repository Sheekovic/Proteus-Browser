"""Applies the in-place edit of patch 0088 to a Chromium checkout: an Android profile's
text fields are as wide as on the phone.

A text field without a width of its own is sized from two numbers of its font
(patch 0060 says how): an <input> of 20 characters is 19 times the "average character
width" wide plus the "largest", and a <textarea> its columns times the average, each
rounded up to a whole layout pixel (layout_box.cc). Chrome on Android reads both
numbers from the font file, as Chrome on Linux does: the average the OS/2 table
states and the width of the head table's glyph box, at the size the text has on the
screen (16 CSS pixels are 42 on a phone of scale 2.625), the average rounded up when
its fraction is a half or more. And a phone lays a page out zoomed by its scale: its
layout pixel is a device pixel, so that is what a field's width is rounded up to.
For a font whose average Chrome holds to be wrong (kFontFamiliesWithInvalidCharWidth:
Times, Courier, Helvetica, ...) the average is the width of "0" and there is no
largest.

A profile on Windows lays the page out in CSS pixels and takes the advance of x and
DirectWrite's box (patch 0060). Read on a Galaxy Z Fold7 (scale 2.625), set beside an
Android profile on Windows:

  Roboto 16px       input 220.57  textarea 182.86   profile 182 and 160
  monospace 16px    input 195.05  textarea 192.38   profile 195.33 and 192.67
  no style          input 184     textarea 160.38   profile 166 and 160.67
  Times 16px        input 179.05  textarea 179.05   profile 179 and 179

Android's own Roboto (the one that comes with Proteus) states an average of 1161
units of 2048 and a box 6013 wide: 24 and 123 at 42 pixels, 579 and 480 device
pixels. Droid Sans Mono's 1229 and 1627 give 25.2 and 33: 511.86 and 504.06, rounded
up to 512 and 505. In an Android profile both widths are now worked out so, in the
device pixels of the profile's scale, and given back in the page's.
usage: 0088_a_phones_text_fields.py <chromium-src-dir>   (after 0060)"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
CONTROL_H = "third_party/blink/renderer/core/layout/forms/layout_text_control.h"
CONTROL = "third_party/blink/renderer/core/layout/forms/layout_text_control.cc"
BOX = "third_party/blink/renderer/core/layout/layout_box.cc"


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
    CONTROL_H,
    "bool HasValidAvgCharWidth(const Font& font);\n",
    "bool HasValidAvgCharWidth(const Font& font);\n"
    "// Proteus: see patch 0088. In an Android profile, sets |width| to the width\n"
    "// Chrome on Android gives a text field of |characters| (an <input> when\n"
    "// |input|, else a <textarea>'s columns) in the page's layout units, and\n"
    "// returns true. False, and |width| untouched, in any other profile.\n"
    "bool ProteusPhoneFieldWidth(const ComputedStyle& style,\n"
    "                            int characters,\n"
    "                            bool input,\n"
    "                            LayoutUnit* width);\n",
)

edit(
    CONTROL,
    '#include "base/proteus/proteus_config.h"\n',
    '#include "base/proteus/proteus_config.h"\n'
    '#include "third_party/skia/include/core/SkTypeface.h"\n',
)

edit(
    CONTROL,
    "float GetAvgCharWidth(const ComputedStyle& style) {\n"
    "  // Proteus: see patch 0060.\n",
    "bool ProteusPhoneFieldWidth(const ComputedStyle& style,\n"
    "                            int characters,\n"
    "                            bool input,\n"
    "                            LayoutUnit* width) {\n"
    "  // Proteus: see patch 0088.\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  if (!proteus.active || !proteus.mobile || !proteus.ua_data ||\n"
    '      proteus.ua_data->platform != "Android" ||\n'
    "      proteus.mobile_device_scale_factor <= 0) {\n"
    "    return false;\n"
    "  }\n"
    "  // Device pixels to a layout pixel: a phone lays a page out in device pixels.\n"
    "  const float scale = proteus.mobile_device_scale_factor;\n"
    "  const Font* font = style.GetFont();\n"
    "  const SimpleFontData* primary = font ? font->PrimaryFont() : nullptr;\n"
    "  if (!primary) {\n"
    "    return false;\n"
    "  }\n"
    "  float average = 0;\n"
    "  float largest = 0;\n"
    "  bool from_tables = false;\n"
    "  if (HasValidAvgCharWidth(*font)) {\n"
    "    SkTypeface* typeface = primary->PlatformData().Typeface();\n"
    "    uint8_t head[54];\n"
    "    uint8_t os2[4];\n"
    "    if (typeface &&\n"
    "        typeface->getTableData(SkSetFourByteTag('h', 'e', 'a', 'd'), 0,\n"
    "                               sizeof(head), head) == sizeof(head) &&\n"
    "        typeface->getTableData(SkSetFourByteTag('O', 'S', '/', '2'), 0,\n"
    "                               sizeof(os2), os2) == sizeof(os2)) {\n"
    "      const int units = (head[18] << 8) | head[19];\n"
    "      const int x_min = static_cast<int16_t>((head[36] << 8) | head[37]);\n"
    "      const int x_max = static_cast<int16_t>((head[40] << 8) | head[41]);\n"
    "      const int avg = static_cast<int16_t>((os2[2] << 8) | os2[3]);\n"
    "      if (units > 0 && avg > 0 && x_max > x_min) {\n"
    "        const float size = style.GetFontDescription().ComputedSize() * scale;\n"
    "        average = size * avg / units;\n"
    "        average = std::max(average, roundf(average));\n"
    "        largest = roundf(static_cast<float>(x_max - x_min) * roundf(size) /\n"
    "                         units);\n"
    "        from_tables = true;\n"
    "      }\n"
    "    }\n"
    "  }\n"
    "  if (!from_tables) {\n"
    "    // The width of \"0\" (or the machine's own average), and no largest.\n"
    "    average = GetAvgCharWidth(style) * scale;\n"
    "    largest = 0;\n"
    "  }\n"
    "  float device = average * characters;\n"
    "  if (input && largest > average) {\n"
    "    device += largest - average;\n"
    "  }\n"
    "  *width = LayoutUnit::FromFloatRound(ceilf(device) / scale);\n"
    "  return true;\n"
    "}\n"
    "\n"
    "float GetAvgCharWidth(const ComputedStyle& style) {\n"
    "  // Proteus: see patch 0060.\n",
)

edit(
    BOX,
    "  return LayoutUnit(ceilf(layout_text_control::GetAvgCharWidth(style) *\n"
    "                          textarea.cols())) +\n"
    "         scrollbar_thickness;\n",
    "  // Proteus: see patch 0088.\n"
    "  LayoutUnit proteus_width;\n"
    "  if (layout_text_control::ProteusPhoneFieldWidth(style, textarea.cols(),\n"
    "                                                  false, &proteus_width)) {\n"
    "    return proteus_width + scrollbar_thickness;\n"
    "  }\n"
    "  return LayoutUnit(ceilf(layout_text_control::GetAvgCharWidth(style) *\n"
    "                          textarea.cols())) +\n"
    "         scrollbar_thickness;\n",
)

edit(
    BOX,
    "  LayoutUnit result(ceilf(float_result));\n"
    "  if (includes_decoration) {\n",
    "  LayoutUnit result(ceilf(float_result));\n"
    "  // Proteus: see patch 0088.\n"
    "  layout_text_control::ProteusPhoneFieldWidth(box.Style(), factor, true,\n"
    "                                              &result);\n"
    "  if (includes_decoration) {\n",
)
