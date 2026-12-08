"""Applies the in-place edit of patch 0075 to a Chromium checkout: a Linux profile's
text fields are as wide on Windows as they are on Linux.

Patch 0060 gave a Windows profile on Linux the field widths of Windows. This is the
other way round. Chrome makes an <input> of 20 characters 19 times the font's
"average character width" wide plus the "largest", and a <textarea> its columns times
the average. Both systems take the largest from the font's glyph box, but the average
differs: Chrome on Windows measures the letter x, and Chrome on Linux takes the average
the font file states (FreeType's OS/2 xAvgCharWidth, or the box where there is none).
And a Linux profile on Windows draws with Windows' fonts, whose numbers are not those
of the Linux fonts the names stand for there.

So for a profile whose system is Linux, on Windows, the two numbers now come from a
table of the fonts a Linux profile claims, read from the font files of Ubuntu 24.04
Desktop (fonts-liberation 2.1.5, fonts-liberation-sans-narrow 1.07.6, fonts-dejavu-core
2.37, fonts-ubuntu 0.869, fonts-urw-base35 20200910, fonts-noto-core and
fonts-noto-mono 20201225; kernel/scripts/read-field-widths.py --linux reads it): the family the field's style names first, or what
Chrome on Linux draws it with. Chrome on Linux asks for Arial, Times New Roman and
"Monospace" for the generic families, and the font configuration answers Arial with
Liberation Sans, Times New Roman with Liberation Serif, Courier New with Liberation
Mono and Monospace with DejaVu Sans Mono (read with fc-match).

Checked with the Linux kernel and the fonts of every font package of Ubuntu 24.04
Desktop's manifest: the 24 families at 16 pixels regular and bold, at 13 pixels, and as
textareas (96 fields) were all as wide as the table says,
once rounded up to whole pixels as layout does. An Arial field of 16 pixels is 207 wide
there, and was 195 for a Linux profile on Windows; one without a font of its own (Arial
at 13.33 pixels) is 177.

Left as they are: names Chrome keeps out of this way of measuring by name (Helvetica,
Times, Courier: it measures the digit zero for those everywhere), a family the profile
does not have, families not in the table, a slanted face (the upright's numbers), and
the Android profile, whose phone has not been read for it.
usage: 0075_field_widths_of_linux_fonts.py <chromium-src-dir>   (after 0060)"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
CONTROL = "third_party/blink/renderer/core/layout/forms/layout_text_control.cc"

# family: unitsPerEm, the average width of OS/2, glyph box width; the same three for
# the bold face (the regular's again where Ubuntu has no bold face of the family, or
# where the bold is drawn from a variable font, whose OS/2 table is the regular's).
WIDTHS = {
    "c059": (1000, 670, 1335, 1000, 708, 1396),
    "d050000l": (1000, 673, 982, 1000, 673, 982),
    "dejavu sans": (2048, 1038, 5763, 2048, 1173, 6235),
    "dejavu sans mono": (2048, 1233, 2614, 2048, 1233, 2414),
    "dejavu serif": (2048, 1050, 5888, 2048, 1159, 5509),
    "liberation mono": (2048, 1229, 2508, 2048, 1229, 2414),
    "liberation sans": (2048, 1187, 3780, 2048, 1248, 3658),
    "liberation sans narrow": (2048, 1033, 2390, 2048, 1070, 2358),
    "liberation serif": (2048, 1124, 3732, 2048, 1180, 3867),
    "nimbus mono ps": (1000, 600, 922, 1000, 600, 922),
    "nimbus roman": (1000, 629, 1168, 1000, 651, 1247),
    "nimbus sans": (1000, 639, 1242, 1000, 660, 1257),
    "noto mono": (2048, 1229, 1627, 2048, 1229, 1627),
    "noto sans": (1000, 577, 3421, 1000, 614, 3444),
    "noto sans mono": (1000, 645, 2416, 1000, 645, 2436),
    "noto serif": (1000, 595, 3490, 1000, 631, 3521),
    "p052": (1000, 653, 1246, 1000, 661, 1267),
    "ubuntu": (1000, 598, 1477, 1000, 598, 1477),
    "ubuntu mono": (1000, 560, 1084, 1000, 560, 1084),
    "ubuntu sans": (1000, 593, 1477, 1000, 593, 1477),
    "ubuntu sans mono": (1000, 560, 942, 1000, 560, 942),
    "urw bookman": (1000, 680, 1454, 1000, 707, 1540),
    "urw gothic": (1000, 642, 1295, 1000, 647, 1392),
    "z003": (1000, 593, 1293, 1000, 593, 1293),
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
    "}  // namespace\n"
    "#endif\n"
    "\n"
    "bool ProteusWindowsCharWidths(const ComputedStyle& style,\n",
    "}  // namespace\n"
    "#endif\n"
    "\n"
    "#if BUILDFLAG(IS_WIN)\n"
    "namespace {\n"
    "\n"
    "// Proteus: see patch 0075. What Chrome on Linux makes a text field's width\n"
    "// from, read from the font files of Ubuntu 24.04: unitsPerEm, the average\n"
    "// width the OS/2 table states and the glyph box's width, for the regular\n"
    "// face and the bold one.\n"
    "struct ProteusLinuxFieldWidths {\n"
    "  const char* family;\n"
    "  int units;\n"
    "  int average;\n"
    "  int box;\n"
    "  int bold_units;\n"
    "  int bold_average;\n"
    "  int bold_box;\n"
    "};\n"
    "\n"
    "constexpr ProteusLinuxFieldWidths kProteusLinuxFieldWidths[] = {\n" + ROWS + "};\n"
    "\n"
    "// The two numbers Chrome on Linux sizes a field from, for a Linux profile on\n"
    "// Windows; false when they are the machine's.\n"
    "bool ProteusLinuxCharWidths(const ComputedStyle& style,\n"
    "                            float* average,\n"
    "                            float* largest) {\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  if (!proteus.active || proteus.mobile ||\n"
    '      !proteus.ua_data || proteus.ua_data->platform != "Linux") {\n'
    "    return false;\n"
    "  }\n"
    "  const FontDescription& description = style.GetFontDescription();\n"
    "  const AtomicString& first = description.Family().FamilyName();\n"
    "  if (first.empty()) {\n"
    "    return false;\n"
    "  }\n"
    "  std::string family = base::ToLowerASCII(first.Utf8());\n"
    "  // What Chrome on Linux asks for, and the font configuration answers with.\n"
    '  if (family == "sans-serif" || family == "-webkit-sans-serif" ||\n'
    '      family == "arial") {\n'
    '    family = "liberation sans";\n'
    '  } else if (family == "serif" || family == "-webkit-serif" ||\n'
    '             family == "times new roman") {\n'
    '    family = "liberation serif";\n'
    '  } else if (family == "courier new") {\n'
    '    family = "liberation mono";\n'
    '  } else if (family == "monospace" || family == "-webkit-monospace") {\n'
    '    family = "dejavu sans mono";\n'
    "  } else if (ProteusIsFontFamilyHidden(first)) {\n"
    "    return false;\n"
    "  }\n"
    "  for (const ProteusLinuxFieldWidths& widths : kProteusLinuxFieldWidths) {\n"
    "    if (family != widths.family) {\n"
    "      continue;\n"
    "    }\n"
    "    const bool bold = description.Weight() >= FontSelectionValue(600);\n"
    "    const float size = description.ComputedSize();\n"
    "    *average = size * (bold ? widths.bold_average : widths.average) /\n"
    "               (bold ? widths.bold_units : widths.units);\n"
    "    *largest = roundf(size * (bold ? widths.bold_box : widths.box) /\n"
    "                      (bold ? widths.bold_units : widths.units));\n"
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
    "  return false;\n"
    "#else\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n",
    "#if BUILDFLAG(IS_WIN)\n"
    "  // Proteus: see patch 0075.\n"
    "  return ProteusLinuxCharWidths(style, average, largest);\n"
    "#else\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n",
)
