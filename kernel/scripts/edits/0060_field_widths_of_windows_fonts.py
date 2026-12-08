"""Applies the in-place edit of patch 0060 to a Chromium checkout: a Windows profile's
text fields are as wide as they are on Windows.

A text field without a width of its own is sized from its font: Chrome makes an
<input> of 20 characters 19 times the "average character width" wide plus the
"largest", and a <textarea> its columns times the average. On Windows the average is
the advance of the letter x (rounded up when its fraction is a half or more) and the
largest is the width of the font's glyph box; both are read from the font file. On
Linux the average is the one the file states and the largest the same box.

A stand-in font has the advances of the font it stands for, where there is one of the
same measures, and never its file's other numbers: Arimo states an average of 1191
units where Arial's x is 1024, and its box is 6842 wide where Arial's is 5457. Read
from one and the same Windows profile, at a scale of 1: an <input> was 177 wide on
Windows and 205 on a Linux server, a <textarea> 168 and 182, a time field 98 and 104.
The size of a field is among the first things a page that measures elements reads.

For a profile whose system is Windows, on a kernel that is not on Windows, the two
numbers now come from a table of Windows' own fonts (kernel/scripts/read-field-widths.py
reads it from C:/Windows/Fonts): the family the field's style names first, or the font
Windows draws a generic family with. Checked on Windows 11 against the formula above:
36 fields in nine fonts, two weights and two sizes, all as wide as the table says.
Left as they are: a family the profile does not have, families not in the table
(symbol fonts without an x, variable fonts), a slanted face (the upright's numbers are
used), and every profile of another system: a Mac computes both numbers in a third
way, from numbers of its fonts that have not been read.
usage: 0060_field_widths_of_windows_fonts.py <chromium-src-dir>"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
CONTROL = "third_party/blink/renderer/core/layout/forms/layout_text_control.cc"
HEADER = "third_party/blink/renderer/core/layout/forms/layout_text_control.h"
BOX = "third_party/blink/renderer/core/layout/layout_box.cc"

# family: unitsPerEm, advance of x, glyph box width; the same three for the bold face.
WIDTHS = {
    "arial": (2048, 1024, 5457, 2048, 1139, 5382),
    "bahnschrift": (2048, 1059, 4432, 2048, 1059, 4432),
    "calibri": (2048, 887, 3570, 2048, 941, 3648),
    "cambria": (2048, 990, 8893, 2048, 1076, 5084),
    "cambria math": (2048, 990, 8893, 2048, 990, 8893),
    "candara": (2048, 1032, 3243, 2048, 1055, 3392),
    "comic sans ms": (2048, 1209, 6564, 2048, 1209, 6562),
    "consolas": (2048, 1126, 2272, 2048, 1126, 2409),
    "constantia": (2048, 984, 3329, 2048, 1093, 3673),
    "corbel": (2048, 932, 3406, 2048, 1068, 3503),
    "courier new": (2048, 1229, 1524, 2048, 1229, 1830),
    "ebrima": (2048, 940, 4814, 2048, 1131, 5138),
    "franklin gothic medium": (2048, 904, 2680, 2048, 904, 2680),
    "gabriola": (4096, 1581, 18409, 4096, 1581, 18409),
    "gadugi": (2048, 940, 3079, 2048, 1131, 3229),
    "georgia": (2048, 1034, 2744, 2048, 1204, 3043),
    "impact": (2048, 888, 3159, 2048, 888, 3159),
    "ink free": (1000, 388, 1676, 1000, 388, 1676),
    "javanese text": (2048, 970, 8484, 2048, 970, 8484),
    "leelawadee ui": (2048, 940, 4785, 2048, 1131, 5317),
    "lucida console": (2048, 1234, 1291, 2048, 1234, 1291),
    "lucida sans unicode": (2048, 1256, 4094, 2048, 1256, 4094),
    "malgun gothic": (2048, 952, 4455, 2048, 1103, 4610),
    "microsoft himalaya": (2048, 686, 2925, 2048, 686, 2925),
    "microsoft jhenghei": (2048, 1002, 2929, 2048, 1087, 2811),
    "microsoft jhenghei ui": (2048, 1002, 2929, 2048, 1087, 2811),
    "microsoft new tai lue": (2048, 940, 2710, 2048, 1131, 2701),
    "microsoft phagspa": (2048, 940, 3898, 2048, 1131, 3979),
    "microsoft sans serif": (2048, 1024, 4205, 2048, 1024, 4205),
    "microsoft tai le": (2048, 940, 3269, 2048, 1131, 3485),
    "microsoft yahei": (2048, 1038, 2924, 2048, 1198, 2968),
    "microsoft yahei ui": (2048, 1038, 2924, 2048, 1198, 2968),
    "microsoft yi baiti": (2048, 764, 2120, 2048, 764, 2120),
    "mingliu-extb": (1024, 512, 1020, 1024, 512, 1020),
    "mingliu_hkscs-extb": (1024, 512, 1020, 1024, 512, 1020),
    "mongolian baiti": (2048, 1024, 2569, 2048, 1024, 2569),
    "ms gothic": (256, 128, 505, 256, 128, 505),
    "ms pgothic": (256, 118, 505, 256, 118, 505),
    "ms sans serif": (2048, 1024, 4205, 2048, 1024, 4205),
    "ms serif": (2048, 1024, 5354, 2048, 1024, 5239),
    "ms shell dlg": (2048, 1024, 4205, 2048, 1024, 4205),
    "ms shell dlg 2": (2048, 1014, 5021, 2048, 1238, 5927),
    "ms ui gothic": (256, 118, 505, 256, 118, 505),
    "mv boli": (2048, 996, 2940, 2048, 996, 2940),
    "myanmar text": (2048, 940, 6315, 2048, 1131, 6391),
    "nirmala ui": (2048, 940, 7533, 2048, 1131, 8140),
    "nsimsun": (256, 128, 258, 256, 128, 258),
    "palatino linotype": (2048, 1057, 3255, 2048, 1024, 3316),
    "pmingliu-extb": (1024, 481, 1020, 1024, 481, 1020),
    "segoe print": (2048, 1103, 3190, 2048, 1099, 3234),
    "segoe script": (2048, 1386, 3471, 2048, 1386, 3416),
    "segoe ui": (2048, 940, 5267, 2048, 1131, 5267),
    "segoe ui emoji": (2048, 940, 3291, 2048, 940, 3291),
    "segoe ui historic": (2048, 940, 11440, 2048, 940, 11440),
    "segoe ui symbol": (2048, 940, 5068, 2048, 940, 5068),
    "simsun": (256, 128, 258, 256, 128, 258),
    "simsun-extb": (256, 128, 274, 256, 128, 274),
    "sylfaen": (2048, 999, 3247, 2048, 999, 3247),
    "tahoma": (2048, 1014, 5021, 2048, 1238, 5927),
    "times new roman": (2048, 1024, 5354, 2048, 1024, 5239),
    "trebuchet ms": (2048, 1026, 3774, 2048, 1131, 4031),
    "verdana": (2048, 1212, 4265, 2048, 1370, 4622),
    "yu gothic": (2048, 1001, 4426, 2048, 1092, 4487),
    "yu gothic ui": (2048, 940, 4446, 2048, 1026, 4487),
    "sans serif collection": (1000, 529, 4979, 1000, 529, 4979),
}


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


ROWS = "".join(
    '    {"%s", %d, %d, %d, %d, %d, %d},\n' % ((family,) + numbers)
    for family, numbers in sorted(WIDTHS.items())
)

edit(
    CONTROL,
    '#include "third_party/blink/renderer/core/scroll/scrollbar_theme.h"\n'
    "\n"
    "namespace blink {\n"
    "\n"
    "namespace layout_text_control {\n",
    '#include "third_party/blink/renderer/core/scroll/scrollbar_theme.h"\n'
    '#include "base/proteus/proteus_config.h"\n'
    '#include "base/strings/string_util.h"\n'
    '#include "build/build_config.h"\n'
    '#include "third_party/blink/renderer/platform/fonts/proteus_font_filter.h"\n'
    "\n"
    "namespace blink {\n"
    "\n"
    "namespace layout_text_control {\n"
    "\n"
    "#if !BUILDFLAG(IS_WIN)\n"
    "namespace {\n"
    "\n"
    "// Proteus: see patch 0060. What Chrome on Windows makes a text field's width\n"
    "// from, read from Windows' own font files: unitsPerEm, the advance of x and\n"
    "// the glyph box's width, for the regular face and the bold one.\n"
    "struct ProteusFieldWidths {\n"
    "  const char* family;\n"
    "  int units;\n"
    "  int x_advance;\n"
    "  int box;\n"
    "  int bold_units;\n"
    "  int bold_x_advance;\n"
    "  int bold_box;\n"
    "};\n"
    "\n"
    "constexpr ProteusFieldWidths kProteusFieldWidths[] = {\n" + ROWS + "};\n"
    "\n"
    "}  // namespace\n"
    "#endif\n"
    "\n"
    "bool ProteusWindowsCharWidths(const ComputedStyle& style,\n"
    "                              float* average,\n"
    "                              float* largest) {\n"
    "#if BUILDFLAG(IS_WIN)\n"
    "  return false;\n"
    "#else\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  if (!proteus.active || proteus.mobile ||\n"
    '      !proteus.ua_data || proteus.ua_data->platform != "Windows") {\n'
    "    return false;\n"
    "  }\n"
    "  const FontDescription& description = style.GetFontDescription();\n"
    "  const AtomicString& first = description.Family().FamilyName();\n"
    "  if (first.empty()) {\n"
    "    return false;\n"
    "  }\n"
    "  std::string family = base::ToLowerASCII(first.Utf8());\n"
    "  // What Windows draws a generic family with.\n"
    '  if (family == "monospace" || family == "-webkit-monospace") {\n'
    '    family = "consolas";\n'
    '  } else if (family == "serif" || family == "-webkit-serif") {\n'
    '    family = "times new roman";\n'
    '  } else if (family == "sans-serif" || family == "-webkit-sans-serif") {\n'
    '    family = "arial";\n'
    "  } else if (ProteusIsFontFamilyHidden(first)) {\n"
    "    return false;\n"
    "  }\n"
    "  for (const ProteusFieldWidths& widths : kProteusFieldWidths) {\n"
    "    if (family != widths.family) {\n"
    "      continue;\n"
    "    }\n"
    "    const bool bold = description.Weight() >= FontSelectionValue(600);\n"
    "    const float size = description.ComputedSize();\n"
    "    *average = size * (bold ? widths.bold_x_advance : widths.x_advance) /\n"
    "               (bold ? widths.bold_units : widths.units);\n"
    "    *largest = roundf(size * (bold ? widths.bold_box : widths.box) /\n"
    "                      (bold ? widths.bold_units : widths.units));\n"
    "    return true;\n"
    "  }\n"
    "  return false;\n"
    "#endif\n"
    "}\n",
)

edit(
    CONTROL,
    "float GetAvgCharWidth(const ComputedStyle& style) {\n",
    "float GetAvgCharWidth(const ComputedStyle& style) {\n"
    "  // Proteus: see patch 0060.\n"
    "  float proteus_average = 0;\n"
    "  float proteus_largest = 0;\n"
    "  if (ProteusWindowsCharWidths(style, &proteus_average, &proteus_largest)) {\n"
    "    return std::max(proteus_average, roundf(proteus_average));\n"
    "  }\n",
)

edit(
    HEADER,
    "float GetAvgCharWidth(const ComputedStyle& style);\n",
    "float GetAvgCharWidth(const ComputedStyle& style);\n"
    "// Proteus: see patch 0060. The two numbers Chrome on Windows sizes a text field\n"
    "// from, for a Windows profile's font on another system; false when they are\n"
    "// the machine's.\n"
    "bool ProteusWindowsCharWidths(const ComputedStyle& style,\n"
    "                              float* average,\n"
    "                              float* largest);\n",
)

edit(
    BOX,
    "  if (layout_text_control::HasValidAvgCharWidth(*font)) {\n"
    "    max_char_width = font->PrimaryFont()->MaxCharWidth();\n"
    "  }\n",
    "  if (layout_text_control::HasValidAvgCharWidth(*font)) {\n"
    "    max_char_width = font->PrimaryFont()->MaxCharWidth();\n"
    "  }\n"
    "  // Proteus: see patch 0060.\n"
    "  float proteus_average = 0;\n"
    "  float proteus_largest = 0;\n"
    "  if (layout_text_control::ProteusWindowsCharWidths(\n"
    "          box.Style(), &proteus_average, &proteus_largest)) {\n"
    "    max_char_width = proteus_largest;\n"
    "  }\n",
)
