"""Checks kernel edits without a build: do their anchors exist, and does the edited
source compile?

A kernel build takes hours, and an edit that was never applied may name an anchor the
source does not have or hold C++ that does not compile. This applies the given edit
scripts to copies of the files they name, in a scratch folder, and has the compiler
read each edited .cc with the flags the build folder holds for it (-fsyntax-only: no
object is written). The checkout and the build folder are only read, and no build tool
is run: ninja itself deletes a build log it finds too old.

It is not a build. Linking, the other platforms' branches and what the code does are
left to the build and the tests.

usage: check-edits.py <chromium-src-dir> <build-dir-name> <edit.py or kernel/src copy>...
       e.g. check-edits.py /path/to/src Linux kernel/scripts/edits/0061_*.py
       (the build folder may be Windows': Win)
"""
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

if len(sys.argv) < 4:
    sys.exit(__doc__)
SRC = pathlib.Path(sys.argv[1]).resolve()
OUT = SRC / "out" / sys.argv[2]
ARGS = [pathlib.Path(p).resolve() for p in sys.argv[3:]]
EDITS = [p for p in ARGS if p.is_file()]
# A folder is a copy of kernel/src: its files that differ from the checkout's are
# put in first, as the build puts them, and checked like edited ones.
OVERLAYS = [p for p in ARGS if p.is_dir()]
SCRATCH = pathlib.Path(tempfile.mkdtemp(prefix="proteus-check-"))
failed = False

overlaid = set()
for overlay in OVERLAYS:
    for path in overlay.rglob("*"):
        rel = path.relative_to(overlay).as_posix()
        if not path.is_file() or not rel.endswith((".cc", ".h", ".mm")):
            continue
        if (SRC / rel).is_file() and (SRC / rel).read_bytes() == path.read_bytes():
            continue
        (SCRATCH / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(path, SCRATCH / rel)
        overlaid.add(rel)

# 1. Copies of the files the edits name, edited.
named = set()
for script in EDITS:
    named.update(re.findall(r'"([a-z_0-9/-]+/(?:[a-z_0-9-]+\.(?:cc|h|mm|css)|BUILD\.gn))"', script.read_text(encoding="utf-8")))
for rel in sorted(named - overlaid):
    if (SRC / rel).is_file():
        (SCRATCH / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(SRC / rel, SCRATCH / rel)
before = {rel: (SCRATCH / rel).read_bytes() for rel in named if (SCRATCH / rel).is_file()}
for script in EDITS:
    run = subprocess.run([sys.executable, "-B", str(script), str(SCRATCH)], capture_output=True, text=True)
    if run.returncode != 0:
        failed = True
        print("ANCHOR", script.name)
        print("  " + (run.stderr or run.stdout).strip()[:600])
changed = sorted(rel for rel, data in before.items() if (SCRATCH / rel).read_bytes() != data)
# An unchanged copy would shadow the checkout's file for nothing.
for rel in before:
    if rel not in changed and rel not in overlaid:
        (SCRATCH / rel).unlink()
changed = sorted(set(changed) | overlaid)
print("edited: %d files" % len(changed))

# 2. The compiler reads each edited .cc with the build folder's own flags for it.
toolchain = (OUT / "toolchain.ninja").read_text()
rule = re.search(r"^rule cxx\n  command = (.*)$", toolchain, re.M).group(1)
# Windows' compiler takes its options in another spelling.
WINDOWS = "clang-cl" in rule
for rel in changed:
    if not rel.endswith(".cc"):
        continue
    stem = pathlib.Path(rel).stem
    found = None
    top = rel.split("/")[0]
    for ninja in (OUT / "obj" / top).rglob("*.ninja"):
        text = ninja.read_text(errors="replace")
        edge = re.search(r"^build \S+/%s\.o(?:bj)?: cxx %s\b.*$" % (re.escape(stem), re.escape("../../" + rel)), text, re.M)
        if edge:
            found = (text, edge)
            break
    if found is None and not (SRC / rel).is_file():
        # A new file, which the build folder does not know yet: the flags of another
        # file of its folder, which an edit adds it beside.
        folder = re.escape("../../" + str(pathlib.PurePosixPath(rel).parent) + "/")
        for ninja in (OUT / "obj" / top).rglob("*.ninja"):
            text = ninja.read_text(errors="replace")
            edge = re.search(r"^build \S+\.o(?:bj)?: cxx %s[a-z_0-9]+\.cc\b.*$" % folder, text, re.M)
            if edge:
                found = (text, edge)
                break
    if found is None:
        print("SKIP  ", rel, "(not built for this platform)")
        continue
    text, edge = found
    values = dict(re.findall(r"^(\w+) = (.*)$", text, re.M))
    values.update(dict(re.findall(r"^  (\w+) = (.*)$", text[edge.end():].split("\nbuild ", 1)[0], re.M)))
    values.update({"in": str(SCRATCH / rel), "out": "/dev/null"})
    command = rule
    for _ in range(4):
        command = re.sub(r"\$\{(\w+)\}|\$(\w+)", lambda m: values.get(m.group(1) or m.group(2), ""), command)
    command = command.replace("$ ", " ").replace("$:", ":").replace("$$", "$")
    # A file may include a header by its own folder's name ("x.h"): the copy's folder
    # lacks it, so the checkout's folder is searched for quoted includes.
    home = SRC / pathlib.Path(rel).parent
    # First on the include path, so an edited header is the one that is read.
    if WINDOWS:
        command = re.sub(r" /Fo\S+", " /Zs", command, count=1).replace(" /showIncludes:user", "")
        command = command.replace("clang-cl ", "clang-cl /I%s /I%s " % (SCRATCH, home), 1)
    else:
        command = re.sub(r" -MF \S+", " -MF %s" % (SCRATCH / "dep.d"), command)
        command = command.replace(" -c ", " -fsyntax-only -c ", 1)
        command = command.replace("clang++ ", "clang++ -I%s -iquote %s " % (SCRATCH, home), 1)
    run = subprocess.run(command, shell=True, cwd=OUT, capture_output=True, text=True)
    if run.returncode == 0:
        print("OK    ", rel)
    else:
        failed = True
        print("FAIL  ", rel)
        plain = re.sub(r"\x1b\[[0-9;]*m", "", run.stderr + run.stdout)
        errors = [line for line in plain.splitlines() if "error" in line][:8]
        print("\n".join("  " + line[:300] for line in errors) or "  " + plain[:600])
shutil.rmtree(SCRATCH, ignore_errors=True)
sys.exit(1 if failed else 0)
