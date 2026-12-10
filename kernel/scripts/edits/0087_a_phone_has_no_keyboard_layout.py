"""Applies the in-place edit of patch 0087 to a Chromium checkout: an Android profile's
keyboard has no layout map, as Chrome's on Android has none.

navigator.keyboard.getLayoutMap() tells a page which character each key of the
keyboard types. Chrome on Android has the interface and answers with an empty map:
the phone's keyboard is drawn on its screen and has no keys of fixed places (a Galaxy
Z Fold7 read 0 keys). An Android profile answered with the 48 keys of the machine's
keyboard (patch 0051: a US keyboard on Windows), a computer's answer.
usage: 0087_a_phone_has_no_keyboard_layout.py <chromium-src-dir>"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
SERVICE = "content/browser/keyboard_lock/keyboard_lock_service_impl.cc"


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
    SERVICE,
    '#include "base/metrics/histogram_macros.h"\n',
    '#include "base/metrics/histogram_macros.h"\n'
    '#include "base/proteus/proteus_config.h"\n',
)
edit(
    SERVICE,
    "  response->status = blink::mojom::GetKeyboardLayoutMapStatus::kSuccess;\n"
    "  response->layout_map = frame_host_impl.GetPage().GetKeyboardLayoutMap();\n",
    "  response->status = blink::mojom::GetKeyboardLayoutMapStatus::kSuccess;\n"
    "  // Proteus: see patch 0087. Chrome on Android answers with no keys.\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  if (proteus.active && proteus.mobile && proteus.ua_data &&\n"
    '      proteus.ua_data->platform == "Android") {\n'
    "    std::move(callback).Run(std::move(response));\n"
    "    return;\n"
    "  }\n"
    "  response->layout_map = frame_host_impl.GetPage().GetKeyboardLayoutMap();\n",
)
