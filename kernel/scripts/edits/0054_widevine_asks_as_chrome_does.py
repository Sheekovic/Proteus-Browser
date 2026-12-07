"""Applies the in-place edit of patch 0054 to a Chromium checkout: on Windows the
Widevine module is shown the browser's files, as Google Chrome shows it its own.

A page can ask the Widevine key system for a licence request and read the message the
module writes, without sending it anywhere. In Google Chrome on Windows the first
message is two bytes (08 04): a request for the service's certificate, after which
the real request travels encrypted. In a Chromium build with the same module the
first message was the real request itself, some 1,700 readable bytes that state the
client (company_name Google, model_name ChromeCDM, platform Windows, the module's
version). One read of that message told the two apart, and iphey.com does read it:
a Windows profile was "Unreliable" there with "an inconsistent browser fingerprint",
and "Trustworthy" as soon as the module was taken away.

What decides it is whether the browser hands the module its own files to check
(CDM host verification). Chromium does that only in a Google Chrome build. It is now
done in every Windows build: the browser is not a build Google has signed, so the
check does not pass, but the module was asked as Chrome asks it and answers as it
answers there. Read back: the first message is the two bytes, and the same profile
is "Trustworthy" with a score of 100.

A service that asks for a verified browser is still not answered by this.
usage: 0054_widevine_asks_as_chrome_does.py <chromium-src-dir>"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
OPTIONS = "media/media_options.gni"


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


# Stated as an argument in args.gn it would also hold for the Linux tools a cross build
# makes on the way, where the file's own assert refuses it; the default is changed.
edit(
    OPTIONS,
    "  enable_cdm_host_verification =\n"
    "      enable_library_cdms && (is_mac || is_win) && is_chrome_branded &&\n"
    "      !is_chrome_for_testing_branded\n",
    "  # Patch 0054: on Windows in every build, so the Widevine module answers a page\n"
    "  # as it does in Google Chrome.\n"
    "  enable_cdm_host_verification =\n"
    "      enable_library_cdms &&\n"
    "      (is_win || (is_mac && is_chrome_branded &&\n"
    "                  !is_chrome_for_testing_branded))\n",
)
