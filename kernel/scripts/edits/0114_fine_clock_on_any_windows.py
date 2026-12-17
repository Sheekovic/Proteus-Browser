"""Applies the in-place edits of patch 0114 to a Chromium checkout: on Windows the
kernel's clock is the fine one (QueryPerformanceCounter) on every machine.

Read from Google Chrome and Proteus on a Windows server without a graphics card
(2026-12-14 and 17) beside the same on a server with an RTX 4060:

  read                                   server without a card    server with a card
  smallest step of performance.now()     1 ms (4 readings of 4)   0.1 ms

Chrome on Windows takes the fine clock where the processor says its time counter
runs steadily. Where it does not say so, as on most virtual servers, the browser was
to toss a coin at each start (a field trial, crbug.com/410560675) and tell its other
processes the outcome. But the clock is chosen the first time anything asks the time,
and where that comes before the command line is read, the coin is never tossed and
the coarse clock stays: Chromium's own comment says all clients in the field ended up
there. Every page then has a clock that steps by a millisecond, which hardly any
computer shows, and the manager's --force-high-res-timeticks=enabled came too late
to change it.

The fine clock is now taken wherever Windows has a performance counter at all, which
it has on every version Chrome runs on, in every process alike. Where the counter is
steady the choice was already this one, so nothing changes on most computers.
usage: 0114_fine_clock_on_any_windows.py <chromium-src-dir>"""
import pathlib
import sys

SRC = pathlib.Path(sys.argv[1])
TIME_WIN = "base/time/time_win.cc"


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
    TIME_WIN,
    "    eligible_for_high_res_time_ticks =\n"
    "        cpu.has_non_stop_time_stamp_counter() || force_high_res_time_ticks;\n"
    "  }\n",
    "    eligible_for_high_res_time_ticks =\n"
    "        cpu.has_non_stop_time_stamp_counter() || force_high_res_time_ticks;\n"
    "    // Proteus: see patch 0114. The fine clock wherever the counter works, also\n"
    "    // where the coin above was never tossed (no command line yet).\n"
    "    eligible_for_high_res_time_ticks = true;\n"
    "  }\n",
)
