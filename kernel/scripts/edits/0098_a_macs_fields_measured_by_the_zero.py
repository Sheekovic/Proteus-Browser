"""Applies the in-place edit of patch 0098 to a Chromium checkout: a Mac profile's text
field in American Typewriter, Geneva, Gill Sans or Lucida Grande is as wide as on a Mac.

Chrome measures some families' fields by the digit zero rather than the font's average
width (kFontFamiliesWithInvalidCharWidth): a field of 20 characters is 20 zeros wide,
rounded up to a pixel, an <input> and a <textarea> alike. Patch 0076 left them to the
stand-in font, whose zero was taken to be the Mac's. For Helvetica, Times, Courier and
Monaco it is; for these four it is not. Read in Chrome 158 on macOS 26 (four readings
of an Apple M3 Ultra, donated 2026-12-09), at 16 pixels, a Mac profile on Windows:

  American Typewriter  zero 10.192, bold 10.48    fields 204 and 210, profile 193
  Geneva               zero 10.664 (no bold)      fields 214,         profile 180 and 184
  Gill Sans            zero 8, bold 9.508         fields 160 and 191, profile 163
  Lucida Grande        zero 10.117, bold 10.555   fields 203 and 212, profile 163

A Mac's advances are not hinted: the zero is the font's units at any size. They are
637 and 655 of 1000, 1365 of 2048, 1024 and 1217 of 2048, 1295 and 1351 of 2048, each
giving the width read to the thousandth. For a Mac profile that has the family the
field is now 20 of those zeros, as the Mac's, without the rounding up of an average
(Geneva's 10.664 is not 11). A family the profile lacks is left to patch 0094.
usage: 0098_a_macs_fields_measured_by_the_zero.py <chromium-src-dir>   (after 0094)"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
CONTROL = "third_party/blink/renderer/core/layout/forms/layout_text_control.cc"

# family: units per em, the advance of the digit zero, regular and bold.
ZEROS = {
    "american typewriter": (1000, 637, 655),
    "geneva": (2048, 1365, 1365),
    "gill sans": (2048, 1024, 1217),
    "lucida grande": (2048, 1295, 1351),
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


ROWS = "".join('    {"%s", %d, %d, %d},\n' % ((family,) + numbers) for family, numbers in sorted(ZEROS.items()))

edit(
    CONTROL,
    "float GetAvgCharWidth(const ComputedStyle& style) {\n"
    "  // Proteus: see patch 0060.\n",
    "#if !BUILDFLAG(IS_MAC)\n"
    "namespace {\n"
    "\n"
    "// Proteus: see patch 0098. The Mac's digit zero, in units per em, regular and\n"
    "// bold, for families Chrome measures a field of by the zero.\n"
    "struct ProteusMacZeroWidth {\n"
    "  const char* family;\n"
    "  int units;\n"
    "  int zero;\n"
    "  int bold_zero;\n"
    "};\n"
    "\n"
    "constexpr ProteusMacZeroWidth kProteusMacZeroWidths[] = {\n" + ROWS + "};\n"
    "\n"
    "// The width of the Mac's zero for a Mac profile on another system, in a family\n"
    "// of the table the profile has; false in any other case.\n"
    "bool ProteusMacZero(const ComputedStyle& style, float* width) {\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  if (!proteus.active || proteus.mobile ||\n"
    '      !proteus.ua_data || proteus.ua_data->platform != "macOS") {\n'
    "    return false;\n"
    "  }\n"
    "  const FontDescription& description = style.GetFontDescription();\n"
    "  const AtomicString& first = description.Family().FamilyName();\n"
    "  if (first.empty() || ProteusIsFontFamilyHidden(first)) {\n"
    "    return false;\n"
    "  }\n"
    "  const std::string family = base::ToLowerASCII(first.Utf8());\n"
    "  for (const ProteusMacZeroWidth& row : kProteusMacZeroWidths) {\n"
    "    if (family != row.family) {\n"
    "      continue;\n"
    "    }\n"
    "    const bool bold = description.Weight() >= FontSelectionValue(600);\n"
    "    // A Mac takes the size in 64ths of a pixel (patch 0076).\n"
    "    const float size = floorf(description.ComputedSize() * 64) / 64;\n"
    "    *width = size * (bold ? row.bold_zero : row.zero) / row.units;\n"
    "    return true;\n"
    "  }\n"
    "  return false;\n"
    "}\n"
    "\n"
    "}  // namespace\n"
    "#endif\n"
    "\n"
    "float GetAvgCharWidth(const ComputedStyle& style) {\n"
    "#if !BUILDFLAG(IS_MAC)\n"
    "  // Proteus: see patch 0098. The zero as it is: not rounded up as an average.\n"
    "  float proteus_zero = 0;\n"
    "  if (ProteusMacZero(style, &proteus_zero)) {\n"
    "    return proteus_zero;\n"
    "  }\n"
    "#endif\n"
    "  // Proteus: see patch 0060.\n",
)
