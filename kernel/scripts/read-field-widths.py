"""Reads from Windows' own font files what Chrome on Windows makes a text field's width
from, for the fonts a Windows profile claims, and prints the table of edit 0060.

Chrome on Windows sizes an <input> of 20 characters as 19 times the advance of the
letter x (rounded up when its fraction is a half or more) plus the width of the font's
glyph box, and a <textarea> as its columns times that advance. Both come from the font
file, so a stand-in font gives another width (see the edit). Checked on Windows 11:
36 fields in nine fonts, two weights and two sizes were as wide as these numbers say.

Per family: unitsPerEm, the advance of x and the glyph box's width (head's xMax less
xMin), for the regular face and for the bold one (the regular's again where the family
has no bold face). Families without a letter x (symbol fonts) and those whose file has
no plain "Regular" face by that family name (variable fonts) are left out.

usage: read-field-widths.py [fonts dir, default C:/Windows/Fonts]
       read-field-widths.py --linux <folder of Ubuntu Desktop's unpacked font packages>
       (the second prints edit 0075's table: the OS/2 average in place of the x advance)
Run on Windows, from the repository's root."""
import os
import re
import struct
import sys

# Names Windows answers to with another font's file.
ALIAS = {
    "MS Sans Serif": "Microsoft Sans Serif",
    "MS Shell Dlg": "Microsoft Sans Serif",
    "MS Shell Dlg 2": "Tahoma",
    "MS Serif": "Times New Roman",
}


def tables(data, offset):
    count = struct.unpack_from(">H", data, offset + 4)[0]
    out = {}
    for i in range(count):
        tag, _, start, length = struct.unpack_from(">4sLLL", data, offset + 12 + 16 * i)
        out[tag.decode("latin1")] = (start, length)
    return out


def names(data, table):
    start, _ = table
    _, count, strings = struct.unpack_from(">HHH", data, start)
    found = {}
    for i in range(count):
        platform, _, language, name_id, length, at = struct.unpack_from(">HHHHHH", data, start + 6 + 12 * i)
        if name_id not in (1, 2, 16, 17) or platform != 3 or language != 0x409:
            continue
        found[name_id] = data[start + strings + at:start + strings + at + length].decode("utf-16-be", "replace")
    return found.get(16, found.get(1, "?")), found.get(17, found.get(2, "?"))


def glyph_of(data, t, code):
    start = t["cmap"][0]
    count = struct.unpack_from(">H", data, start + 2)[0]
    best = None
    for i in range(count):
        platform, encoding, at = struct.unpack_from(">HHL", data, start + 4 + 8 * i)
        if platform == 3 and encoding in (1, 10):
            fmt = struct.unpack_from(">H", data, start + at)[0]
            if fmt == 4 and (best is None or encoding == 1):
                best = start + at
    if best is None:
        return 0
    seg = struct.unpack_from(">H", data, best + 6)[0] // 2
    ends = best + 14
    starts = ends + 2 * seg + 2
    deltas = starts + 2 * seg
    ranges = deltas + 2 * seg
    for i in range(seg):
        end = struct.unpack_from(">H", data, ends + 2 * i)[0]
        if code > end:
            continue
        first = struct.unpack_from(">H", data, starts + 2 * i)[0]
        if code < first:
            return 0
        delta = struct.unpack_from(">h", data, deltas + 2 * i)[0]
        offset = struct.unpack_from(">H", data, ranges + 2 * i)[0]
        if offset == 0:
            return (code + delta) & 0xFFFF
        glyph = struct.unpack_from(">H", data, ranges + 2 * i + offset + 2 * (code - first))[0]
        return (glyph + delta) & 0xFFFF if glyph else 0
    return 0


def x_advance(data, t):
    if "cmap" not in t or "hmtx" not in t:
        return 0
    glyph = glyph_of(data, t, ord("x"))
    if not glyph:
        return 0
    long_count = struct.unpack_from(">H", data, t["hhea"][0] + 34)[0]
    return struct.unpack_from(">H", data, t["hmtx"][0] + 4 * min(glyph, long_count - 1))[0]


def face(data, offset):
    t = tables(data, offset)
    if not all(k in t for k in ("head", "hhea", "name")):
        return None
    head = t["head"][0]
    upem = struct.unpack_from(">H", data, head + 18)[0]
    x_min, _, x_max, _ = struct.unpack_from(">hhhh", data, head + 36)
    family, style = names(data, t["name"])
    return family, style, upem, x_advance(data, t), x_max - x_min


def linux_face(data, offset):
    """family, weight, upright, unitsPerEm, OS/2 average (the box where there is
    none, as FreeType does), glyph box width"""
    t = tables(data, offset)
    if not all(k in t for k in ("head", "name", "OS/2")):
        return None
    head = t["head"][0]
    upem = struct.unpack_from(">H", data, head + 18)[0]
    x_min, _, x_max, _ = struct.unpack_from(">hhhh", data, head + 36)
    os2 = t["OS/2"][0]
    average = struct.unpack_from(">h", data, os2 + 2)[0]
    weight = struct.unpack_from(">H", data, os2 + 4)[0]
    selection = struct.unpack_from(">H", data, os2 + 62)[0]
    family, _ = names(data, t["name"])
    return family, weight, not selection & 0x201, upem, average or x_max - x_min, x_max - x_min


