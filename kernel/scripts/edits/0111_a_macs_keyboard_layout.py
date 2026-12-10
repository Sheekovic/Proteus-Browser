"""Applies the in-place edit of patch 0111 to a Chromium checkout: a Mac profile's
keyboard layout map has a Mac's key beside the left Shift.

navigator.keyboard.getLayoutMap() tells a page which character each key types.
Google Chrome 158 on a Mac with a US keyboard (macOS 26.6.2, read 2026-12-10) lists
the same 48 keys as Chrome on Windows with a US keyboard, but the key beside the left
Shift (IntlBackslash) types the section sign there, where Windows says the backslash.
A Mac profile listed Windows' backslash.

For a Mac profile on a machine with a US layout (backquote, backslash and that key
as Windows' US keyboard has them) the key now types the section sign, as on a Mac.
Another layout is left as the machine has it.
usage: 0111_a_macs_keyboard_layout.py <chromium-src-dir>   (after 0087)"""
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
    "  response->layout_map = frame_host_impl.GetPage().GetKeyboardLayoutMap();\n",
    "  response->layout_map = frame_host_impl.GetPage().GetKeyboardLayoutMap();\n"
    "  // Proteus: see patch 0111. On a Mac's US keyboard the key beside the left\n"
    "  // Shift types the section sign.\n"
    "  if (proteus.active && !proteus.mobile && proteus.ua_data &&\n"
    "      proteus.ua_data->platform == \"macOS\") {\n"
    "    auto& keys = response->layout_map;\n"
    "    const auto key = keys.find(\"IntlBackslash\");\n"
    "    const auto backquote = keys.find(\"Backquote\");\n"
    "    const auto backslash = keys.find(\"Backslash\");\n"
    "    if (key != keys.end() && key->second == \"\\\\\" &&\n"
    "        backquote != keys.end() && backquote->second == \"`\" &&\n"
    "        backslash != keys.end() && backslash->second == \"\\\\\") {\n"
    "      key->second = \"\\xC2\\xA7\";  // U+00A7, in UTF-8\n"
    "    }\n"
    "  }\n",
)
