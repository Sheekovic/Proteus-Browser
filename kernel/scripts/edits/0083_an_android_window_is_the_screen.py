"""Applies the in-place edit of patch 0083 to a Chromium checkout: Chrome on an Android
phone has the whole screen for its window.

A page reads its window as outerWidth by outerHeight and the page in it as innerWidth by
innerHeight. Chrome on an Android phone draws the status bar and its toolbar above the
page inside a window as large as the screen: a Galaxy S26 Ultra read a window of 384 by
832 on its 384 by 832 screen around a page of 384 by 721 (the bars 0 across and 111
high, as a second reading of it donated later read too). Device emulation, which a
phone profile runs on (patch 0021), makes the window exactly the page, as DevTools'
device mode does: bars of 0 by 0, which no phone has. An Android profile's window is
now its screen, as wide as the page. An iPhone's is left as it was: nothing was read.
usage: 0083_an_android_window_is_the_screen.py <chromium-src-dir>   (after 0021)"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
EMULATOR_CC = "third_party/blink/renderer/core/frame/screen_metrics_emulator.cc"
PROTEUS_INCLUDE = '#include "base/proteus/proteus_config.h"\n'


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
    '#include "base/numerics/safe_conversions.h"\n',
    PROTEUS_INCLUDE + '#include "base/numerics/safe_conversions.h"\n',
)
edit(
    EMULATOR_CC,
    "  if (!emulating_desktop())\n"
    "    window_size = widget_size;\n",
    "  if (!emulating_desktop())\n"
    "    window_size = widget_size;\n"
    "  // Proteus: Chrome on an Android phone has the whole screen for its window,\n"
    "  // the status bar and its toolbar above the page in it (a Galaxy read a\n"
    "  // window of 384 by 832, its screen, around a page of 384 by 721).\n"
    "  if (!emulating_desktop() && !emulation_params_.screen_size.IsEmpty() &&\n"
    "      base::proteus::GetConfig().mobile &&\n"
    "      base::proteus::GetConfig().ua_data &&\n"
    "      base::proteus::GetConfig().ua_data->platform == \"Android\" &&\n"
    "      emulation_params_.screen_size.height() > widget_size.height()) {\n"
    "    window_size = gfx::Size(widget_size.width(),\n"
    "                            emulation_params_.screen_size.height());\n"
    "  }\n",
)
