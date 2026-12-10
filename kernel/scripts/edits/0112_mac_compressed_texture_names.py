"""Applies the in-place edit of patch 0112 to a Chromium checkout: a Mac profile's
WebGL extension list names the texture formats an Apple card has.

Patch 0103 gave a phone profile's list the texture compression formats of a phone's
card. An Apple-silicon Mac's card has them too, and Google Chrome 158 on a Mac
(macOS 26.6.2, read 2026-12-10) lists them where a Mac profile on a Windows machine
with an NVIDIA card did not:

  WebGL 1 and 2   WEBGL_compressed_texture_astc, _etc, _etc1, _pvrtc
  WebGL 2         WEBGL_render_shared_exponent as well

getSupportedExtensions(), which fingerprints hash whole, so told a card no Mac has.
For a Mac profile whose capabilities list extensions (the lists read from real Macs)
the list is now given as those capabilities have it, keeping the extensions the
machine has and adding these. As with 0103, getExtension() still gives null for one
the machine lacks, so a page that asks before using it falls back to another format
and keeps working.

An iPhone (Safari 27.2, read 2026-12-10) lists WEBGL_render_shared_exponent in WebGL 2
as well, which 0103 does not name: an iPhone profile's list is now made here too.
usage: 0112_mac_compressed_texture_names.py <chromium-src-dir>   (after 0103)"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
BASE_CC = "third_party/blink/renderer/modules/webgl/webgl_rendering_context_base.cc"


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
    BASE_CC,
    "  // Proteus: see patch 0103. A phone's list, in its order, with the texture\n",
    "  // Proteus: see patch 0112. A Mac's or an iPhone's list, as its capabilities\n"
    "  // have it, with the formats of an Apple card named even where the machine's\n"
    "  // card lacks them (they still cannot be enabled).\n"
    "  {\n"
    "    const base::proteus::Config& mac = base::proteus::GetConfig();\n"
    "    const base::proteus::Config::WebGLCaps& mac_caps = ProteusCaps(IsWebGL2());\n"
    "    // A Mac's profile, or an iPhone's (a phone's without client hints).\n"
    "    const bool apple =\n"
    "        mac.active && ((!mac.mobile && mac.ua_data &&\n"
    '                        mac.ua_data->platform == "macOS") ||\n'
    "                       (mac.mobile && !mac.ua_data));\n"
    "    if (apple && mac_caps.has_extensions) {\n"
    "      static constexpr const char* kAppleFormats[] = {\n"
    '          "WEBGL_compressed_texture_astc",\n'
    '          "WEBGL_compressed_texture_etc",\n'
    '          "WEBGL_compressed_texture_etc1",\n'
    '          "WEBGL_compressed_texture_pvrtc",\n'
    '          "WEBKIT_WEBGL_compressed_texture_pvrtc",\n'
    '          "WEBGL_render_shared_exponent",\n'
    "      };\n"
    "      Vector<String> listed_mac;\n"
    "      for (const std::string& offered : mac_caps.extensions) {\n"
    "        const String name = String::FromUtf8(offered);\n"
    "        bool listed = false;\n"
    "        for (const String& have : result) {\n"
    "          if (DeprecatedEqualIgnoringCase(have, name)) {\n"
    "            listed_mac.push_back(have);\n"
    "            listed = true;\n"
    "            break;\n"
    "          }\n"
    "        }\n"
    "        if (listed) {\n"
    "          continue;\n"
    "        }\n"
    "        for (const char* format : kAppleFormats) {\n"
    "          if (offered == format) {\n"
    "            listed_mac.push_back(name);\n"
    "            break;\n"
    "          }\n"
    "        }\n"
    "      }\n"
    "      return listed_mac;\n"
    "    }\n"
    "  }\n"
    "\n"
    "  // Proteus: see patch 0103. A phone's list, in its order, with the texture\n",
)
