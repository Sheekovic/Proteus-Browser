"""Applies the in-place edit of patch 0063 to a Chromium checkout: an Android profile
draws `system-ui` with Roboto.

`system-ui` is the system's own font. On Android it is the default typeface, which
is the family fonts.xml calls sans-serif, Roboto (font_cache_android.cc,
DefaultFontFamily). The kernel draws an Android profile's other text as a phone does,
with the fonts that come with Proteus, but `system-ui` came from the machine. Read from
one Android profile:

                           on Windows 11        on a Linux server
  text in system-ui        245.9 (Segoe UI)     261.0 (the machine's)
  text in Roboto           245.8                245.8

Both kernels now name Roboto, which the profile claims, for `system-ui`. On Linux the
check comes before patch 0061's for a Windows profile. Profiles of other systems are not
touched here: a Windows profile's is 0061's, and a Mac's or an iPhone's system font is
not one a page can name.
usage: 0063_android_system_ui.py <chromium-src-dir>   (after 0061)"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
LINUX = "third_party/blink/renderer/platform/fonts/linux/font_cache_linux.cc"
WIN = "third_party/blink/renderer/platform/fonts/win/font_cache_skia_win.cc"

ANDROID = (
    "  // Proteus: see patch 0063. An Android phone's system font is its default\n"
    "  // typeface, Roboto.\n"
    "  {\n"
    "    const base::proteus::Config& config = base::proteus::GetConfig();\n"
    "    if (config.active && config.mobile && config.ua_data &&\n"
    '        config.ua_data->platform == "Android") {\n'
    "      DEFINE_THREAD_SAFE_STATIC_LOCAL(AtomicString, android_system_font,\n"
    '                                      ("Roboto"));\n'
    "      return android_system_font;\n"
    "    }\n"
    "  }\n"
)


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


# Linux: patch 0061 has already included the config and begun the function.
edit(
    LINUX,
    "const AtomicString& FontCache::SystemFontFamily() {\n"
    "  // Proteus: see patch 0061.\n",
    "const AtomicString& FontCache::SystemFontFamily() {\n"
    + ANDROID +
    "  // Proteus: see patch 0061.\n",
)

# Windows.
edit(
    WIN,
    '#include "base/debug/alias.h"\n',
    '#include "base/debug/alias.h"\n'
    '#include "base/proteus/proteus_config.h"\n',
)
edit(
    WIN,
    "const AtomicString& FontCache::SystemFontFamily() {\n"
    "  return MenuFontFamily();\n",
    "const AtomicString& FontCache::SystemFontFamily() {\n"
    + ANDROID +
    "  return MenuFontFamily();\n",
)
