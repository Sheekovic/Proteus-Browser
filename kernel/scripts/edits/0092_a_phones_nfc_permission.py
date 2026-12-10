"""Applies the in-place edit of patch 0092 to a Chromium checkout: an Android profile's
NFC permission is asked for, as on a phone.

permissions.query({name: "nfc"}) answered "denied" in an Android profile: Chrome on
a computer blocks NFC outright, having no NFC to offer (nfc_permission_context.cc).
Chrome on Android answers what the site's setting is, "prompt" until a site is
allowed or blocked, in the page's main frame; read so on a Galaxy S26 Ultra and a Z
Fold7.

An Android profile now answers as Chrome on Android does. A page that then asks
(NDEFReader.scan() after a tap) is refused at once, as a person refusing would, and
nothing is kept: this machine has no NFC to give it, and a desktop permission bubble
for one would be no phone's.
usage: 0092_a_phones_nfc_permission.py <chromium-src-dir>"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
NFC = "components/permissions/contexts/nfc_permission_context.cc"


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
    NFC,
    '#include "components/permissions/contexts/nfc_permission_context.h"\n',
    '#include "components/permissions/contexts/nfc_permission_context.h"\n'
    "\n"
    '#include "base/proteus/proteus_config.h"\n',
)

edit(
    NFC,
    "NfcPermissionContext::~NfcPermissionContext() = default;\n",
    "NfcPermissionContext::~NfcPermissionContext() = default;\n"
    "\n"
    "// Proteus: see patch 0092. Whether the profile is an Android phone's.\n"
    "static bool ProteusAndroidProfile() {\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  return proteus.active && proteus.mobile && proteus.ua_data &&\n"
    '         proteus.ua_data->platform == "Android";\n'
    "}\n",
)

edit(
    NFC,
    "#else\n"
    "  return CONTENT_SETTING_BLOCK;\n"
    "#endif\n"
    "}\n",
    "#else\n"
    "  // Proteus: see patch 0092. As on Android.\n"
    "  if (ProteusAndroidProfile()) {\n"
    "    if (!render_frame_host || !render_frame_host->IsInPrimaryMainFrame() ||\n"
    "        render_frame_host->GetLastCommittedOrigin().opaque()) {\n"
    "      return CONTENT_SETTING_BLOCK;\n"
    "    }\n"
    "    return ContentSettingPermissionContextBase::\n"
    "        GetContentSettingStatusInternal(render_frame_host,\n"
    "                                        requesting_origin, embedding_origin);\n"
    "  }\n"
    "  return CONTENT_SETTING_BLOCK;\n"
    "#endif\n"
    "}\n",
)

edit(
    NFC,
    "  if (!request_data->user_gesture) {\n",
    "  // Proteus: see patch 0092. Refused, and nothing kept.\n"
    "  if (!request_data->user_gesture || ProteusAndroidProfile()) {\n",
)
