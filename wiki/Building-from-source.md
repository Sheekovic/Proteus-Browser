# Building from source

## Running the manager from the repository

You need [Node.js](https://nodejs.org) 24 or newer and a built kernel.

```bash
cd manager
PROTEUS_KERNEL=/path/to/chrome node src/main.ts --open
```

| Switch or variable | What it does |
| --- | --- |
| `--open` | Shows the manager in a window of its own |
| `--open-browser` | Uses your usual browser instead |
| `PROTEUS_KERNEL` | Names the kernel the first time; remembered afterwards (Settings) |
| `--port <n>`, `PROTEUS_PORT` | Another port than 5310 |
| `PROTEUS_HOME` | Another data folder |

The manager has no dependencies beyond Node's standard library. Its tests need no
browser: `npm test` in `manager/`.

## Building the kernel

The kernel is Chromium **158.0.8127.108** (pinned in `kernel/CHROMIUM_VERSION`) with
the patches in `kernel/patches` applied in order; BoringSSL's, ANGLE's and V8's patches
are kept apart in `kernel/patches/boringssl`, `kernel/patches/angle` and `kernel/patches/v8`.

A Chromium build needs a capable machine: roughly 100 GB of disk, 32 GB of RAM, and
hours for the first build.

1. Fetch that Chromium release and its dependencies, following
   [Chromium's instructions](https://chromium.googlesource.com/chromium/src/+/main/docs/get_the_code.md).
2. Apply the patches:
   ```bash
   cd chromium/src
   git am /path/to/Proteus/kernel/patches/*.patch
   git -C third_party/boringssl/src am /path/to/Proteus/kernel/patches/boringssl/*.patch
   git -C third_party/angle am /path/to/Proteus/kernel/patches/angle/*.patch
   git -C v8 am /path/to/Proteus/kernel/patches/v8/*.patch
   ```
3. Configure with `kernel/args.gn` and build:
   ```bash
   gn gen out/Release --args="$(cat /path/to/Proteus/kernel/args.gn)"
   autoninja -C out/Release chrome
   ```

## Working on kernel changes

New changes are kept as Proteus's own files in `kernel/src/` and numbered edit
scripts in `kernel/scripts/edits/`. `kernel/scripts/check-edits.py` checks them
against a checkout without a build; `kernel/tests/` holds a test for each. See
[CONTRIBUTING.md](https://github.com/Sheekovic/Proteus-Browser/blob/kernel-and-manager/CONTRIBUTING.md).
