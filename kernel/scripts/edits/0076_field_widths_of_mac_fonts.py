"""Applies the in-place edit of patch 0076 to a Chromium checkout: a Mac profile's text
fields are as wide on Windows and Linux as they are on a Mac.

Chrome makes an <input> of 20 characters 19 times the font's "average character width"
wide plus the "largest", and a <textarea> its columns times the average (patches 0060
and 0075). A Mac computes both a third way: the average is the advance of the letter x
(rounded up when its fraction is a half or more, as on Windows), and the largest is the
font's ascent, rounded to a pixel, where Windows and Linux take the width of the glyph
box. For Times and Helvetica the Mac adds 15% of the line's height to that ascent, as
Safari does. The font's size is taken in 64ths of a pixel (13.333 is 13.328). An Arial
field of 16 pixels is then 166 wide on a Mac, and was 195 for a Mac profile on Windows,
whose box is 43 pixels where the Mac's ascent is 14.

So for a profile whose system is macOS, on Windows or Linux, the two numbers now come
from a table of the Mac's fonts, made from two readings of the reading page
(docs/reading.html) in Chrome 158 on macOS on an Apple M3 Ultra, donated 2026-12-09: the
advance of x and the ascent were fitted to the widths of each font's input and textarea
at 10, 12, 13.333, 14, 16, 20, 24 and 1000 pixels, regular and bold. Where the font is one
Windows has too (Arial, Georgia, Verdana, Tahoma, Trebuchet MS, Courier New, Times New
Roman, Comic Sans MS, Impact) the table holds the file's own units, which the Mac's widths
agree with. The generic families are drawn as a Mac draws them: sans-serif with
Helvetica, serif with Times (their ascents, with the 15%: 0.77 and 0.23 of the em,
0.75 and 0.25), monospace with Menlo. system-ui, the Mac's own font, changes its
proportions with its size (its optical sizes and tracking): it has a row for each size
read, and the sizes between take the straight line between them. A field without a font
of its own is Arial at 13.33 pixels on this kernel and system-ui on a Mac; both are 145
wide there.

Checked against the readings: 368 fields of 23 families and the system font, all as wide
as the table says but two of Helvetica Neue bold (at 10 and 13.333 pixels, a pixel
narrower), whose ascent the Mac rounds in a way no single number fits.

Left as they are: names Chrome measures by the digit zero everywhere (Helvetica, Times,
Courier, Geneva, Gill Sans, Lucida Grande, Monaco, American Typewriter: the stand-ins
have the zero's advance), a family the profile does not have, families not in the table,
a slanted face (the upright's numbers), and iPhone profiles, whose phone has not been
read for it.
usage: 0076_field_widths_of_mac_fonts.py <chromium-src-dir>   (after 0075)"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
CONTROL = "third_party/blink/renderer/core/layout/forms/layout_text_control.cc"

# family: units per em, advance of x, ascent, descent; the same four for the bold face.
# A font's own units where they are known, millionths of the em where they were fitted.
# The descent is there only for the faces the Mac adds 15% of the line to the ascent
# of (Times and Helvetica, drawing serif and sans-serif); 0 elsewhere.
WIDTHS = {
    "andale mono": (1000000, 600075, 906990, 0, 1000000, 600075, 906990, 0),
    "arial": (2048, 1024, 1854, 0, 2048, 1139, 1854, 0),
    "avenir": (1000000, 481884, 1000000, 0, 1000000, 555750, 1000000, 0),
    "avenir next": (1000000, 483970, 1000000, 0, 1000000, 593993, 999500, 0),
    "baskerville": (1000000, 479025, 897990, 0, 1000000, 531250, 896160, 0),
    "comic sans ms": (2048, 1209, 2257, 0, 2048, 1209, 2257, 0),
    "courier new": (2048, 1229, 1705, 0, 2048, 1229, 1705, 0),
    "didot": (1000000, 480750, 941000, 0, 1000000, 499750, 969120, 0),
    "futura": (1000000, 558126, 1038990, 0, 1000000, 741750, 1038990, 0),
    "georgia": (2048, 1034, 1878, 0, 2048, 1204, 1878, 0),
    "helvetica neue": (1000000, 517929, 951990, 0, 1000000, 536750, 975000, 0),
    "impact": (2048, 888, 2066, 0, 2048, 888, 2066, 0),
    "menlo": (1000000, 602067, 927000, 0, 1000000, 602067, 927000, 0),
    "optima": (1000000, 499750, 919000, 0, 1000000, 499750, 921000, 0),
    "palatino": (1000000, 516126, 823000, 0, 1000000, 499750, 823000, 0),
    "tahoma": (2048, 1014, 2049, 0, 2048, 1238, 2049, 0),
    "times new roman": (2048, 1024, 1825, 0, 2048, 1024, 1825, 0),
    "trebuchet ms": (2048, 1026, 1923, 0, 2048, 1131, 1923, 0),
    "verdana": (2048, 1212, 2059, 0, 2048, 1370, 2059, 0),
    "(sans-serif)": (2048, 1024, 1577, 471, 2048, 1139, 1577, 471),
    "(serif)": (2048, 1024, 1536, 512, 2048, 1024, 1536, 512),
}

# system-ui by size: the size in pixels, then the advance of x and the ascent in
# millionths of the em, regular and bold.
SYSTEM_UI = [
    (0, 523500, 966000, 580000, 967000),
    (16, 523500, 966000, 580000, 967000),
    (20, 511250, 966000, 568000, 967000),
    (24, 478600, 966000, 530000, 967000),
    (1000, 468280, 966000, 528000, 967000),
]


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
    '    {"%s", %d, %d, %d, %d, %d, %d, %d, %d},\n' % ((family,) + numbers)
    for family, numbers in sorted(WIDTHS.items())
)
SYSTEM_ROWS = "".join(
    "    {%d, %d, %d, %d, %d},\n" % row for row in SYSTEM_UI
)

edit(
    CONTROL,
    "  return false;\n"
    "}\n"
    "\n"
    "}  // namespace\n"
    "#endif\n"
    "\n"
    "bool ProteusWindowsCharWidths(const ComputedStyle& style,\n",
    "  return false;\n"
    "}\n"
    "\n"
    "}  // namespace\n"
    "#endif\n"
    "\n"
    "#if !BUILDFLAG(IS_MAC)\n"
    "namespace {\n"
    "\n"
    "// Proteus: see patch 0076. What Chrome on a Mac makes a text field's width\n"
    "// from: units per em, the advance of x, the ascent and (for the faces a Mac\n"
    "// adds 15% of the line to the ascent of) the descent, regular and bold.\n"
    "struct ProteusMacFieldWidths {\n"
    "  const char* family;\n"
    "  int units;\n"
    "  int x_advance;\n"
    "  int ascent;\n"
    "  int descent;\n"
    "  int bold_units;\n"
    "  int bold_x_advance;\n"
    "  int bold_ascent;\n"
    "  int bold_descent;\n"
    "};\n"
    "\n"
    "constexpr ProteusMacFieldWidths kProteusMacFieldWidths[] = {\n" + ROWS + "};\n"
    "\n"
    "// The Mac's system font by size, in millionths of the em: the advance of x and\n"
    "// the ascent, regular and bold. Sizes between take the line between rows.\n"
    "struct ProteusMacSystemFontWidths {\n"
    "  int size;\n"
    "  int x_advance;\n"
    "  int ascent;\n"
    "  int bold_x_advance;\n"
    "  int bold_ascent;\n"
    "};\n"
    "\n"
    "constexpr ProteusMacSystemFontWidths kProteusMacSystemFontWidths[] = {\n"
    + SYSTEM_ROWS
    + "};\n"
    "\n"
    "// The two numbers Chrome on a Mac sizes a field from, for a Mac profile on\n"
    "// another system; false when they are the machine's. The largest is the\n"
    "// ascent there, or the average where that is wider.\n"
    "bool ProteusMacCharWidths(const ComputedStyle& style,\n"
    "                          float* average,\n"
    "                          float* largest) {\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  if (!proteus.active || proteus.mobile ||\n"
    '      !proteus.ua_data || proteus.ua_data->platform != "macOS") {\n'
    "    return false;\n"
    "  }\n"
    "  const FontDescription& description = style.GetFontDescription();\n"
    "  const AtomicString& first = description.Family().FamilyName();\n"
    "  if (first.empty()) {\n"
    "    return false;\n"
    "  }\n"
    "  const bool bold = description.Weight() >= FontSelectionValue(600);\n"
    "  // A Mac takes the size in 64ths of a pixel.\n"
    "  const float size = floorf(description.ComputedSize() * 64) / 64;\n"
    "  std::string family = base::ToLowerASCII(first.Utf8());\n"
    '  if (family == "system-ui") {\n'
    "    const ProteusMacSystemFontWidths* below = &kProteusMacSystemFontWidths[0];\n"
    "    const ProteusMacSystemFontWidths* above = below;\n"
    "    for (const ProteusMacSystemFontWidths& row : kProteusMacSystemFontWidths) {\n"
    "      above = &row;\n"
    "      if (row.size >= size) {\n"
    "        break;\n"
    "      }\n"
    "      below = &row;\n"
    "    }\n"
    "    float part = 0;\n"
    "    if (above->size > below->size) {\n"
    "      part = std::clamp((size - below->size) / (above->size - below->size),\n"
    "                        0.0f, 1.0f);\n"
    "    }\n"
    "    const float x =\n"
    "        bold ? below->bold_x_advance +\n"
    "                   part * (above->bold_x_advance - below->bold_x_advance)\n"
    "             : below->x_advance + part * (above->x_advance - below->x_advance);\n"
    "    const float ascent =\n"
    "        bold ? below->bold_ascent +\n"
    "                   part * (above->bold_ascent - below->bold_ascent)\n"
    "             : below->ascent + part * (above->ascent - below->ascent);\n"
    "    *average = size * x / 1000000;\n"
    "    *largest = std::max(*average, roundf(size * ascent / 1000000));\n"
    "    return true;\n"
    "  }\n"
    "  // What a Mac draws the generic families with.\n"
    '  if (family == "sans-serif" || family == "-webkit-sans-serif") {\n'
    '    family = "(sans-serif)";\n'
    '  } else if (family == "serif" || family == "-webkit-serif") {\n'
    '    family = "(serif)";\n'
    '  } else if (family == "monospace" || family == "-webkit-monospace") {\n'
    '    family = "menlo";\n'
    "  } else if (ProteusIsFontFamilyHidden(first)) {\n"
    "    return false;\n"
    "  }\n"
    "  for (const ProteusMacFieldWidths& widths : kProteusMacFieldWidths) {\n"
    "    if (family != widths.family) {\n"
    "      continue;\n"
    "    }\n"
    "    const float units = bold ? widths.bold_units : widths.units;\n"
    "    *average = size * (bold ? widths.bold_x_advance : widths.x_advance) / units;\n"
    "    float ascent =\n"
    "        roundf(size * (bold ? widths.bold_ascent : widths.ascent) / units);\n"
    "    const int descent_units = bold ? widths.bold_descent : widths.descent;\n"
    "    if (descent_units) {\n"
    "      // As Safari does for Times and Helvetica.\n"
    "      const float descent = roundf(size * descent_units / units);\n"
    "      ascent += floorf((ascent + descent) * 0.15f + 0.5f);\n"
    "    }\n"
    "    *largest = std::max(*average, ascent);\n"
    "    return true;\n"
    "  }\n"
    "  return false;\n"
    "}\n"
    "\n"
    "}  // namespace\n"
    "#endif\n"
    "\n"
    "bool ProteusWindowsCharWidths(const ComputedStyle& style,\n",
)

edit(
    CONTROL,
    "#if BUILDFLAG(IS_WIN)\n"
    "  // Proteus: see patch 0075.\n"
    "  return ProteusLinuxCharWidths(style, average, largest);\n",
    "#if !BUILDFLAG(IS_MAC)\n"
    "  // Proteus: see patch 0076.\n"
    "  if (ProteusMacCharWidths(style, average, largest)) {\n"
    "    return true;\n"
    "  }\n"
    "#endif\n"
    "#if BUILDFLAG(IS_WIN)\n"
    "  // Proteus: see patch 0075.\n"
    "  return ProteusLinuxCharWidths(style, average, largest);\n",
)
