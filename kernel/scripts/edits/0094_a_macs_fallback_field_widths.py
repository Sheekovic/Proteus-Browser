"""Applies the in-place edit of patch 0094 to a Chromium checkout: a Mac profile's text
field in a font the Mac does not have is as wide as on the Mac.

Patch 0076 sizes a Mac profile's text fields from a table of the Mac's fonts, by the
first family the field names; a family the profile does not have left the field to
this machine's way. A Mac draws such a field with its standard font, Times, and
sizes it so (with Safari's 15% on Times' ascent): read in Chrome 158 on macOS, a field
in -apple-system (a name Safari has and Chrome does not) or "SF Pro" (the system font's
name, which a page cannot ask for) is 166 wide, its textarea 160: Times' x of 8 and
its ascent of 14. A Mac profile on Windows had 194, the box of the font the machine
fell back to.

The family is now the first of the field's list the profile has, as the font the Mac
draws with is; where it has none, the Mac's Times.
usage: 0094_a_macs_fallback_field_widths.py <chromium-src-dir>   (after 0076)"""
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
    "  } else if (family == \"monospace\" || family == \"-webkit-monospace\") {\n"
    "    family = \"menlo\";\n"
    "  } else if (ProteusIsFontFamilyHidden(first)) {\n"
    "    return false;\n"
    "  }\n",
    "  } else if (family == \"monospace\" || family == \"-webkit-monospace\") {\n"
    "    family = \"menlo\";\n"
    "  } else if (ProteusIsFontFamilyHidden(first)) {\n"
    "    // Proteus: see patch 0094. The first family of the list the profile has,\n"
    "    // as the Mac draws with; none, the Mac's standard font, Times.\n"
    "    family = \"(serif)\";\n"
    "    for (const FontFamily* item = description.Family().Next(); item;\n"
    "         item = item->Next()) {\n"
    "      const AtomicString& name = item->FamilyName();\n"
    "      if (name.empty() || ProteusIsFontFamilyHidden(name)) {\n"
    "        continue;\n"
    "      }\n"
    "      const std::string next = base::ToLowerASCII(name.Utf8());\n"
    "      if (next == \"sans-serif\" || next == \"-webkit-sans-serif\") {\n"
    "        family = \"(sans-serif)\";\n"
    "      } else if (next == \"serif\" || next == \"-webkit-serif\") {\n"
    "        family = \"(serif)\";\n"
    "      } else if (next == \"monospace\" || next == \"-webkit-monospace\") {\n"
    "        family = \"menlo\";\n"
    "      } else if (next == \"system-ui\") {\n"
    "        // Its numbers change with the size, as above: left to the machine.\n"
    "        return false;\n"
    "      } else {\n"
    "        family = next;\n"
    "      }\n"
    "      break;\n"
    "    }\n"
    "  }\n",
)
