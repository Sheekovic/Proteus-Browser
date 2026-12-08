"""Applies the in-place edit of patch 0056 to a Chromium checkout: a link has
`hrefTranslate` in a profile, as in Google Chrome.

Chrome gives every link an `hrefTranslate` member. The member is there when the
browser says its translating service is available, and a profile's browser is started
with that service switched off: it would call home. So `'hrefTranslate' in
HTMLAnchorElement.prototype` was true in Chrome and false in a profile, the one name
left of 17,900 readings that told the kernel from Chrome side by side.

The member is all a page can see. A profile's pages are now told the service is
available; the service itself stays off, so a link that carries the attribute is
followed as any other and nothing is translated or sent. A profile of a browser that
is not Chrome (no `window.chrome`: Safari) is not given the member, as Safari has
none. Without a configuration nothing changes.
usage: 0056_a_links_hreftranslate.py <chromium-src-dir>"""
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
    "  web_prefs->translate_service_available = TranslateService::IsAvailable(prefs);\n",
    "  web_prefs->translate_service_available = TranslateService::IsAvailable(prefs);\n"
    "  // Patch 0056: a Chrome profile's links have hrefTranslate, which is all of the\n"
    "  // service a page sees; the service itself stays as it was started.\n"
    "  if (const auto& proteus = base::proteus::GetConfig();\n"
    "      proteus.active && proteus.chrome_object) {\n"
    "    web_prefs->translate_service_available = true;\n"
    "  }\n",
)
