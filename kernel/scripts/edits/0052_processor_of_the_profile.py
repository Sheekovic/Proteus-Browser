"""Applies the in-place edits of patch 0052 to a Chromium checkout: how strong a
processor a page is told of comes from the profile.

Chrome 158 tells a page `navigator.cpuPerformance`: 1 to 4, worked out in the browser
process from the machine's processor, which is mostly from how many cores it has. A
profile says how many cores its computer has (`navigator.hardwareConcurrency`), and
the two did not agree: a profile of 24 cores on a server of 8 said 3, where a
computer of 24 says 4, and every profile on one machine said the machine's number.
A profile that states its cores now says what Chrome says of a processor with that
many: 1 for one core, 2 up to four, 3 up to ten, 4 above, and 4 for an Apple
processor of eight or more.
usage: 0052_processor_of_the_profile.py <chromium-src-dir>"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
PERFORMANCE_CC = "third_party/blink/renderer/core/frame/navigator_cpu_performance.cc"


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
    PERFORMANCE_CC,
    '#include "third_party/blink/renderer/core/frame/navigator_cpu_performance.h"\n'
    "\n",
    '#include "third_party/blink/renderer/core/frame/navigator_cpu_performance.h"\n'
    "\n"
    '#include "base/proteus/proteus_config.h"\n',
)

edit(
    PERFORMANCE_CC,
    "uint16_t NavigatorCPUPerformance::cpuPerformance(Navigator& navigator) {\n",
    "uint16_t NavigatorCPUPerformance::cpuPerformance(Navigator& navigator) {\n"
    "  // Patch 0052: the processor the profile states, by the rules of\n"
    "  // content/browser/cpu_performance for a processor it knows only the cores\n"
    "  // of.\n"
    "  if (const base::proteus::Config& config = base::proteus::GetConfig();\n"
    "      config.hardware_concurrency) {\n"
    "    const int cores = *config.hardware_concurrency;\n"
    "    const bool apple = config.navigator_platform == \"MacIntel\" &&\n"
    "                       config.ua_data &&\n"
    "                       config.ua_data->architecture == \"arm\";\n"
    "    if (cores <= 1) {\n"
    "      return 1;\n"
    "    }\n"
    "    if (cores <= 4) {\n"
    "      return 2;\n"
    "    }\n"
    "    if (cores <= 10) {\n"
    "      return apple && cores >= 8 ? 4 : 3;\n"
    "    }\n"
    "    return 4;\n"
    "  }\n",
)
