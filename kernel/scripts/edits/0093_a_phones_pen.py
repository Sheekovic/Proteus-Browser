"""Applies the in-place edit of patch 0093 to a Chromium checkout: a phone with a pen
has a fine pointer among its pointers.

A Galaxy S26 Ultra has an S Pen besides its touch screen, and its Chrome says so:
(any-pointer: fine) matches there, (pointer: fine) does not (the screen is the
primary pointer). A Galaxy Z Fold7, without one, matches neither. An Android profile
of either matched neither, as its touch screen is all a phone profile had.

A phone profile whose phone has a pen ("pen" in its mobile settings) now has a fine
pointer among the available ones (media_values.cc), and the rest as before.
usage: 0093_a_phones_pen.py <chromium-src-dir>"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
MEDIA = "third_party/blink/renderer/core/css/media_values.cc"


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
    MEDIA,
    "int MediaValues::CalculateAvailablePointerTypes(LocalFrame* frame) {\n"
    "  DCHECK(frame);\n"
    "  DCHECK(frame->GetSettings());\n"
    "  return frame->GetSettings()->GetAvailablePointerTypes();\n"
    "}\n",
    "int MediaValues::CalculateAvailablePointerTypes(LocalFrame* frame) {\n"
    "  DCHECK(frame);\n"
    "  DCHECK(frame->GetSettings());\n"
    "  // Proteus: see patch 0093. A phone's pen is a fine pointer.\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  if (proteus.active && proteus.mobile && proteus.mobile_pen) {\n"
    "    return frame->GetSettings()->GetAvailablePointerTypes() |\n"
    "           static_cast<int>(mojom::blink::PointerType::kPointerFineType);\n"
    "  }\n"
    "  return frame->GetSettings()->GetAvailablePointerTypes();\n"
    "}\n",
)
