"""Applies the in-place edits of patch 0053 to a Chromium checkout: whether a page is
told the user likes a light or a dark look comes from the profile.

`matchMedia('(prefers-color-scheme: dark)')` answers with the setting of the machine
the browser runs on, so every profile on one machine gives one answer, and a profile
moved to another machine changes its mind. A profile can now state "light" or
"dark" ("colorScheme" in its configuration), and its pages are told that; the
browser's own pages keep following the machine. Without the setting nothing changes.
usage: 0053_light_or_dark.py <chromium-src-dir>"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
CLIENT_CC = "chrome/browser/chrome_content_browser_client.cc"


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
    CLIENT_CC,
    "  // To prevent a UI flicker when the CS param is enforcing dark mode, force set\n",
    "  // Patch 0053: the profile's choice, for pages and not for the browser's own.\n"
    "  if (const std::string& scheme = base::proteus::GetConfig().color_scheme;\n"
    "      !scheme.empty() && !security_principal.IsWebUI()) {\n"
    "    preferred_color_scheme = scheme == \"dark\"\n"
    "                                 ? blink::mojom::PreferredColorScheme::kDark\n"
    "                                 : blink::mojom::PreferredColorScheme::kLight;\n"
    "    preferred_root_scrollbar_color_scheme = preferred_color_scheme;\n"
    "  }\n"
    "\n"
    "  // To prevent a UI flicker when the CS param is enforcing dark mode, force set\n",
)
