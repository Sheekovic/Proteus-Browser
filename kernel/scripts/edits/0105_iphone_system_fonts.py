"""Applies the in-place edit of patch 0105 to a Chromium checkout: an iPhone profile's
system font keywords (`font: caption`, `menu`, ...) are Safari's on an iPhone.

A page that sets `font: caption` (or icon, menu, message-box, small-caption,
status-bar) and reads the computed style back learns which system's fonts the browser
has. Read on an iPhone (Safari 27.2, 2026-12-10) beside an iPhone profile on Windows 11:

  keyword                      Safari on the iPhone       iPhone profile
  caption, icon, message-box   system-ui 13px             Arial 16px
  small-caption                system-ui 12px             "Segoe UI" 12px
  menu                         -apple-menu 14px           "Segoe UI" 12px
  status-bar                   -apple-status-bar 17px     "Segoe UI" 12px

An iPhone profile now names those families and sizes. Blink took the family of a
system font as a font's name, so `system-ui` was written "system-ui", in quotes (as
Chrome on a Mac writes BlinkMacSystemFont's); the family is now of the type its name
says (FontFamily::InferredTypeFor), so `system-ui` is the generic family, written as
Safari writes it. The families of every other profile are no generic names, so this
changes nothing for them. The text is still drawn with the profile's stand-ins, not
Apple's San Francisco: its width can tell them apart.
usage: 0105_iphone_system_fonts.py <chromium-src-dir>   (after 0084)"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
PROVIDER = "third_party/blink/renderer/core/layout/layout_theme_font_provider_win.cc"
CONVERTER = "third_party/blink/renderer/core/css/resolver/style_builder_converter.cc"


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
    PROVIDER,
    "// Converts |points| to pixels. One point is 1/72 of an inch.\n",
    "// Proteus: see patch 0105. Whether the profile is an iPhone's (a phone's\n"
    "// without client hints, as Safari has none).\n"
    "static bool ProteusIphoneProfile() {\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  return proteus.active && proteus.mobile && !proteus.ua_data &&\n"
    '         (proteus.user_agent.find("iPhone") != std::string::npos ||\n'
    '          proteus.user_agent.find("iPad") != std::string::npos);\n'
    "}\n"
    "\n"
    "// Converts |points| to pixels. One point is 1/72 of an inch.\n",
)
edit(
    PROVIDER,
    "    CSSValueID system_font_id) {\n"
    "  if (ProteusLinuxProfile()) {\n"
    "    return DefaultGUIFont();\n"
    "  }\n",
    "    CSSValueID system_font_id) {\n"
    "  if (ProteusIphoneProfile()) {\n"
    "    DEFINE_THREAD_SAFE_STATIC_LOCAL(const AtomicString, system_ui,\n"
    '                                    ("system-ui"));\n'
    "    DEFINE_THREAD_SAFE_STATIC_LOCAL(const AtomicString, apple_menu,\n"
    '                                    ("-apple-menu"));\n'
    "    DEFINE_THREAD_SAFE_STATIC_LOCAL(const AtomicString, apple_status_bar,\n"
    '                                    ("-apple-status-bar"));\n'
    "    switch (system_font_id) {\n"
    "      case CSSValueID::kMenu:\n"
    "        return apple_menu;\n"
    "      case CSSValueID::kStatusBar:\n"
    "        return apple_status_bar;\n"
    "      default:\n"
    "        return system_ui;\n"
    "    }\n"
    "  }\n"
    "  if (ProteusLinuxProfile()) {\n"
    "    return DefaultGUIFont();\n"
    "  }\n",
)
edit(
    PROVIDER,
    "                                              const Document* document) {\n"
    "  if (ProteusLinuxProfile() &&\n",
    "                                              const Document* document) {\n"
    "  if (ProteusIphoneProfile()) {\n"
    "    switch (system_font_id) {\n"
    "      case CSSValueID::kCaption:\n"
    "      case CSSValueID::kIcon:\n"
    "      case CSSValueID::kMessageBox:\n"
    "        return 13;\n"
    "      case CSSValueID::kSmallCaption:\n"
    "        return 12;\n"
    "      case CSSValueID::kMenu:\n"
    "        return 14;\n"
    "      case CSSValueID::kStatusBar:\n"
    "        return 17;\n"
    "      default:\n"
    "        break;\n"
    "    }\n"
    "  }\n"
    "  if (ProteusLinuxProfile() &&\n",
)
edit(
    CONVERTER,
    "    desc.family = FontFamily(system_font->ResolveFontFamily(),\n"
    "                             FontFamily::Type::kFamilyName);\n",
    "    // Proteus: see patch 0105. Of the type its name says: an iPhone profile's\n"
    "    // system font is the generic family system-ui, as in Safari.\n"
    "    const AtomicString& proteus_family = system_font->ResolveFontFamily();\n"
    "    desc.family = FontFamily(proteus_family,\n"
    "                             FontFamily::InferredTypeFor(proteus_family));\n",
)
