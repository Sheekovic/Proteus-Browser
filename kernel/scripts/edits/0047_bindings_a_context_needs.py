"""Applies the in-place edit of patch 0047 to a Chromium checkout: a profile whose card
states 23 uniform buffer bindings has WebGL 2.

Patch 0037 lowers what a WebGL context can do to what the profile's card can, where
the drawing is done. Half the cards that were read (33 of 66 sets of capabilities)
state 23 uniform buffer bindings, one fewer than WebGL 2 asks of a browser: the
drawing library keeps one for itself and says so. Lowered to 23, a context no longer
met what the browser asks before it lets one be made, and a page got no WebGL 2 at
all, on a profile that names a card every page knows has it. The limit is no longer
lowered below the 24 a context needs: the page still reads the card's 23, and a
buffer bound at the last place is accepted where the card would refuse it.
usage: 0047_bindings_a_context_needs.py <chromium-src-dir>"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
CONTEXT = "third_party/angle/src/libANGLE/Context.cpp"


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


# A context that cannot be made says why to the page (the webglcontextcreationerror
# event), and named this machine's card and driver in it: the one place the real card
# was still told. A profile that names a card is named there instead.
WEBGL = "third_party/blink/renderer/modules/webgl/webgl_rendering_context_base.cc"

edit(
    WEBGL,
    '  builder.Append("Could not create a WebGL context");\n'
    "  FormatWebGLStatusString(\n"
    '      "VENDOR", info.vendor_id ? Format("0x{:04x}", info.vendor_id) : "0xffff",\n'
    "      builder);\n"
    "  FormatWebGLStatusString(\n"
    '      "DEVICE", info.device_id ? Format("0x{:04x}", info.device_id) : "0xffff",\n'
    "      builder);\n"
    '  FormatWebGLStatusString("GL_VENDOR", info.vendor_info, builder);\n'
    '  FormatWebGLStatusString("GL_RENDERER", info.renderer_info, builder);\n'
    '  FormatWebGLStatusString("GL_VERSION", info.driver_version, builder);\n',
    '  builder.Append("Could not create a WebGL context");\n'
    "  // Proteus: see patch 0047.\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  if (proteus.active && !proteus.webgl_renderer.empty()) {\n"
    "    const std::string& claimed = proteus.webgl_renderer;\n"
    "    const std::string& maker = proteus.webgl_vendor;\n"
    '    const char* vendor_id = "0xffff";\n'
    '    if (maker.find("NVIDIA") != std::string::npos) {\n'
    '      vendor_id = "0x10de";\n'
    '    } else if (maker.find("AMD") != std::string::npos ||\n'
    '               maker.find("ATI") != std::string::npos) {\n'
    '      vendor_id = "0x1002";\n'
    '    } else if (maker.find("Intel") != std::string::npos) {\n'
    '      vendor_id = "0x8086";\n'
    '    } else if (maker.find("Apple") != std::string::npos) {\n'
    '      vendor_id = "0x106b";\n'
    "    }\n"
    "    // The card's number as its name states it: (0x00002B85).\n"
    '    std::string device_id = "0xffff";\n'
    '    const size_t at = claimed.find("(0x0000");\n'
    "    if (at != std::string::npos && claimed.size() >= at + 11) {\n"
    '      device_id = "0x" + claimed.substr(at + 7, 4);\n'
    "      for (char& letter : device_id) {\n"
    "        if (letter >= 'A' && letter <= 'F') {\n"
    "          letter = static_cast<char>(letter + 32);\n"
    "        }\n"
    "      }\n"
    "    }\n"
    '    FormatWebGLStatusString("VENDOR", vendor_id, builder);\n'
    '    FormatWebGLStatusString("DEVICE", String::FromUtf8(device_id), builder);\n'
    '    FormatWebGLStatusString("GL_VENDOR", String::FromUtf8(maker), builder);\n'
    '    FormatWebGLStatusString("GL_RENDERER", String::FromUtf8(claimed), builder);\n'
    "  } else {\n"
    "    FormatWebGLStatusString(\n"
    '        "VENDOR", info.vendor_id ? Format("0x{:04x}", info.vendor_id) : "0xffff",\n'
    "        builder);\n"
    "    FormatWebGLStatusString(\n"
    '        "DEVICE", info.device_id ? Format("0x{:04x}", info.device_id) : "0xffff",\n'
    "        builder);\n"
    '    FormatWebGLStatusString("GL_VENDOR", info.vendor_info, builder);\n'
    '    FormatWebGLStatusString("GL_RENDERER", info.renderer_info, builder);\n'
    '    FormatWebGLStatusString("GL_VERSION", info.driver_version, builder);\n'
    "  }\n",
)

edit(
    CONTEXT,
    "            case 0x8A2F:  // MAX_UNIFORM_BUFFER_BINDINGS\n"
    "                lower(&caps->maxUniformBufferBindings, first);\n"
    "                break;\n",
    "            case 0x8A2F:  // MAX_UNIFORM_BUFFER_BINDINGS\n"
    "                // Patch 0047: never below what a WebGL 2 context needs to be made.\n"
    "                lower(&caps->maxUniformBufferBindings, first < 24 ? 24 : first);\n"
    "                break;\n",
)
