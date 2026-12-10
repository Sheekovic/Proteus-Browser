"""Applies the in-place edits of patch 0113 to a Chromium checkout: an iPhone profile's
gamepad list, clocks and recordable types are Safari's.

Read from Safari 27.2 on an iPhone (2026-12-10) beside an iPhone profile on Windows:

  read                                   Safari on an iPhone        iPhone profile
  navigator.getGamepads().length         0                          8
  smallest step of performance.now()     1 ms                       0.1 ms
  performance.timeOrigin                 whole milliseconds         a fraction
  MediaRecorder.isTypeSupported()        WebM with VP8, VP9 or      those, and AV1 and
                                         Opus; MP4                  H.264 in WebM,
                                                                    Matroska, PCM

- Safari's list of gamepads holds the connected ones up to the highest index, and is
  empty with none; Chrome's always has eight places. An iPhone profile's list now
  ends at its last connected gamepad: indices are unchanged.
- Safari coarsens a page's clocks to a millisecond where the page is not
  cross-origin isolated (Chrome to a tenth). An iPhone profile's are coarsened as
  Safari's, which also gives timeOrigin whole milliseconds.
- isTypeSupported() answers no for the types Safari does not record. A page that asks
  before recording, as pages do, then records WebM with VP8 or VP9, or MP4, which
  this browser records as well.
usage: 0113_iphone_gamepads_clocks_recorder.py <chromium-src-dir>"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
GAMEPAD = "third_party/blink/renderer/modules/gamepad/navigator_gamepad.cc"
CLAMPER = "third_party/blink/renderer/core/timing/time_clamper.cc"
RECORDER = "third_party/blink/renderer/modules/mediarecorder/media_recorder.cc"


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


# An iPhone's profile: a phone's without client hints (Safari sends none).
IPHONE = (
    "  const base::proteus::Config& proteus = base::proteus::GetConfig();\n"
    "  const bool iphone = proteus.active && proteus.mobile && !proteus.ua_data;\n"
)

# Gamepads: no empty places after the last connected one.
edit(
    GAMEPAD,
    '#include "base/metrics/histogram_macros.h"\n',
    '#include "base/metrics/histogram_macros.h"\n'
    '#include "base/proteus/proteus_config.h"\n',
)
edit(
    GAMEPAD,
    "  HeapVector<Member<Gamepad>> result =\n"
    "      NavigatorGamepad::From(navigator).Gamepads();\n"
    "  return result;\n"
    "}\n",
    "  HeapVector<Member<Gamepad>> result =\n"
    "      NavigatorGamepad::From(navigator).Gamepads();\n"
    "  // Proteus: see patch 0113. Safari's list ends at the last connected gamepad.\n"
    + IPHONE +
    "  if (iphone) {\n"
    "    while (!result.empty() && !result.back()) {\n"
    "      result.pop_back();\n"
    "    }\n"
    "  }\n"
    "  return result;\n"
    "}\n",
)

# Clocks: a millisecond, as Safari's, where the page is not cross-origin isolated.
edit(
    CLAMPER,
    '#include "base/bit_cast.h"\n',
    '#include "base/bit_cast.h"\n'
    '#include "base/proteus/proteus_config.h"\n',
)
edit(
    CLAMPER,
    "  int resolution = cross_origin_isolated_capability\n"
    "                       ? kFineResolutionMicroseconds\n"
    "                       : kCoarseResolutionMicroseconds;\n",
    "  int resolution = cross_origin_isolated_capability\n"
    "                       ? kFineResolutionMicroseconds\n"
    "                       : kCoarseResolutionMicroseconds;\n"
    "  {\n"
    "    // Proteus: see patch 0113. Safari coarsens a page's clocks to a\n"
    "    // millisecond.\n"
    + IPHONE.replace("  ", "    ", 2) +
    "    if (iphone && !cross_origin_isolated_capability) {\n"
    "      resolution = 1000;\n"
    "    }\n"
    "  }\n",
)

# Recordable types: those Safari records.
edit(
    RECORDER,
    '#include "base/time/time.h"\n',
    '#include "base/proteus/proteus_config.h"\n'
    '#include "base/time/time.h"\n',
)
edit(
    RECORDER,
    "bool MediaRecorder::isTypeSupported(ExecutionContext* context,\n"
    "                                    const String& type) {\n",
    "// Proteus: see patch 0113. True for a type Safari on an iPhone does not record:\n"
    "// Matroska, and WebM with another codec than VP8, VP9 or Opus.\n"
    "static bool ProteusSafariDoesNotRecord(const ContentType& content_type) {\n"
    + IPHONE +
    "  if (!iphone) {\n"
    "    return false;\n"
    "  }\n"
    "  const String type = content_type.GetType().ToAsciiLower();\n"
    '  if (type == "video/x-matroska") {\n'
    "    return true;\n"
    "  }\n"
    '  if (type != "video/webm" && type != "audio/webm") {\n'
    "    return false;\n"
    "  }\n"
    '  for (const String& codec : content_type.Parameter("codecs").Split(",")) {\n'
    "    const String name = codec.StripWhiteSpace().ToAsciiLower();\n"
    '    if (!name.empty() && !name.starts_with("vp8") && !name.starts_with("vp9") &&\n'
    '        !name.starts_with("vp09") && name != "opus") {\n'
    "      return true;\n"
    "    }\n"
    "  }\n"
    "  return false;\n"
    "}\n"
    "\n"
    "bool MediaRecorder::isTypeSupported(ExecutionContext* context,\n"
    "                                    const String& type) {\n"
    "  if (ProteusSafariDoesNotRecord(ContentType(type))) {\n"
    "    return false;  // Proteus: see patch 0113.\n"
    "  }\n",
)
