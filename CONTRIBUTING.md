# Contributing to Proteus

Thank you for helping. Proteus has two halves, and they are worked on differently:

| | What it is | Where | What you need |
| --- | --- | --- | --- |
| **Manager** | Node.js program: profiles, the window, the API, proxies | [`manager/`](manager) | Node.js 24 or newer |
| **Kernel** | Chromium 158 with Proteus's patches | [`kernel/`](kernel) | A Chromium checkout and a build machine (about 100 GB of disk, 32 GB of RAM, hours) |

Most useful contributions need no kernel build: manager fixes, tests, documentation,
detection reports and readings from real devices.

## Before you start

- **Look for an existing issue**, or open one, before larger work, so that nobody
  does the same thing twice and the design can be agreed first.
- **Detection reports are welcome.** If a site or test page tells a Proteus profile
  from a real browser, open a *Detection report* issue with the page, what it
  flagged and the profile's system. That is how most improvements start.
- **Read [`ROADMAP.md`](ROADMAP.md)** for what is planned and what is done.

## Working on the manager

```bash
cd manager
npm test                                   # every test; no browser needed (a stand-in kernel is used)
PROTEUS_HOME=/tmp/proteus-dev node src/main.ts --port 5399 --open
```

- TypeScript runs directly with Node's type stripping: no build step, and no
  TypeScript-only syntax that needs one (no `enum`, no parameter properties).
- Use a throwaway `PROTEUS_HOME` and a spare `--port` while developing, so your own
  profiles are never touched.
- Add or change a test with every change. Tests must not reach the internet: use
  the stand-in kernel and local servers.
- The API is documented in [`guide/api.md`](guide/api.md) and the assistant skill in
  [`.claude/skills/proteus/SKILL.md`](.claude/skills/proteus/SKILL.md); update both when
  a route or field changes.

## Working on the kernel

Kernel changes live in two places:

- [`kernel/src/`](kernel/src) holds files that are Proteus's own (`proteus_*.cc`),
  copied into the Chromium tree as they are.
- [`kernel/scripts/edits/`](kernel/scripts/edits) holds numbered Python scripts, each
  making small, anchored edits to Chromium's own files. Each script checks that its
  anchor is found exactly once and can be run again safely.

Before asking for a build, check an edit without one:

```bash
python3 kernel/scripts/check-edits.py /path/to/chromium/src Linux kernel/scripts/edits/00NN_*.py kernel/src
```

It applies the edits to copies and has the compiler read each changed file with the
build's own flags. It never runs the build tool in your build folder.

Every kernel change comes with a test in [`kernel/tests/`](kernel/tests): a small page
that prints a `RESULT` line, and a `<name>.test.sh` that checks it, including a
*control* case that shows the test can fail. Tests named `*-win` run on Windows only.
Windows is checked first: most users run it.

## Rules for every change

- **Original work only.** Do not copy code, data or text from commercial anti-detect
  browsers or other closed products. Studying how something behaves is fine; the
  code that results must be written for Proteus.
- **Real values, not invented ones.** A value a profile reports should come from a
  real device's reading or from how the real browser behaves, never be made up.
- **No secrets in the repository.** No proxy lines, cookies, tokens or server
  addresses in code, tests, logs or screenshots.
- **One subject per pull request**, with a description of what changed, why, and how
  it was tested.
- **Commit messages** say what is now true in the first line ("A profile lists the
  fingerprinting interfaces each site read"), and why in the body.

## Licence

By contributing you agree that your work is released under the project's
[BSD 3-Clause License](LICENSE).
