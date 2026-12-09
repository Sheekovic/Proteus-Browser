"""Applies the in-place edit of patch 0076 to a Chromium checkout: a Mac profile's text
fields are as wide on Windows and Linux as they are on a Mac.

Chrome makes an <input> of 20 characters 19 times the font's "average character width"
wide plus the "largest", and a <textarea> its columns times the average (patches 0060
and 0075). A Mac computes both a third way: the average is the advance of the letter x
(rounded up when its fraction is a half or more, as on Windows), and the largest is the
font's ascent, rounded to a pixel, where Windows and Linux take the width of the glyph
box. An Arial field of 16 pixels is then 166 wide on a Mac, and was 195 for a Mac profile
on Windows, whose box is 43 pixels where the Mac's ascent is 14.

So for a profile whose system is macOS, on Windows or Linux, the two numbers now come
from a table of the Mac's fonts, read by the reading page (docs/reading.html) in Chrome
158 on macOS on an Apple M3 Ultra, donated 2026-12-09: the advance of x, measured, and the
ascent, from the field's own width. Where the font is one Windows has too (Arial,
Georgia, Verdana, Tahoma, Trebuchet MS, Courier New, Times New Roman, Comic Sans MS,
Impact), the Mac draws it with the same numbers as the file on Windows, the ascent being
hhea's: all 18 faces agree with the reading, so the table holds the file's own units.
Menlo is DejaVu Sans Mono's drawing, whose units are known too. For the rest
(Helvetica Neue, Avenir, Avenir Next, Futura, Optima, Palatino, Baskerville, Didot,
Andale Mono, system-ui, and the generic serif and sans-serif, which a Mac draws with
Times and Helvetica) the table has the 16 pixel reading; other sizes take its
proportion, which may round a pixel off at some sizes until a reading of more sizes
(the page's fieldWidthsBySize) replaces it. Generic families as a Mac draws them:
sans-serif with Helvetica, serif with Times, monospace with Menlo. A field without a
font of its own is Arial at 13.33 pixels on this kernel and system-ui on a Mac; both are
145 wide there.

The formula was checked against all 66 fields of the reading (33 families, regular and
bold, at 16 pixels, input and textarea): every one as wide as it says.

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

# family: units per em, advance of x, ascent; the same three for the bold face. A font's
# own units where they are known; 16000 where the numbers are the reading's, in
# thousandths of a pixel at 16 pixels.
WIDTHS = {
    "andale mono": (16000, 9602, 15000, 16000, 9602, 15000),
    "arial": (2048, 1024, 1854, 2048, 1139, 1854),
    "avenir": (16000, 7712, 16000, 16000, 8896, 16000),
    "avenir next": (16000, 7744, 16000, 16000, 9504, 16000),
    "baskerville": (16000, 7664, 14000, 16000, 8500, 14000),
    "comic sans ms": (2048, 1209, 2257, 2048, 1209, 2257),
    "courier new": (2048, 1229, 1705, 2048, 1229, 1705),
    "didot": (16000, 7696, 15000, 16000, 8000, 16000),
    "futura": (16000, 8930, 17000, 16000, 11872, 17000),
    "georgia": (2048, 1034, 1878, 2048, 1204, 1878),
    "helvetica neue": (16000, 8288, 15000, 16000, 8592, 16000),
    "impact": (2048, 888, 2066, 2048, 888, 2066),
    "menlo": (2048, 1233, 1901, 2048, 1233, 1901),
    "optima": (16000, 8000, 15000, 16000, 8000, 15000),
    "palatino": (16000, 8258, 13000, 16000, 8000, 13000),
    "tahoma": (2048, 1014, 2049, 2048, 1238, 2049),
    "times new roman": (2048, 1024, 1825, 2048, 1024, 1825),
    "trebuchet ms": (2048, 1026, 1923, 2048, 1131, 1923),
    "verdana": (2048, 1212, 2059, 2048, 1370, 2059),
    # Generic families and the system font, as a Mac draws them.
    "(sans-serif)": (16000, 8000, 14000, 16000, 8898, 14000),
    "(serif)": (16000, 8000, 14000, 16000, 8000, 14000),
    "(system-ui)": (16000, 8375, 15000, 16000, 9275, 15000),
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
    "// from: units per em, the advance of x and the ascent, for the regular face\n"
    "// and the bold one.\n"
    "struct ProteusMacFieldWidths {\n"
    "  const char* family;\n"
    "  int units;\n"
    "  int x_advance;\n"
    "  int ascent;\n"
    "  int bold_units;\n"
    "  int bold_x_advance;\n"
    "  int bold_ascent;\n"
    "};\n"
    "\n"
    "constexpr ProteusMacFieldWidths kProteusMacFieldWidths[] = {\n" + ROWS + "};\n"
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
    "  std::string family = base::ToLowerASCII(first.Utf8());\n"
    "  // What a Mac draws the generic families and its system font with.\n"
    '  if (family == "sans-serif" || family == "-webkit-sans-serif") {\n'
    '    family = "(sans-serif)";\n'
    '  } else if (family == "serif" || family == "-webkit-serif") {\n'
    '    family = "(serif)";\n'
    '  } else if (family == "monospace" || family == "-webkit-monospace") {\n'
    '    family = "menlo";\n'
    '  } else if (family == "system-ui") {\n'
    '    family = "(system-ui)";\n'
    "  } else if (ProteusIsFontFamilyHidden(first)) {\n"
    "    return false;\n"
    "  }\n"
    "  for (const ProteusMacFieldWidths& widths : kProteusMacFieldWidths) {\n"
    "    if (family != widths.family) {\n"
    "      continue;\n"
    "    }\n"
    "    const bool bold = description.Weight() >= FontSelectionValue(600);\n"
    "    const float size = description.ComputedSize();\n"
    "    const float units = bold ? widths.bold_units : widths.units;\n"
    "    *average = size * (bold ? widths.bold_x_advance : widths.x_advance) / units;\n"
    "    *largest = std::max(\n"
    "        *average,\n"
    "        roundf(size * (bold ? widths.bold_ascent : widths.ascent) / units));\n"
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
