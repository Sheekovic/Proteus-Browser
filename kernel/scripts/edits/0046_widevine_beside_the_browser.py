"""Applies the in-place edit of patch 0046 to a Chromium checkout: the Widevine key
system, where its module lies beside the browser.

Google Chrome answers a page that asks for the Widevine key system; a Chromium build
says there is none, which is one of the first things a page that tells the two apart
asks. The build now has the key system (enable_widevine in args.gn). The module that
does the work is Google's and is not ours to pass on: Chrome keeps it in a folder
WidevineCdm beside itself, and the browser fetches newer ones as a component. A profile's
browser fetches no components, so on Windows nothing ever registered a module, and on
Linux only one a component update had left a note about. Now a folder WidevineCdm
beside the browser, laid out as Chrome's is, is registered when the browser starts. The
manager puts it there (widevine.ts); without the folder nothing changes.
usage: 0046_widevine_beside_the_browser.py <chromium-src-dir>"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
REGISTRATION = "chrome/common/media/cdm_registration.cc"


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
    REGISTRATION,
    '#include "third_party/widevine/cdm/widevine_cdm_common.h"  // nogncheck\n'
    "#if BUILDFLAG(IS_LINUX) || BUILDFLAG(IS_CHROMEOS)\n",
    '#include "third_party/widevine/cdm/widevine_cdm_common.h"  // nogncheck\n'
    "// Proteus: see patch 0046.\n"
    "#if BUILDFLAG(ENABLE_LIBRARY_CDMS) && (BUILDFLAG(IS_WIN) || BUILDFLAG(IS_LINUX))\n"
    '#include "base/base_paths.h"\n'
    '#include "base/native_library.h"\n'
    '#include "media/cdm/cdm_paths.h"  // nogncheck\n'
    "#endif\n"
    "#if BUILDFLAG(IS_LINUX) || BUILDFLAG(IS_CHROMEOS)\n",
)

edit(
    REGISTRATION,
    "void AddSoftwareSecureWidevine(std::vector<content::CdmInfo>* cdms) {\n"
    "  DVLOG(1) << __func__;\n"
    "\n"
    "#if BUILDFLAG(IS_ANDROID)\n",
    "// Proteus: see patch 0046. The Widevine module in a folder WidevineCdm beside\n"
    "// the browser, laid out as Chrome's is; nullptr where there is none that this\n"
    "// browser can use.\n"
    "#if BUILDFLAG(ENABLE_LIBRARY_CDMS) && (BUILDFLAG(IS_WIN) || BUILDFLAG(IS_LINUX))\n"
    "std::unique_ptr<content::CdmInfo> ProteusWidevineBesideTheBrowser() {\n"
    "  base::FilePath folder;\n"
    "  if (!base::PathService::Get(base::DIR_MODULE, &folder)) {\n"
    "    return nullptr;\n"
    "  }\n"
    "  folder = folder.AppendASCII(kWidevineCdmBaseDirectory);\n"
    "  base::FilePath library =\n"
    "      media::GetPlatformSpecificDirectory(folder).AppendASCII(\n"
    "          base::GetNativeLibraryName(kWidevineCdmLibraryName));\n"
    "  media::CdmCapability capability;\n"
    "  if (!base::PathExists(library) ||\n"
    "      !ParseCdmManifestFromPath(\n"
    '          folder.Append(FILE_PATH_LITERAL("manifest.json")), &capability)) {\n'
    "    return nullptr;\n"
    "  }\n"
    "  return std::make_unique<content::CdmInfo>(\n"
    "      kWidevineKeySystem, Robustness::kSoftwareSecure, std::move(capability),\n"
    "      /*supports_sub_key_systems=*/false, kWidevineCdmDisplayName,\n"
    "      kWidevineCdmType, library);\n"
    "}\n"
    "#endif\n"
    "\n"
    "void AddSoftwareSecureWidevine(std::vector<content::CdmInfo>* cdms) {\n"
    "  DVLOG(1) << __func__;\n"
    "\n"
    "  // Proteus: see patch 0046. On Windows nothing else registers a module when no\n"
    "  // components are fetched.\n"
    "#if BUILDFLAG(ENABLE_LIBRARY_CDMS) && BUILDFLAG(IS_WIN)\n"
    "  if (auto beside = ProteusWidevineBesideTheBrowser()) {\n"
    "    cdms->push_back(*beside);\n"
    "  }\n"
    "#endif\n"
    "\n"
    "#if BUILDFLAG(IS_ANDROID)\n",
)

# On Linux the folder beside the browser takes the place of a module that came with it.
edit(
    REGISTRATION,
    "#if BUILDFLAG(BUNDLE_WIDEVINE_CDM)\n"
    "  bundled_widevine = GetBundledWidevine();\n"
    "#endif\n",
    "#if BUILDFLAG(BUNDLE_WIDEVINE_CDM)\n"
    "  bundled_widevine = GetBundledWidevine();\n"
    "#elif BUILDFLAG(ENABLE_LIBRARY_CDMS) && BUILDFLAG(IS_LINUX)\n"
    "  // Proteus: see patch 0046.\n"
    "  bundled_widevine = ProteusWidevineBesideTheBrowser();\n"
    "#endif\n",
)
