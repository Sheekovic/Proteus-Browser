"""Applies the in-place edit of patch 0103 to a Chromium checkout: a phone profile's
WebGL extension list names the texture compression formats a phone's card has.

A phone's card decodes ASTC and ETC textures (and an iPhone's PVRTC as well), and no
desktop card but Apple's does. Patch 0023 lets the profile's capabilities hide an
extension the machine has, but cannot give one it lacks, so phone profiles listed:

  read on                 their own list has                        a profile listed
  Galaxy S25 Ultra        WEBGL_compressed_texture_astc, _etc, _etc1  none of them
  iPhone (Safari 27.2)    the same, _pvrtc, WEBKIT_..._pvrtc          none of them

and getSupportedExtensions(), which fingerprints hash whole, told a desktop card. For a
phone's profile (mobile) whose capabilities list extensions, it now gives that list in
the capabilities' order (the phone's own browser's), keeping the extensions the machine
has and adding those compression formats. getExtension() still gives null for one the
machine lacks, so a page that asks for it before using it (three.js, Babylon.js and
the KTX2 loaders all do) falls back to another format as on a card without it, and
textures keep working: a page has to notice that a listed extension cannot be enabled.
usage: 0103_phone_compressed_texture_names.py <chromium-src-dir>   (after 0023)"""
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
    "  for (ExtensionTracker* tracker : extensions_) {\n"
    "    if (ExtensionSupportedAndAllowed(tracker)) {\n"
    "      result.push_back(tracker->ExtensionName());\n"
    "    }\n"
    "  }\n"
    "\n"
    "  return result;\n"
    "}\n",
    "  for (ExtensionTracker* tracker : extensions_) {\n"
    "    if (ExtensionSupportedAndAllowed(tracker)) {\n"
    "      result.push_back(tracker->ExtensionName());\n"
    "    }\n"
    "  }\n"
    "\n"
    "  // Proteus: see patch 0103. A phone's list, in its order, with the texture\n"
    "  // compression formats of a phone's card named even where the machine's card\n"
    "  // lacks them (they still cannot be enabled).\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  const base::proteus::Config::WebGLCaps& caps = ProteusCaps(IsWebGL2());\n"
    "  if (proteus.active && proteus.mobile && caps.has_extensions) {\n"
    "    static constexpr const char* kPhoneFormats[] = {\n"
    '        "WEBGL_compressed_texture_astc",\n'
    '        "WEBGL_compressed_texture_etc",\n'
    '        "WEBGL_compressed_texture_etc1",\n'
    '        "WEBGL_compressed_texture_pvrtc",\n'
    '        "WEBKIT_WEBGL_compressed_texture_pvrtc",\n'
    "    };\n"
    "    Vector<String> phone;\n"
    "    for (const std::string& offered : caps.extensions) {\n"
    "      const String name = String::FromUtf8(offered);\n"
    "      bool listed = false;\n"
    "      for (const String& have : result) {\n"
    "        if (DeprecatedEqualIgnoringCase(have, name)) {\n"
    "          phone.push_back(have);\n"
    "          listed = true;\n"
    "          break;\n"
    "        }\n"
    "      }\n"
    "      if (listed) {\n"
    "        continue;\n"
    "      }\n"
    "      for (const char* format : kPhoneFormats) {\n"
    "        if (offered == format) {\n"
    "          phone.push_back(name);\n"
    "          break;\n"
    "        }\n"
    "      }\n"
    "    }\n"
    "    return phone;\n"
    "  }\n"
    "\n"
    "  return result;\n"
    "}\n",
)
