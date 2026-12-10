"""Applies the in-place edit of patch 0108 to a Chromium checkout: an iPhone profile's
permissions.query() refuses the names Safari on an iPhone refuses, as Safari does.

Safari on an iPhone (Safari 27.2, read 2026-12-10, 36 names asked) knows a few
permission names and refuses the rest, some with a TypeError (a name it does not know)
and some with a NotSupportedError (one it knows and does not offer). An iPhone profile
answered as Chrome on a computer does: beside the reading, 27 names differed, and 18 of
them were answered where Safari refuses:

  Safari: NotSupportedError   accelerometer, gyroscope, magnetometer (Chrome's SENSORS),
                              background-fetch, display-capture, midi
  Safari: TypeError           background-sync, captured-surface-control,
                              clipboard-read, clipboard-write, idle-detection,
                              keyboard-lock, local-fonts, local-network-access,
                              periodic-background-sync, persistent-storage,
                              pointer-lock, web-app-installation, window-management

An iPhone profile (a phone's without client hints, as Safari has none, whose user agent
names an iPhone or an iPad, as patch 0102 counts them) now refuses those, with the same
kind of error, after the descriptor is read as before (a page that counts how often its
object is read sees no change). Left as they were: bluetooth, nfc and
speaker-selection, which Chrome refuses already while reading the descriptor (with a
TypeError, where Safari's is a NotSupportedError); payment-handler; and push, which Chrome refuses while reading the descriptor without
userVisibleOnly, where Safari answers "denied". Three names Safari answers with
another state than Chrome now have Safari's: notifications "denied" (Safari's until a
web app is added to the home screen), screen-wake-lock and storage-access "prompt".
Other profiles are not touched.
usage: 0108_iphone_permission_names.py <chromium-src-dir>"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
PERMISSIONS = "third_party/blink/renderer/modules/permissions/permissions.cc"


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
    PERMISSIONS,
    '#include "base/metrics/histogram_functions.h"\n',
    '#include "base/metrics/histogram_functions.h"\n'
    '#include "base/proteus/proteus_config.h"\n',
)

edit(
    PERMISSIONS,
    "ScriptPromise<PermissionStatus> Permissions::query(\n",
    "// Proteus: see patch 0108. How Safari on an iPhone refuses a permission name\n"
    "// Chrome answers for: a TypeError (|*type_error| true, |*name| the name) or a\n"
    "// NotSupportedError. False when it is answered, or the profile is no iPhone's.\n"
    "static bool ProteusSafariRefuses(mojom::blink::PermissionName permission,\n"
    "                                 bool* type_error,\n"
    "                                 const char** name) {\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  if (!proteus.active || !proteus.mobile || proteus.ua_data ||\n"
    '      (proteus.user_agent.find("iPhone") == std::string::npos &&\n'
    '       proteus.user_agent.find("iPad") == std::string::npos)) {\n'
    "    return false;\n"
    "  }\n"
    "  using mojom::blink::PermissionName;\n"
    "  *type_error = false;\n"
    "  switch (permission) {\n"
    "    case PermissionName::SENSORS:\n"
    "    case PermissionName::BACKGROUND_FETCH:\n"
    "    case PermissionName::DISPLAY_CAPTURE:\n"
    "    case PermissionName::MIDI:\n"
    "      return true;\n"
    "    default:\n"
    "      break;\n"
    "  }\n"
    "  *type_error = true;\n"
    "  switch (permission) {\n"
    "    case PermissionName::BACKGROUND_SYNC:\n"
    '      *name = "background-sync";\n'
    "      return true;\n"
    "    case PermissionName::CAPTURED_SURFACE_CONTROL:\n"
    '      *name = "captured-surface-control";\n'
    "      return true;\n"
    "    case PermissionName::CLIPBOARD_READ:\n"
    '      *name = "clipboard-read";\n'
    "      return true;\n"
    "    case PermissionName::CLIPBOARD_WRITE:\n"
    '      *name = "clipboard-write";\n'
    "      return true;\n"
    "    case PermissionName::IDLE_DETECTION:\n"
    '      *name = "idle-detection";\n'
    "      return true;\n"
    "    case PermissionName::KEYBOARD_LOCK:\n"
    '      *name = "keyboard-lock";\n'
    "      return true;\n"
    "    case PermissionName::LOCAL_FONTS:\n"
    '      *name = "local-fonts";\n'
    "      return true;\n"
    "    case PermissionName::LOCAL_NETWORK_ACCESS:\n"
    '      *name = "local-network-access";\n'
    "      return true;\n"
    "    case PermissionName::PERIODIC_BACKGROUND_SYNC:\n"
    '      *name = "periodic-background-sync";\n'
    "      return true;\n"
    "    case PermissionName::PERSISTENT_STORAGE:\n"
    '      *name = "persistent-storage";\n'
    "      return true;\n"
    "    case PermissionName::POINTER_LOCK:\n"
    '      *name = "pointer-lock";\n'
    "      return true;\n"
    "    case PermissionName::WEB_APP_INSTALLATION:\n"
    '      *name = "web-app-installation";\n'
    "      return true;\n"
    "    case PermissionName::WINDOW_MANAGEMENT:\n"
    '      *name = "window-management";\n'
    "      return true;\n"
    "    default:\n"
    "      return false;\n"
    "  }\n"
    "}\n"
    "\n"
    "ScriptPromise<PermissionStatus> Permissions::query(\n",
)

edit(
    PERMISSIONS,
    "void Permissions::TaskComplete(\n",
    "// Proteus: see patch 0108. The state Safari on an iPhone gives a name it\n"
    "// knows, where it is not Chrome's; |status| unchanged otherwise.\n"
    "static void ProteusSafariState(mojom::blink::PermissionName permission,\n"
    "                               mojom::blink::PermissionStatus* status) {\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  if (!proteus.active || !proteus.mobile || proteus.ua_data ||\n"
    "      (proteus.user_agent.find(\"iPhone\") == std::string::npos &&\n"
    "       proteus.user_agent.find(\"iPad\") == std::string::npos)) {\n"
    "    return;\n"
    "  }\n"
    "  switch (permission) {\n"
    "    case mojom::blink::PermissionName::NOTIFICATIONS:\n"
    "      *status = mojom::blink::PermissionStatus::DENIED;\n"
    "      return;\n"
    "    case mojom::blink::PermissionName::SCREEN_WAKE_LOCK:\n"
    "    case mojom::blink::PermissionName::STORAGE_ACCESS:\n"
    "      *status = mojom::blink::PermissionStatus::ASK;\n"
    "      return;\n"
    "    default:\n"
    "      return;\n"
    "  }\n"
    "}\n"
    "\n"
    "void Permissions::TaskComplete(\n",
)

edit(
    PERMISSIONS,
    "    return;\n"
    "\n"
    "  PermissionStatusListener* listener = GetOrCreatePermissionStatusListener(\n"
    "      std::move(result), std::move(descriptor));\n"
    "  if (listener)\n"
    "    resolver->Resolve(PermissionStatus::Take(listener, resolver));\n",
    "    return;\n"
    "\n"
    "  // Proteus: see patch 0108.\n"
    "  if (result) {\n"
    "    ProteusSafariState(descriptor->name, &result->status);\n"
    "  }\n"
    "  PermissionStatusListener* listener = GetOrCreatePermissionStatusListener(\n"
    "      std::move(result), std::move(descriptor));\n"
    "  if (listener)\n"
    "    resolver->Resolve(PermissionStatus::Take(listener, resolver));\n",
)

edit(
    PERMISSIONS,
    "  PermissionDescriptorPtr descriptor =\n"
    "      ParsePermissionDescriptor(script_state, raw_permission, exception_state);\n"
    "  if (exception_state.HadException())\n"
    "    return EmptyPromise();\n"
    "\n"
    "  auto* resolver =\n"
    "      MakeGarbageCollected<ScriptPromiseResolver<PermissionStatus>>(\n"
    "          script_state, exception_state.GetContext());\n"
    "  auto promise = resolver->Promise();\n"
    "\n"
    "  // If the current origin is a file scheme",
    "  PermissionDescriptorPtr descriptor =\n"
    "      ParsePermissionDescriptor(script_state, raw_permission, exception_state);\n"
    "  if (exception_state.HadException())\n"
    "    return EmptyPromise();\n"
    "\n"
    "  // Proteus: see patch 0108. What Safari on an iPhone refuses.\n"
    "  {\n"
    "    bool type_error = false;\n"
    '    const char* safari_name = "";\n'
    "    if (ProteusSafariRefuses(descriptor->name, &type_error, &safari_name)) {\n"
    "      if (type_error) {\n"
    "        exception_state.ThrowTypeError(\n"
    "            String(\"Failed to read the 'name' property from \"\n"
    "                   \"'PermissionDescriptor': The provided value '\") +\n"
    "            safari_name +\n"
    "            \"' is not a valid enum value of type PermissionName.\");\n"
    "      } else {\n"
    "        exception_state.ThrowDOMException(\n"
    "            DOMExceptionCode::kNotSupportedError,\n"
    '            "The operation is not supported.");\n'
    "      }\n"
    "      return EmptyPromise();\n"
    "    }\n"
    "  }\n"
    "\n"
    "  auto* resolver =\n"
    "      MakeGarbageCollected<ScriptPromiseResolver<PermissionStatus>>(\n"
    "          script_state, exception_state.GetContext());\n"
    "  auto promise = resolver->Promise();\n"
    "\n"
    "  // If the current origin is a file scheme",
)
