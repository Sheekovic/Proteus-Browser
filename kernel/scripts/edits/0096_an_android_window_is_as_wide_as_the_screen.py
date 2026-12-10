"""Applies the in-place edit of patch 0096 to a Chromium checkout: Chrome on an Android
phone has a window as wide as its screen, where the page is narrower.

Patch 0083 gives an Android profile a window as tall as the screen and as wide as the
page, as a Galaxy S26 Ultra read it (384 across both). A Galaxy Z Fold7's Chrome reads a
page of 749 across on its screen of 750, and a window of 750: outerWidth less
innerWidth is 1 there and was 0 in a profile of it. The window is now as wide as the
screen where that is wider than the page, and as the page otherwise.
usage: 0096_an_android_window_is_as_wide_as_the_screen.py <chromium-src-dir>   (after 0083)"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
EMULATOR_CC = "third_party/blink/renderer/core/frame/screen_metrics_emulator.cc"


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
    EMULATOR_CC,
    "    window_size = gfx::Size(widget_size.width(),\n"
    "                            emulation_params_.screen_size.height());\n",
    "    // Proteus: see patch 0096. As wide as the screen where the page is\n"
    "    // narrower (a Galaxy Z Fold7: a page of 749 on a screen of 750).\n"
    "    const int proteus_screen_width = emulation_params_.screen_size.width();\n"
    "    window_size = gfx::Size(proteus_screen_width > widget_size.width()\n"
    "                                ? proteus_screen_width\n"
    "                                : widget_size.width(),\n"
    "                            emulation_params_.screen_size.height());\n",
)
