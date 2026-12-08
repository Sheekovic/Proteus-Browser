# Profiles and identities

A profile is a JSON file and a browser data folder. Its **identity** is everything a
website can read about the device: user agent and client hints, screen and its
scale, processor count, memory, graphics card (WebGL and WebGPU), fonts, voices,
media devices, languages, time zone, location, and a **noise seed** from which the
small differences of canvas, WebGL and audio readbacks are derived.

The kernel reads the identity once at start and hands it to every process it starts,
so the values agree in the page, in iframes and in workers, and native functions still
look native.

## Systems

| System | Browser it presents |
| --- | --- |
| `windows`, `macos`, `linux` | Google Chrome of the kernel's version |
| `android` | Chrome on a phone: phone screen, touch, mobile layout, the names that browser has or lacks |
| `ios` | Safari on an iPhone, including Safari's TLS and HTTP/2 handshake |

It is Chromium underneath: an iPhone profile can be told from real WebKit by a site
that probes engine behaviour. See
[Limitations](https://github.com/Sheekovic/Proteus-Browser/blob/kernel-and-manager/guide/limitations.md).

## Where an identity comes from

- **Generated** (the default): a Windows or Mac identity gets a graphics card that
  Chrome reported on a real computer, with that card's limits, extensions and shader
  precision, a processor it was seen with, and a screen that was read with its work
  area and pixel ratio. The whole is a plausible computer, not a copy of one.
- **Ready-made setups**: ordinary laptops, desktops and phones (`windows-laptop`,
  `macbook-air`, `pixel-8`, `iphone-15`, …). The hardware is that device's; the noise
  seed is new.
- **A real device's reading**: open the collector page on a device
  (**Device fingerprints → Read this computer's browser**, or `manager/ui/collect.html`
  served over HTTPS on another device), press **Read this device**, import the file,
  and choose it under **Device identity**. Profiles made from one reading are the same
  model of device, each with its own noise seed.

## The noise

Canvas, WebGL and audio readbacks carry a faint pattern from the profile's seed:
stable for a profile, different between profiles. It touches only content that
already differs between devices (text, curves, gradients), never flat fills or pixels
a page wrote itself, and reading the same thing twice gives the same answer. See
[[What sites measure]] to switch it to *real* or *blocked*.

## Hardware choices

Under **Advanced → Hardware** you can fix the processor threads and memory. Memory
must be a value that system's browser reports: 2, 4, 8, 16 or 32 GB on a computer;
1, 2, 4 or 8 on Android. Change them only for a reason: an odd mix is easier to tell
apart.

## Many profiles at once

Paste a proxy list into the bulk form (or use `POST /api/profiles/bulk`): each line
becomes a profile with a device of its own. Two profiles should not share one proxy
address; sites link them by it.

## Notes, tags and launch arguments

- **Tags** help you find profiles ("shop", "client A").
- **Notes** are free text for you.
- **Launch arguments** add your own browser switches (`--mute-audio`, no pictures,
  …). The switches Proteus sets for the identity (`--user-agent`, `--proxy-server`,
  `--lang`, `--disable-features`, …) are refused, since they would undo it.
