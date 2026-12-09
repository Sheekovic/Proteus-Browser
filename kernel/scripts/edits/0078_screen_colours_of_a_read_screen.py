"""Applies the in-place edit of patch 0078 to a Chromium checkout: a profile whose screen
was read says what that screen shows.

Patch 0042 made the dynamic-range and color-gamut media features follow the system a
profile claims: a Windows or Linux computer shows neither a high dynamic range nor the
P3 gamut, a Mac P3, an iPhone both, and an Android phone was left as it came, which
is the machine's monitor. Two phones were read since (Chrome 158 on a Galaxy S26 Ultra
and a Galaxy Z Fold7, donated 2026-12-09):

  (dynamic-range: high)        true on both
  (color-gamut: srgb)          true on both
  (color-gamut: p3)            false on both

A high range without the P3 gamut is none of 0042's three answers, and it is the
screen's, not the system's: an Android phone with an LCD panel has no high range. So
the profile's screen may now say it (screen.dynamicRange "high" or "standard",
screen.colorGamut "srgb", "p3" or "rec2020"), and what it says comes before 0042's
rule. The manager says it for a phone that was read; a profile that says nothing
answers as before. DevTools' emulation of the features still wins.
usage: 0078_screen_colours_of_a_read_screen.py <chromium-src-dir>   (after 0042)"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
MEDIA = "third_party/blink/renderer/core/css/media_values.cc"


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


# The range. 0042 put its own answer at the top of the function.
edit(
    MEDIA,
    "  if (const int colours = ProteusScreenColours(); colours >= 0) {\n"
    "    return colours == 2;\n"
    "  }\n",
    "  // Proteus: see patch 0078. What a read screen shows comes first.\n"
    "  if (const auto& screen = base::proteus::GetConfig().screen;\n"
    "      screen && screen->dynamic_range >= 0) {\n"
    "    return screen->dynamic_range == 1;\n"
    "  }\n"
    "  if (const int colours = ProteusScreenColours(); colours >= 0) {\n"
    "    return colours == 2;\n"
    "  }\n",
)

# The gamut, after DevTools' emulation.
edit(
    MEDIA,
    "  if (const int colours = ProteusScreenColours();\n"
    "      !override_value && colours >= 0) {\n",
    "  // Proteus: see patch 0078. What a read screen shows comes first.\n"
    "  if (const auto& screen = base::proteus::GetConfig().screen;\n"
    "      !override_value && screen && screen->color_gamut >= 0) {\n"
    "    return screen->color_gamut == 0   ? ColorSpaceGamut::SRGB\n"
    "           : screen->color_gamut == 1 ? ColorSpaceGamut::P3\n"
    "                                      : ColorSpaceGamut::BT2020;\n"
    "  }\n"
    "  if (const int colours = ProteusScreenColours();\n"
    "      !override_value && colours >= 0) {\n",
)
