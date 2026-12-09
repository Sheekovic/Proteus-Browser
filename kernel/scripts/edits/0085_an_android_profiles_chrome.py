"""Applies the in-place edits of patch 0085 to a Chromium checkout: an Android profile
lacks what Chrome on a computer has in three more places, and its language detector
answers as Google Chrome's does.

Read side by side, a Proteus Android profile (compare-chrome.mjs with
PROTEUS_OS=android) and Google Chrome 158 on a Galaxy S26 Ultra (a donated reading):

  - window.chrome.app, with isInstalled, getDetails, installState, runningState and
    the InstallState and RunningState names, is there on a computer for every page;
    Chrome on Android has no extensions and no chrome.app. The profile had it.
  - permissions.query({name: "keyboard-lock"}) and "pointer-lock" answer on a
    computer; Chrome on Android throws a TypeError, decided when it is built
    (permission_utils.cc, under IS_ANDROID). The profile answered "granted".
  - LanguageDetector.availability(): Chrome on the phone said "available" (both
    phones read); a Chromium build says "unavailable" on any device, and patch 0050
    gave a computer's profile Google Chrome's answers but left phones as they were.
    An Android profile now answers as 0050 answers for a computer: "downloadable"
    for a Chrome that has not yet fetched the model, with what follows a click.
    The language model, the summarizer and the translator are not on Android at
    all, and stay hidden (android-surface.json).

The other names Chrome on Android lacks that the profile still had (local-fonts,
captured-surface-control, web-app-installation in permissions; those and
compute-pressure, language-model, summarizer and translator among the permissions
policy's features) are switched off by the manager with their Blink features.
usage: 0085_an_android_profiles_chrome.py <chromium-src-dir>   (after 0050)"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
BINDINGS = "extensions/renderer/native_extension_bindings_system.cc"
PERMISSIONS = "third_party/blink/renderer/modules/permissions/permission_utils.cc"
AVAILABILITY = "third_party/blink/renderer/modules/ai/availability.cc"
MANAGER = "chrome/browser/ai/ai_manager.cc"
PROTEUS_INCLUDE = '#include "base/proteus/proteus_config.h"\n'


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


ANDROID = (
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  return proteus.active && proteus.mobile && proteus.ua_data &&\n"
    '         proteus.ua_data->platform == "Android";\n'
)

# No chrome.app.
edit(
    BINDINGS,
    "    bool is_any_feature_available_to_page = false;\n"
    "    for (std::string_view feature_name : kWebAvailableFeatures) {\n"
    "      if (context->GetAvailability(feature_name).is_available()) {\n",
    "    bool is_any_feature_available_to_page = false;\n"
    "    // Proteus: see patch 0085. Chrome on Android has no chrome.app.\n"
    "    const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "    const bool proteus_android =\n"
    "        proteus.active && proteus.mobile && proteus.ua_data &&\n"
    '        proteus.ua_data->platform == "Android";\n'
    "    for (std::string_view feature_name : kWebAvailableFeatures) {\n"
    '      if (proteus_android && feature_name == "app") {\n'
    "        continue;\n"
    "      }\n"
    "      if (context->GetAvailability(feature_name).is_available()) {\n",
)

# keyboard-lock and pointer-lock are no permissions on Android.
edit(
    PERMISSIONS,
    '#include "build/build_config.h"\n',
    PROTEUS_INCLUDE + '#include "build/build_config.h"\n',
)
edit(
    PERMISSIONS,
    "    case V8PermissionName::Enum::kKeyboardLock: {\n"
    "#if !BUILDFLAG(IS_ANDROID) && !BUILDFLAG(IS_IOS)\n"
    "      return CreatePermissionDescriptor(PermissionName::KEYBOARD_LOCK);\n",
    "    case V8PermissionName::Enum::kKeyboardLock: {\n"
    "#if !BUILDFLAG(IS_ANDROID) && !BUILDFLAG(IS_IOS)\n"
    "      // Proteus: see patch 0085. As Chrome on Android answers.\n"
    "      if (ProteusAndroidProfile()) {\n"
    "        exception_state.ThrowTypeError(\n"
    "            \"The Keyboard Lock permission isn't available on this platform.\");\n"
    "        return nullptr;\n"
    "      }\n"
    "      return CreatePermissionDescriptor(PermissionName::KEYBOARD_LOCK);\n",
)
edit(
    PERMISSIONS,
    "    case V8PermissionName::Enum::kPointerLock: {\n"
    "#if !BUILDFLAG(IS_ANDROID) && !BUILDFLAG(IS_IOS)\n"
    "      return CreatePermissionDescriptor(PermissionName::POINTER_LOCK);\n",
    "    case V8PermissionName::Enum::kPointerLock: {\n"
    "#if !BUILDFLAG(IS_ANDROID) && !BUILDFLAG(IS_IOS)\n"
    "      if (ProteusAndroidProfile()) {\n"
    "        exception_state.ThrowTypeError(\n"
    "            \"The Pointer Lock permission isn't available on this platform.\");\n"
    "        return nullptr;\n"
    "      }\n"
    "      return CreatePermissionDescriptor(PermissionName::POINTER_LOCK);\n",
)
edit(
    PERMISSIONS,
    "namespace blink {\n",
    "namespace blink {\n"
    "\n"
    "// Proteus: see patch 0085. Whether the profile is an Android phone's.\n"
    "[[maybe_unused]] static bool ProteusAndroidProfile() {\n" + ANDROID + "}\n",
)

# The language detector answers as Google Chrome's (patch 0050) on an Android phone too.
edit(
    AVAILABILITY,
    "bool ProteusDetectorIsDownloadable() {\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  return proteus.active && !proteus.mobile && proteus.chrome_object;\n"
    "}\n",
    "bool ProteusDetectorIsDownloadable() {\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  // And an Android phone's, since patch 0085.\n"
    "  return proteus.active && proteus.chrome_object &&\n"
    "         (!proteus.mobile ||\n"
    '          (proteus.ua_data && proteus.ua_data->platform == "Android"));\n'
    "}\n",
)
edit(
    MANAGER,
    "static bool ProteusAnswersAsChrome() {\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  return proteus.active && !proteus.mobile && proteus.chrome_object;\n"
    "}\n",
    "static bool ProteusAnswersAsChrome() {\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  // And an Android phone's, since patch 0085.\n"
    "  return proteus.active && proteus.chrome_object &&\n"
    "         (!proteus.mobile ||\n"
    '          (proteus.ua_data && proteus.ua_data->platform == "Android"));\n'
    "}\n",
)
