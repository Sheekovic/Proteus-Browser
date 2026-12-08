"""Applies the in-place edit of patch 0068 to a Chromium checkout: a Mac profile run
without a window has the bars of a Mac's window.

Patch 0042 gives a profile without a window the bars a real window has around the
page, as they were measured on Windows: a sixteenth of an inch of frame on each side
and the tabs and address bar above (16 by 95 at the smallest scale). A page reads them
as outerWidth - innerWidth and outerHeight - innerHeight. Google Chrome 158 on a Mac
(macOS 26.6) reads 0 by 87: a Mac's window has no frame at its sides or below, and its
tabs and toolbar are 87 points high whatever the screen's scale. A Mac profile now
has those.
usage: 0068_mac_window_bars.py <chromium-src-dir>   (after 0042)"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
WINDOW_CC = "third_party/blink/renderer/core/frame/local_dom_window.cc"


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
    WINDOW_CC,
    "static gfx::Size ProteusWindowBars(float ratio) {\n"
    "  return ratio < 1.25f",
    "static gfx::Size ProteusWindowBars(float ratio) {\n"
    "  // Proteus: see patch 0068. A Mac's window: no frame, 87 points of tabs and\n"
    "  // toolbar.\n"
    "  if (base::proteus::GetConfig().navigator_platform.starts_with(\"Mac\")) {\n"
    "    return gfx::Size(0, 87);\n"
    "  }\n"
    "  return ratio < 1.25f",
)
