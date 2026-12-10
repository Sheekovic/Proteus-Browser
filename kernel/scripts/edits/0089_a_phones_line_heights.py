"""Applies the in-place edit of patch 0089 to a Chromium checkout: an Android profile's
text is as tall as on the phone.

How tall a line of text is (and so the height of every element of text, and a canvas's
fontBoundingBoxAscent) comes from a font's ascent, descent and line gap. Chrome on
Android takes them from the font's hhea table, as FreeType reads it; on Windows,
DirectWrite answers with the OS/2 table's "Windows" ascent and descent, which in
Android's own fonts are taller. Then Chrome on Android rounds both and, where the
descent was rounded down, moves a pixel from the ascent to the descent (subpixel text
positioning, font_metrics.cc): a computer running Windows does not.

Read on a Galaxy Z Fold7, fontBoundingBoxAscent of "x" in Roboto at 16px: 15 (hhea
1900 of 2048, 14.84); at 13.333px: 11 (12.37 rounds to 12, the descent 3.26 to 3,
and one moves); in Cutive Mono (Courier) at 16px: 12. An Android profile on Windows
gave 17, 14 and 13: Roboto's Windows ascent is 2146.

In an Android profile the ascent, descent and line gap are now the hhea table's, and
the pixel moves as on the phone. A font without an hhea table keeps what DirectWrite
answers. An ascent-override or descent-override of @font-face is applied after, as
everywhere.
usage: 0089_a_phones_line_heights.py <chromium-src-dir>"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
METRICS_H = "third_party/blink/renderer/platform/fonts/font_metrics.h"
METRICS = "third_party/blink/renderer/platform/fonts/font_metrics.cc"
SIMPLE = "third_party/blink/renderer/platform/fonts/simple_font_data.cc"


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
    METRICS_H,
    "  static void AscentDescentWithHacks(\n",
    "  // Proteus: see patch 0089. In an Android profile, sets the ascent, descent\n"
    "  // and line gap of |metrics| to the font's hhea table, as Chrome on Android\n"
    "  // reads them. True when it did.\n"
    "  static bool ProteusAndroidMetrics(const SkFont&, SkFontMetrics&);\n"
    "\n"
    "  static void AscentDescentWithHacks(\n",
)

edit(
    METRICS_H,
    "class SkFont;\n",
    "class SkFont;\n"
    "struct SkFontMetrics;\n",
)

edit(
    METRICS,
    '#include "build/build_config.h"\n',
    '#include "build/build_config.h"\n'
    '#include "base/proteus/proteus_config.h"\n',
)

edit(
    METRICS,
    "void FontMetrics::AscentDescentWithHacks(\n",
    "bool FontMetrics::ProteusAndroidMetrics(const SkFont& font,\n"
    "                                        SkFontMetrics& metrics) {\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  if (!proteus.active || !proteus.mobile || !proteus.ua_data ||\n"
    '      proteus.ua_data->platform != "Android") {\n'
    "    return false;\n"
    "  }\n"
    "  SkTypeface* face = font.getTypeface();\n"
    "  uint8_t head[20];\n"
    "  uint8_t hhea[10];\n"
    "  if (!face ||\n"
    "      face->getTableData(SkSetFourByteTag('h', 'e', 'a', 'd'), 0,\n"
    "                         sizeof(head), head) != sizeof(head) ||\n"
    "      face->getTableData(SkSetFourByteTag('h', 'h', 'e', 'a'), 0,\n"
    "                         sizeof(hhea), hhea) != sizeof(hhea)) {\n"
    "    return false;\n"
    "  }\n"
    "  const int units = (head[18] << 8) | head[19];\n"
    "  const int ascender = static_cast<int16_t>((hhea[4] << 8) | hhea[5]);\n"
    "  const int descender = static_cast<int16_t>((hhea[6] << 8) | hhea[7]);\n"
    "  const int line_gap = static_cast<int16_t>((hhea[8] << 8) | hhea[9]);\n"
    "  if (units <= 0 || (ascender == 0 && descender == 0)) {\n"
    "    return false;\n"
    "  }\n"
    "  const float scale = font.getSize() / units;\n"
    "  metrics.fAscent = -ascender * scale;\n"
    "  metrics.fDescent = -descender * scale;\n"
    "  metrics.fLeading = line_gap * scale;\n"
    "  return true;\n"
    "}\n"
    "\n"
    "void FontMetrics::AscentDescentWithHacks(\n",
)

edit(
    METRICS,
    "  SkFontMetrics metrics;\n"
    "  font.getMetrics(&metrics);\n"
    "\n"
    "  if (ascent_override)\n",
    "  SkFontMetrics metrics;\n"
    "  font.getMetrics(&metrics);\n"
    "  // Proteus: see patch 0089.\n"
    "  [[maybe_unused]] const bool proteus_android =\n"
    "      ProteusAndroidMetrics(font, metrics);\n"
    "\n"
    "  if (ascent_override)\n",
)

edit(
    METRICS,
    "      ++descent;\n"
    "      --ascent;\n"
    "    }\n"
    "#endif\n"
    "  }\n",
    "      ++descent;\n"
    "      --ascent;\n"
    "    }\n"
    "#else\n"
    "    // Proteus: see patch 0089. Chrome on Android positions text by subpixels.\n"
    "    if (proteus_android && descent < metrics.fDescent && ascent >= 1) {\n"
    "      ++descent;\n"
    "      --ascent;\n"
    "    }\n"
    "#endif\n"
    "  }\n",
)

edit(
    SIMPLE,
    "  SkFontMetrics metrics;\n"
    "\n"
    "  font_.getMetrics(&metrics);\n",
    "  SkFontMetrics metrics;\n"
    "\n"
    "  font_.getMetrics(&metrics);\n"
    "  // Proteus: see patch 0089 (the line gap; the ascent and descent are set in\n"
    "  // AscentDescentWithHacks).\n"
    "  FontMetrics::ProteusAndroidMetrics(font_, metrics);\n",
)
