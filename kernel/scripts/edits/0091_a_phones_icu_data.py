"""Applies the in-place edit of patch 0091 to a Chromium checkout: a profile can run on
the ICU data Chrome on Android has.

ICU is what a browser knows of the world's languages: the currencies, collations and
calendars Intl offers, their names in each language, how numbers and dates are
written. Chrome on Android ships a smaller file of it than Chrome on a computer
(third_party/icu/android/icudtl.dat, 9.1 MB beside 10.7). Read on a Galaxy S26 Ultra
and a Galaxy Z Fold7: Intl.supportedValuesOf("currency") lists 73 currencies and
"collation" 11 (with "dict"); an Android profile listed a computer's 159 and 10. A
kernel run on Android's file lists 73 and 11, the same as the phones, and the other
lists (calendars, numbering systems, time zones, units) as before.

The browser now passes --proteus-icu-data on to every process it starts, and each
process loads the ICU data from the file of that name in the kernel's folder (a bare
name ending in .dat; anything else, or a file that is not there, leaves icudtl.dat).
The manager gives an Android profile icudtl-android.dat, which a release has beside
icudtl.dat (release/package.sh).
usage: 0091_a_phones_icu_data.py <chromium-src-dir>   (after 0001)"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
ICU = "base/i18n/icu_util.cc"
CCBC = "chrome/browser/chrome_content_browser_client.cc"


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
    ICU,
    '#include "base/compiler_specific.h"\n',
    '#include "base/command_line.h"\n'
    '#include "base/compiler_specific.h"\n',
)

edit(
    ICU,
    "void LazyInitIcuDataFile() {\n",
    "// Proteus: see patch 0091. The ICU data file a profile names on the command\n"
    "// line, in the kernel's folder; |fallback| where it names none, or none that\n"
    "// is a bare file name ending in .dat.\n"
    "std::string ProteusIcuDataFileName(const char* fallback) {\n"
    "  if (!CommandLine::InitializedForCurrentProcess()) {\n"
    "    return fallback;\n"
    "  }\n"
    "  const std::string name =\n"
    '      CommandLine::ForCurrentProcess()->GetSwitchValueASCII("proteus-icu-data");\n'
    "  if (name.size() < 5 || name.size() > 64 ||\n"
    '      name.compare(name.size() - 4, 4, ".dat") != 0) {\n'
    "    return fallback;\n"
    "  }\n"
    "  for (const char c : name) {\n"
    "    if (!((c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '-' ||\n"
    "          c == '_' || c == '.')) {\n"
    "      return fallback;\n"
    "    }\n"
    "  }\n"
    "  return name;\n"
    "}\n"
    "\n"
    "void LazyInitIcuDataFile() {\n",
)

edit(
    ICU,
    "  data_path = data_path.AppendASCII(kIcuDataFileName);\n",
    "  // Proteus: see patch 0091.\n"
    "  {\n"
    "    const FilePath named =\n"
    "        data_path.AppendASCII(ProteusIcuDataFileName(kIcuDataFileName));\n"
    "    data_path = PathExists(named) ? named\n"
    "                                  : data_path.AppendASCII(kIcuDataFileName);\n"
    "  }\n",
)

edit(
    CCBC,
    "    command_line->AppendSwitchASCII(base::proteus::kConfigDataSwitch,\n"
    "                                    proteus_config.serialized);\n"
    "  }\n",
    "    command_line->AppendSwitchASCII(base::proteus::kConfigDataSwitch,\n"
    "                                    proteus_config.serialized);\n"
    "  }\n"
    "  // Proteus: see patch 0091. Every process loads the profile's ICU data.\n"
    "  if (const base::CommandLine& browser_command_line =\n"
    "          *base::CommandLine::ForCurrentProcess();\n"
    '      browser_command_line.HasSwitch("proteus-icu-data") &&\n'
    '      !command_line->HasSwitch("proteus-icu-data")) {\n'
    "    command_line->AppendSwitchASCII(\n"
    '        "proteus-icu-data",\n'
    '        browser_command_line.GetSwitchValueASCII("proteus-icu-data"));\n'
    "  }\n",
)
