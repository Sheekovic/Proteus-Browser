# Installing

Proteus comes as one folder with everything in it: the kernel, the manager, the
Node.js runtime it needs, and the fonts profiles are drawn with. There is no
installer that changes your system.

## Windows 10 and 11 (64-bit)

1. Download `Proteus-…-win-x64.zip` from the [latest release](https://github.com/Sheekovic/Proteus-Browser/releases/latest).
2. Unpack it anywhere you can write to (for example `Documents\Proteus`).
3. Run **`Start Proteus.cmd`**. To get a Start-menu entry and a desktop shortcut,
   run **`Install Proteus.cmd`** first; it needs no administrator rights.

Windows warns before running it, because nothing is code-signed yet: choose
*More info*, then *Run anyway*.

## Linux (64-bit)

1. Download `Proteus-…-linux-x64.tar.xz` from the [latest release](https://github.com/Sheekovic/Proteus-Browser/releases/latest).
2. Unpack: `tar xf Proteus-*-linux-x64.tar.xz`
3. Run `./start-proteus.sh`

On systems that restrict unprivileged user namespaces (Ubuntu 23.10 and later), the
start script says so and names the one command that lets the browser use its
sandbox: `sudo ./linux-sandbox.sh --install`.

## Where your data lives

Profiles, settings and browser data are kept apart from the program folder, so an
update or a new download never touches them:

| System | Data folder |
| --- | --- |
| Windows | `%APPDATA%\Proteus` |
| Linux | `~/.proteus` |

Set `PROTEUS_HOME` to use another folder.

## Starting with the computer

Tick the option under **Settings**. It is off until you do.

## Next

[[Your first profile]]