def font_files(folder):
    for root, _, files in os.walk(folder):
        for name in sorted(files):
            if name.lower().endswith((".ttf", ".ttc", ".otf")):
                yield os.path.join(root, name)


def faces_of(path, read):
    with open(path, "rb") as handle:
        data = handle.read()
    offsets = [0]
    if data[:4] == b"ttcf":
        count = struct.unpack_from(">L", data, 8)[0]
        offsets = list(struct.unpack_from(">%dL" % count, data, 12))
    for offset in offsets:
        try:
            row = read(data, offset)
        except struct.error:
            row = None
        if row:
            yield row


def css_pick(weights, wanted):
    """The weight CSS font matching takes for `wanted` among `weights`."""
    if wanted in weights:
        return wanted
    if wanted <= 500:
        # Up to 500 first, then lighter, then heavier.
        order = (sorted(w for w in weights if wanted < w <= 500) +
                 sorted((w for w in weights if w < wanted), reverse=True) +
                 sorted(w for w in weights if w > 500))
    else:
        # Heavier first, then lighter.
        order = (sorted(w for w in weights if w > wanted) +
                 sorted((w for w in weights if w < wanted), reverse=True))
    return order[0]


def linux_main(folder):
    """The table of edit 0075: what Chrome on Linux sizes a text field from, for the
    fonts a Linux profile claims, from a folder of Ubuntu's font files (the font
    packages of its Desktop manifest, unpacked). The upright face CSS takes for 400
    and for 700; a variable font's OS/2 table is that of every weight. It prints every
    claimed family it finds; the edit keeps the 24 whose fields were measured with
    Chrome on Linux and agreed."""
    found, slanted = {}, {}
    for path in font_files(folder):
        for family, weight, upright, upem, average, box in faces_of(path, linux_face):
            (found if upright else slanted).setdefault(family, {}).setdefault(weight, (upem, average, box))
    # A family that has slanted faces alone (Z003) is drawn with them.
    for family, faces in slanted.items():
        found.setdefault(family, faces)
    source = open("manager/src/fingerprint.ts", encoding="utf-8").read().replace("\r", "")
    fonts = source[source.index("const FONTS:"):]
    listed = re.findall(r"'([^']+)'", re.search(r"linux: \[(.*?)\],", fonts, re.S).group(1))
    for name in listed:
        faces = found.get(name)
        if not faces:
            print("# not found: " + name, file=sys.stderr)
            continue
        regular = faces[css_pick(list(faces), 400)]
        bold = faces[css_pick(list(faces), 700)]
        print('    "%s": (%d, %d, %d, %d, %d, %d),' % ((name.lower(),) + regular + bold))


def read_fonts(folder):
    found = {}
    for name in sorted(os.listdir(folder)):
        if not name.lower().endswith((".ttf", ".ttc", ".otf")):
            continue
        with open(os.path.join(folder, name), "rb") as handle:
            data = handle.read()
        offsets = [0]
        if data[:4] == b"ttcf":
            count = struct.unpack_from(">L", data, 8)[0]
            offsets = list(struct.unpack_from(">%dL" % count, data, 12))
        for offset in offsets:
            try:
                row = face(data, offset)
            except struct.error:
                row = None
            if row:
                found.setdefault(row[0], {})[row[1]] = row[2:]
    return found


def claimed_fonts():
    source = open("manager/src/fingerprint.ts", encoding="utf-8").read().replace("\r", "")
    fonts = source[source.index("const FONTS:"):]
    listed = re.findall(r"'([^']+)'", re.search(r"windows: \[(.*?)\],\n  macos:", fonts, re.S).group(1))
    for name in ("WINDOWS_11_FONTS", "WINDOWS_10_FONTS"):
        listed += re.findall(r"'([^']+)'", re.search(name + r"[^=]*= \[(.*?)\];", source, re.S).group(1))
    return listed


def main():
    if len(sys.argv) > 2 and sys.argv[1] == "--linux":
        linux_main(sys.argv[2])
        return
    found = read_fonts(sys.argv[1] if len(sys.argv) > 1 else "C:/Windows/Fonts")
    left_out = []
    for name in claimed_fonts():
        faces = found.get(ALIAS.get(name, name), {})
        regular = faces.get("Regular")
        if not regular or not regular[1]:
            left_out.append(name)
            continue
        bold = faces.get("Bold", regular)
        print('    "%s": (%d, %d, %d, %d, %d, %d),' % ((name.lower(),) + regular + bold))
    print("# left out: " + ", ".join(left_out), file=sys.stderr)


main()
