"""Applies the in-place edits of patch 0086 to a Chromium checkout: performance.memory
in an Android profile is what Chrome on that phone reports.

performance.memory gives a page three sizes of its script's heap. Two things decide
them, and on an Android phone both differ from a computer:

  - How exact they are. Chrome gives the exact sizes only to a page whose process is
    locked to its site (window_performance.cc). On a computer every process is; on
    Android only the sites a user signed in to are, and every other page gets each
    size rounded up to one of a hundred steps (memory_info.cc), read again at most
    every twenty minutes. Both Galaxies read showed such a step (3140000000 and
    3760000000) where the profile showed an exact one.
  - The limit, jsHeapSizeLimit, is what V8 sets aside for the heap from the device's
    memory: on Android a quarter of it, with a smaller young generation below 8 GB
    (heap.cc, under V8_OS_ANDROID). A computer with 8 GB or more has 4 GB and 96 MB,
    4395630592, which no phone with less than 16 GB has. The manager works the
    phone's out from its memory and gives it in the configuration
    (jsHeapSizeLimit); the kernel reports it, rounded as Chrome rounds it.

Only what the page is told changes: the heap the kernel gives a page's script is the
machine's.
usage: 0086_a_phones_script_memory.py <chromium-src-dir>"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
MEMORY_INFO = "third_party/blink/renderer/core/timing/memory_info.cc"
WINDOW_PERFORMANCE = "third_party/blink/renderer/core/timing/window_performance.cc"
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


# The limit the profile's device has.
edit(
    MEMORY_INFO,
    '#include "base/memory/raw_ptr_exclusion.h"\n',
    '#include "base/memory/raw_ptr_exclusion.h"\n' + PROTEUS_INCLUDE,
)
edit(
    MEMORY_INFO,
    "  info.js_heap_size_limit = heap_statistics.heap_size_limit();\n",
    "  info.js_heap_size_limit = heap_statistics.heap_size_limit();\n"
    "  // Proteus: see patch 0086. The profile's device's.\n"
    "  if (const std::optional<uint64_t>& limit =\n"
    "          base::proteus::GetConfig().js_heap_size_limit) {\n"
    "    info.js_heap_size_limit = static_cast<size_t>(*limit);\n"
    "  }\n",
)

# Rounded, as for a page on Android whose process is not locked to its site.
edit(
    WINDOW_PERFORMANCE,
    '#include "base/containers/span.h"\n',
    '#include "base/containers/span.h"\n' + PROTEUS_INCLUDE,
)
edit(
    WINDOW_PERFORMANCE,
    "  const bool is_locked_to_site = Platform::Current()->IsLockedToSite();\n",
    "  // Proteus: see patch 0086. Chrome on Android locks few sites to a process.\n"
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  const bool proteus_android = proteus.active && proteus.mobile &&\n"
    "                               proteus.ua_data &&\n"
    '                               proteus.ua_data->platform == "Android";\n'
    "  const bool is_locked_to_site =\n"
    "      Platform::Current()->IsLockedToSite() && !proteus_android;\n",
)
