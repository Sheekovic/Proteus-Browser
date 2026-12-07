"""Applies the in-place edit of patch 0055 to a Chromium checkout: the PlayReady key
systems on Windows, as Google Chrome has them.

Google Chrome on Windows 11 answers a page that asks for
"com.microsoft.playready.recommendation" (and its ".3000" where the machine's card can
protect video); a Chromium build says there is no such key system. A page that asks
`navigator.requestMediaKeySystemAccess` for both names tells the two apart at once.

The work is done by Windows itself (Windows.Media.Protection.PlayReady.dll), so
nothing is shipped or copied. Chromium has the code and builds it only in a Google
Chrome build; it is now built in every Windows build. What a profile's browser answers
is what Chrome on the same machine answers: on a Windows without the module, or
older than Windows 11, still nothing.
usage: 0055_playready_as_chrome_has_it.py <chromium-src-dir>"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
PLAYREADY = "components/cdm/common/playready.gni"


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


# As in 0054: an argument in args.gn would also reach the Linux tools of a cross build,
# where the file's assert refuses it; the default is changed.
edit(
    PLAYREADY,
    "  enable_playready = is_win && is_chrome_branded\n",
    "  # Patch 0055: in every Windows build.\n"
    "  enable_playready = is_win\n",
)
