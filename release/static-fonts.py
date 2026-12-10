"""Cuts each variable font of a fonts folder into one file per weight, and removes the
variable file.

The kernel lays the folder's fonts out to pages as installed fonts (patch 0033). On
Windows the page's process is handed each file as a single face, and a variable font's
single face is its default instance: an Android profile drew bold Roboto with the
regular one's widths ("x" 7.938 pixels at 16, where a Galaxy's Chrome measures 8.141),
and so for every weight and every variable font. One file per named weight is a face
of that weight, as an installed family of separate files is: text in Roboto Bold then
measures what it does on the phone.

The weight axis is cut at each weight a named instance of the font has, upright and,
where the font has an italic axis (Android's Roboto), slanted; other axes stay at
their default (Roboto's width at 100). Each face is named as a family of separate
files names its faces, from the named instance (Android's Roboto has no STAT entry for
some of its weights, from which fontTools would name them), and its file by the
family: Roboto-BoldItalic.ttf.

What a browser reads from the file as a whole stays the variable file's in every
weight: the average character width of the OS/2 table and the head table's glyph box,
from which a text field is sized (kernel patch 0088). On the phone one file serves
every weight, and a field in bold Roboto is as wide as in regular (read on a Galaxy
Z Fold7); fontTools would work both out anew for each weight.

A large font (Noto Sans JP, some 9 MB, the stand-in for Android's Chinese, Japanese
and Korean) keeps Regular and Bold only, which is what text asks of it nearly always:
nine of it would double the size of a release.

Android's Roboto and Noto Serif state a Windows ascent and descent (OS/2 usWin*) that
Google Fonts' builds of them, which came with Proteus up to 0.1.12, do not: Roboto's
2146 and 555 for 1946 and 512, Noto Serif's descent 600 for 797. Windows lays text out
by those, and a profile of a computer that draws a claimed font with one of them (a Mac
profile's Helvetica Neue and Avenir, with Roboto) read an ascent of 17 pixels at 16
where the Mac reads 15. Each keeps the Windows metrics of the build before. A phone
profile is not touched: Android draws by the hhea table (kernel patch 0089).

usage: static-fonts.py <fonts dir>     (needs fontTools: python3-fonttools)"""
import io
import pathlib
import sys

try:
    from fontTools.ttLib import TTFont
    from fontTools.varLib import instancer
except ImportError:
    sys.exit("static-fonts.py needs fontTools (apt install python3-fonttools, or pip install fonttools)")

FOLDER = pathlib.Path(sys.argv[1])


def name_face(font, family, style, weight):
    """Names a face as a family of separate files does: the four styles of the family
    under its own name, every other weight as a family of its own name and weight
    with the whole family's name beside it (name IDs 16 and 17)."""
    italic = "Italic" in style.split()
    upright = " ".join(word for word in style.split() if word != "Italic") or "Regular"
    ribbi = upright in ("Regular", "Bold")
    full = family if style == "Regular" else "%s %s" % (family, style)
    names = font["name"]
    for name_id in (1, 2, 4, 6, 16, 17):
        names.removeNames(nameID=name_id)
    if ribbi:
        legacy_family, legacy_style = family, style
    else:
        legacy_family, legacy_style = "%s %s" % (family, upright), "Italic" if italic else "Regular"
        names.setName(family, 16, 3, 1, 0x409)
        names.setName(style, 17, 3, 1, 0x409)
    names.setName(legacy_family, 1, 3, 1, 0x409)
    names.setName(legacy_style, 2, 3, 1, 0x409)
    names.setName(full, 4, 3, 1, 0x409)
    names.setName("%s-%s" % (family.replace(" ", ""), style.replace(" ", "")), 6, 3, 1, 0x409)
    os2 = font["OS/2"]
    os2.usWeightClass = weight
    bold = upright == "Bold"
    os2.fsSelection = (os2.fsSelection & ~0b1100001) | (1 if italic else 0) | (0b100000 if bold else 0) | (
        0b1000000 if not italic and not bold else 0)
    font["head"].macStyle = (1 if bold else 0) | (2 if italic else 0)
LARGE = 3_000_000
KEPT_AXES = ("wght", "ital")

for path in sorted(FOLDER.glob("*.ttf")):
    font = TTFont(path)
    if "fvar" not in font:
        continue
    axes = {axis.axisTag: axis for axis in font["fvar"].axes}
    if "wght" not in axes:
        continue
    defaults = {tag: axis.defaultValue for tag, axis in axes.items()}
    styles = {}
    for instance in font["fvar"].instances:
        if all(instance.coordinates.get(tag, value) == value
               for tag, value in defaults.items() if tag not in KEPT_AXES):
            location = dict(defaults, **instance.coordinates)
            styles[tuple(sorted(location.items()))] = font["name"].getDebugName(instance.subfamilyNameID)
    if not styles:
        styles[tuple(sorted(defaults.items()))] = "Regular"
    if path.stat().st_size > LARGE:
        styles = {key: style for key, style in styles.items() if dict(key)["wght"] in (400, 700)}
    family = font["name"].getDebugName(16) or font["name"].getDebugName(1)
    average = font["OS/2"].xAvgCharWidth
    box = (font["head"].xMin, font["head"].xMax)
    # Read first and removed before the weights are written: Android names its variable
    # Roboto "Roboto-Regular.ttf", the name of the regular weight's file.
    data = path.read_bytes()
    path.unlink()
    for key, style in sorted(styles.items()):
        location = dict(key)
        static = instancer.instantiateVariableFont(TTFont(io.BytesIO(data)), location)
        static["OS/2"].xAvgCharWidth = average
        static.recalcBBoxes = False
        static["head"].xMin, static["head"].xMax = box
        name_face(static, family, style, int(location["wght"]))
        target = FOLDER / ("%s-%s.ttf" % (family.replace(" ", ""), style.replace(" ", "")))
        static.save(target)
        print("%s: %s" % (target.name, ", ".join("%s %g" % item for item in sorted(location.items()))))

# The Windows ascent and descent of the build before (see above), in the font's units.
WINDOWS_METRICS = {"Roboto": (1946, 512), "Noto Serif": (2189, 797)}
for path in sorted(FOLDER.glob("*.ttf")):
    font = TTFont(path)
    family = font["name"].getDebugName(16) or font["name"].getDebugName(1)
    if family not in WINDOWS_METRICS or "OS/2" not in font:
        continue
    ascent, descent = WINDOWS_METRICS[family]
    if (font["OS/2"].usWinAscent, font["OS/2"].usWinDescent) == (ascent, descent):
        continue
    font["OS/2"].usWinAscent, font["OS/2"].usWinDescent = ascent, descent
    font.recalcBBoxes = False
    data = io.BytesIO()
    font.save(data)
    path.write_bytes(data.getvalue())
    print("%s: Windows ascent %d, descent %d" % (path.name, ascent, descent))
