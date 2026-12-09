"""Applies the in-place edit of patch 0082 to a Chromium checkout: a Mac profile has the
bars of a Mac's window in a window too.

A page reads the bars around it as outerWidth - innerWidth and outerHeight -
innerHeight, and finds where the page begins in its window from a mouse event's
screenX - clientX. Patch 0068 gave a Mac profile run without a window the bars of a
Mac's window (no frame at the sides or below, 87 points of tabs and toolbar, as
Google Chrome 158 read on macOS 26.6), but in a window on Windows it had Windows' own:
a frame of 16 across and 95 above and below together at the smallest scale, which no
Mac has. A Mac profile on a machine that is not a Mac now reads a Mac's bars in a
window as well. The window itself is drawn as this machine draws it.
usage: 0082_a_macs_window_in_a_window.py <chromium-src-dir>   (after 0068)"""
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


# 1. Whether a page reads a Mac's bars whatever this machine's are.
edit(
    WINDOW_CC,
    "static gfx::Size ProteusWindowBars(float ratio) {\n",
    "// Proteus: see patch 0082. A Mac profile on a machine that is not a Mac reads\n"
    "// the bars of a Mac's window in a window too.\n"
    "static bool ProteusMacBars() {\n"
    "#if BUILDFLAG(IS_MAC)\n"
    "  return false;\n"
    "#else\n"
    "  const base::proteus::Config& config = base::proteus::GetConfig();\n"
    "  return !config.mobile && config.navigator_platform.starts_with(\"Mac\");\n"
    "#endif\n"
    "}\n"
    "\n"
    "static gfx::Size ProteusWindowBars(float ratio) {\n",
)

# 2. Where the page begins in its window.
edit(
    WINDOW_CC,
    "  if (ProteusWithoutWindow()) {\n"
    "    const gfx::Size bars = ProteusWindowBars(\n",
    "  if (ProteusWithoutWindow() || ProteusMacBars()) {\n"
    "    const gfx::Size bars = ProteusWindowBars(\n",
)

# 3. The window's size.
edit(
    WINDOW_CC,
    "  const bool without_window = ProteusWithoutWindow();\n"
    "  if (view.IsEmpty() || (scale == 1 && !without_window)) {\n",
    "  // A Mac profile's bars are a Mac's, in a window as without one (0082).\n"
    "  const bool without_window = ProteusWithoutWindow() || ProteusMacBars();\n"
    "  if (view.IsEmpty() || (scale == 1 && !without_window)) {\n",
)
