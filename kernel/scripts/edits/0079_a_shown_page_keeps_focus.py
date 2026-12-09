"""Applies the in-place edit of patch 0079 to a Chromium checkout: a page that is shown
keeps the focus, whatever window has the system's.

A browser tells a page whether it has the focus (document.hasFocus(), the focus and
blur events of the window, :focus of the element typed into) from whether its window
has the system's. A profile is often not the window in front: one of many side by
side, or one a script drives while its owner works in another program. Measured on
the kernel, two profiles one over the other: the page of the window in front said
visible and no focus (a window started by another program is not given the system's
focus), the one behind hidden and no focus. Such a page is clicked and typed into
while it says no one is looking at it, which is what a page that watches for a driven
browser looks for.

DevTools has the same need ("Emulate a focused page", Emulation.setFocusEmulationEnabled)
and Blink a switch for it in its focus controller. With keepFocus in the config the
page turns that switch on while it is shown and off while it is hidden: a tab behind
another, or a minimized window, loses the focus as in any browser, with its blur, and
gets it back with its focus event when it is shown again. The manager's profiles carry
keepFocus; the windows under another stay shown pages (--disable-backgrounding-occluded-
windows, which the manager starts every profile with).
usage: 0079_a_shown_page_keeps_focus.py <chromium-src-dir>"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
PAGE = "third_party/blink/renderer/core/page/page.cc"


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
    PAGE,
    '#include "third_party/blink/renderer/core/page/page.h"\n',
    '#include "third_party/blink/renderer/core/page/page.h"\n'
    '\n'
    '#include "base/proteus/proteus_config.h"\n',
)

# Before the early return: the first state a page is given may be the one it was
# created with, and the switch must be set for it too.
edit(
    PAGE,
    "    bool is_initial_state) {\n"
    "  if (lifecycle_state_->visibility == visibility_state)\n"
    "    return;\n",
    "    bool is_initial_state) {\n"
    "  // Proteus: see patch 0079. A shown page has the focus, a hidden one does not.\n"
    "  if (base::proteus::GetConfig().keep_focus) {\n"
    "    GetFocusController().SetFocusEmulationEnabled(\n"
    "        visibility_state == mojom::blink::PageVisibilityState::kVisible);\n"
    "  }\n"
    "  if (lifecycle_state_->visibility == visibility_state)\n"
    "    return;\n",
)
