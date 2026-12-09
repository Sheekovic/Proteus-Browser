<sub>[← Proteus](../README.md) · [The API](api.md) · [Automation](automation.md) · [Updates](updates.md) · [Limitations](limitations.md)</sub>

# Driving a profile

## Puppeteer, Playwright and Selenium

A profile is driven by connecting to its browser. The profile was started by the
manager, without the switches those libraries start a browser with, so what a page
looks at stays a person's browser. Each profile has an address at the manager that
stays the same for as long as the profile exists, so a script needs its id and
nothing else:

```js
const address = 'ws://127.0.0.1:5310/api/profiles/<id>/cdp?start=1';

// Puppeteer. defaultViewport: null leaves the window as it is; without it Puppeteer
// sets the page area to 800 by 600, whatever the profile's screen.
const browser = await puppeteer.connect({ browserWSEndpoint: address, defaultViewport: null });

// Playwright. Use the context that is there: a new one would be a browser without
// the profile's cookies.
const browser = await chromium.connectOverCDP(address);
const page = await browser.contexts()[0].newPage();
```

`?start=1` starts the profile if it is stopped; without it a stopped profile answers
409. Disconnecting leaves the profile running (stop it with the API), and a script
connected to a profile that is stopped is told so at once. The manager joins the
script's connection to the browser and reads nothing of it, so the library speaks to
the browser itself. The browser's own listings are there too, with their addresses
written as addresses of this route: `/api/profiles/<id>/cdp/json/version`,
`/json/list` and `/json/protocol`.

The browser's own port is the other way in: a start's reply carries it as
`debuggerUrl` (`http://127.0.0.1:<port>`, a new port at each start), which is what
Selenium's driver needs, below, and what `puppeteer.connect({ browserURL })` takes.

[`manager/test/e2e/automation.mjs`](../manager/test/e2e/automation.mjs) checks it on the
real kernel, with a page that looks for what detection scripts look for. Driven by
either library, on kernel 158.0.8127.108: `navigator.webdriver` is false, nothing the
page logs is read by the debugger client (the page's own getter is not run), no names
are left on the page, the page area and pixel ratio stay the profile's, and a click is
the browser's own, placed on the screen where the window is, after the pointer moved
there. A function of the page that the script calls sees no trace of the script:
from the kernel of 0.1.10 (patch 0080) the code a debugger client runs in a page,
and code that code evaluates, is left out of the page's stacks, and a sloppy
function's `caller` is null for it, where before a stack had Puppeteer's
`pptr:evaluate` or Playwright's `eval` frame. With an older kernel, read from a page
rather than call into it.

On this address the library's input goes a hand's way. The manager reads what the
script sends and lets it all through as it came but input: a move of the pointer
travels from where the pointer was on a bent way, slowly at both ends; the button
goes down a moment after it arrives and stays down as long as a finger holds it;
keys come at a person's uneven pace; text put in at once (Playwright's `fill`,
Puppeteer's characters without a key) is typed key after key, up to 200 characters
(longer is put in at once, as a paste). The script gets each answer once the hand is
done, so it only takes longer: a click about half a second to a second. Moves the
manager adds are its own, and their answers are not passed on. `?hand=0` on the
address joins the two ends unread, as before 0.1.10. Selenium's driver connects to
the browser's own port and is not given a hand.

Profiles side by side stay what a person's windows are. A window under another is
still a shown window (the manager starts every profile with
`--disable-backgrounding-occluded-windows`), running at full speed, and from the
kernel of 0.1.10 (patch 0079) a page that is shown keeps the focus whatever window
has the system's: `document.hasFocus()` is true and `:focus` holds while a script
types into it. A tab behind another tab is hidden and loses the focus, with its
`blur`, as in any browser; the switches libraries add to keep hidden pages fast
are not used, since a hidden page whose timers are not slowed is a browser being
driven.

The manager's own commands do move as a hand does. `click`, `type` and `scroll`
(routes of the [API](api.md) and MCP tools, below) send the browser's own input:
the pointer starts where it was left and travels a bent way to a point somewhere
inside its target, slowly at both ends, taking longer for a far or a small one; the
button stays down for a moment; keys go down and up one after another at an uneven
pace, Shift before a capital; the wheel turns in notches. A page sees trusted
events with the moves that come before a click.

Selenium drives a browser through a driver program, and the stock one (chromedriver)
gives itself away: it keeps seven names on every page it drives
(`cdc_adoQpoasnfa76pfcZLmcfl_Array`, …), which is the first thing a site looks for.
The kernel folder has a `chromedriver` of its own, built with the kernel and of its
version, that does not make them. Point Selenium at it and at the running profile:

```python
from selenium import webdriver
from selenium.webdriver.chrome.service import Service

options = webdriver.ChromeOptions()
options.debugger_address = "127.0.0.1:53421"    # the profile's DevTools address
driver = webdriver.Chrome(service=Service(r"...\Proteus\kernel\chromedriver.exe"), options=options)
```

The same check, speaking to that driver as Selenium does, finds what it finds for the
two libraries: nothing of the above, and a page function the script calls sees an
`eval` frame in its stack. With the stock driver of the same version it finds the
seven names.

## On a Linux server

> [!NOTE]
> Proteus is released for Windows only from 0.1.11; this section describes the Linux
> bundle of 0.1.10 and earlier.

A profile of a Windows computer can run on a Linux server, and the manager does what
it can so that a page does not find the server under it. The same profile was read
with [the reading page](https://proteus-browser.com/reading.html) on
a Windows desktop with a graphics card and on an Ubuntu server with neither card,
screen nor sound: of 17,900 readings 144 differed, and 65 after what follows (61 since 0.1.6). The
manager does these by itself:

- **No screen, no window.** Where neither `DISPLAY` nor `WAYLAND_DISPLAY` is set the
  kernel is started with `--headless=new`; it would not start otherwise. A browser
  without a window has the bars of a window on Windows around its page, where a
  window on a virtual screen (`xvfb-run`) without a window manager has none at its
  sides, which no desktop has. So on a server, no virtual screen is the better way.
  (Up to 0.1.7 that window was stated at the screen's own size plus its bars, wider
  than the screen it was on: 2576 on a screen of 2560. It is now asked for a little
  smaller than the screen and lies inside it.)
- **A computer keeps its mouse.** Without a window Chrome tells a page there is no
  pointer (`(hover: none)`, `(pointer: none)`), which is a phone's answer or
  nobody's. A computer's profile started without a window answers as with one.
- **What Chrome leaves out on Linux.** `navigator.bluetooth` with its 13 interfaces
  and `navigator.share` are in Chrome on Windows, macOS and Android and not on
  Linux, and so is payment by a passkey (`extension:payment` of
  `PublicKeyCredential.getClientCapabilities()`). A profile that claims another system has them on a Linux machine too
  (Bluetooth says no adapter is there, as on a computer without one).
- **The fonts behind `monospace` and the other generic families.** Chrome on
  Windows draws `monospace` with Consolas, `serif` with Times New Roman, `sans-serif`
  with Arial; on Linux it asks the machine. A page that measured the same text in
  `monospace` and in Consolas got one width on Windows and two on the server (221.6
  and 222.8). After 0.1.7 a Windows profile started on a machine that is not Windows
  has Windows' choice written into the browser's own settings file, and the two
  agree. (`system-ui`, which is Segoe UI on Windows, is still the machine's.) A Mac
  profile started on a machine that is not a Mac is given a Mac's the same way:
  `monospace` is Menlo, `serif` Times, `sans-serif` Helvetica, `fantasy` Papyrus
  (before, `monospace` and Menlo read 221.6 and 220.8 on the server, `fantasy` and
  Papyrus 245.8 and 261.0). A family is written only when the profile claims its
  font, so `cursive` (Apple Chancery on a Mac) stays as it was. A Linux profile on
  Windows or a Mac read `monospace` as Consolas or Menlo and `cursive` as Comic
  Sans MS; it now has what Ubuntu's font configuration answers with (DejaVu Sans
  Mono, and Z003 and DejaVu Sans for `cursive` and `fantasy`), and its Liberation
  and Nimbus fonts are drawn with the shipped fonts of the same measures, so
  Liberation Sans is as wide as `sans-serif`, as it is on Linux. A phone's profile
  had the computer's `monospace` and `cursive` (Consolas and Comic Sans MS on
  Windows); an Android profile now has Droid Sans Mono and Dancing Script, which is
  what Android answers those names with, and an iPhone profile has WebKit's Courier,
  Snell Roundhand and Papyrus. Android has no font for `fantasy` or `math`, and an
  Android profile draws them as it draws a name no font has.

One thing was for the machine's owner, and is only with 0.1.5 or older. A server has
no sound card, and Chrome then gives a page 44,100 samples a second
(`new AudioContext().sampleRate`), where nearly every Windows computer gives 48,000.
Since 0.1.6 the kernel answers 48,000 by itself for a profile that names speakers, and
nothing has to be installed. On an older one a sound server with an output that goes
nowhere sets it right; read back, the profile then said 48000:

```bash
apt-get install -y pulseaudio
mkdir -p ~/.config/pulse
echo 'default-sample-rate = 48000' > ~/.config/pulse/daemon.conf
pulseaudio -n --daemonize=yes --exit-idle-time=-1 -L module-native-protocol-unix -L 'module-null-sink sink_name=speakers rate=48000 channels=2' -L module-always-sink
```

Read on the public pages with 0.1.7, from an Ubuntu server without card, screen or
sound, and without a proxy: a Linux and a Mac profile are held nothing against as
browsers, an iPhone profile reads "Trustworthy" on iphey.com, and a Windows profile
reads "an inconsistent browser fingerprint" there (70, where the same profile on a
Windows machine reads 100, with or without a graphics card). Three things told it,
each enough alone. The ways a page has of finding a font did not agree: a stand-in
for a Windows font was found by its width and not by `local()`, a face asked for as a
family ("Segoe UI Light") was not found, and some stand-ins were the very fonts
`sans-serif`, `serif` and `monospace` are drawn with, so a measure against those
found nothing. The profile named a graphics card and WebGPU had no adapter. And a
Windows 10 profile is told there where a Windows 11 one is not, and by its fonts, not
its version: it reads "Trustworthy" with any of the fonts Windows 11 added (the
Cascadia pair, the Segoe UI Variable three, or Sans Serif Collection and Segoe Fluent
Icons), and a Windows 11 profile without them does not. Whether iphey.com tells a
real Windows 10 computer the same way is not known. After 0.1.7 the manager gives stand-ins that are not the generic fonts
and, on a machine that is not Windows, only Windows 11 to a Windows profile; with the
kernel after 0.1.7 every way of finding a font agrees and a profile that names a card
has a WebGPU adapter on Linux. Six new Windows profiles out of six then read
"Trustworthy", 100. Every profile is also marked for its place there, as a server's address is a
data centre's and its clock is not the address's: that is the machine's and a proxy's
to answer, not the browser's. pixelscan.net goes by the address too: from the server
it reads "Proxy detected" and "Your Browser Fingerprint is inconsistent", and so does
the same profile run on a Windows desktop and sent through the server's address,
which without it reads "consistent" and "No proxy detected".
An Android profile read 95% on browserscan.net in two runs of seven from the server
("operating system does not match"), and 100% in the others: that page takes 5% from
an Android browser whose voices it has counted before it reports, a race inside the
page that a slow machine loses more often (on a Windows desktop: none in twelve).

What still tells a server, with all of that: there is no graphics card (see
[the limitations](limitations.md): WebGL is drawn in software with a shorter list of
extensions, the WebGPU adapter is the browser's software device under the claimed
card's name (none at all up to 0.1.7), drawing is slow), HEVC and AAC recording,
which Windows gives a browser, are missing, protected video needs Google Chrome
installed on the machine and has no PlayReady (Windows' own), and there is no passkey
of the machine (Windows Hello). (Up to 0.1.5 a keyboard's layout map also had 49 keys
where Windows has 48.) As root the kernel needs
`--no-sandbox` among the extra launch arguments; an ordinary user does not.

Chrome keeps only the last of a switch given twice. Up to 0.1.7 a `--disable-features`
or `--enable-features` among the extra launch arguments (or the `-blink-` forms of
them) therefore took away the manager's own list for that switch: a computer's profile
then had `navigator.globalPrivacyControl`, which Chrome on a computer has not, and,
with `--enable-features`, lost the Topics API, attribution reporting and fenced frames,
which it has. After 0.1.7 the two lists are joined, and where they disagree on a
feature the extra argument wins.

A machine reached over a remote desktop has Windows' animations turned off, and
Google Chrome there answers `(prefers-reduced-motion: reduce)`, which hardly any
computer does. Up to 0.1.7 a profile started on such a machine did the same; after it
every profile answers "no preference" (`--force-prefers-reduced-motion` among the
extra launch arguments turns it back). What is still the machine's there is the rate
at which frames are drawn: the same Chrome counted 33 a second over the remote
desktop, with a real card (see [the limitations](limitations.md)).

## What a profile's camera shows

A page that is allowed the camera of a profile gets a covered lens: a dark picture
with the grain of a sensor, each profile's its own, and a silent microphone. The room
this machine stands in and the voice in it are the same in every profile, so no
profile gives them away unless it is told to. The devices keep the names the profile
gives them, and the user is still asked before a page gets either.

A profile can show something else: set `cameraFile` (in the profile's settings, or
through the API) to the path of a `.y4m` or `.mjpeg` video, which the page then gets
in a loop with a silent microphone, or to `machine` for a video call: pages you allow
then get this machine's own camera and microphone. A profile saved before profiles
had devices of their own uses the machine's as before.

Each camera a profile lists can be opened, and offers the usual sizes up to the
largest its camera gives: a laptop's "HD" camera 1280 by 720, a MacBook's and a
phone's 1920 by 1080. Through the API a camera in `mediaDevices.videoInput` may say
its own, e.g. `{"label": "camera2 0, facing back", "width": 3840, "height": 2160}`
(with the kernel from 0.1.12).

## MCP (for AI assistants)

The manager is also a [Model Context Protocol](https://modelcontextprotocol.io)
server, so an assistant can create profiles, start them and work in them. It offers
29 tools: profiles (`list_profiles`, `create_profile`, `create_profiles`, `duplicate_profile`,
`update_profile`, `delete_profile`, `start_profile`, `stop_profile`, `new_identity`), proxies
(`check_proxy`), the handshake report (`transport_report`), ready-made setups (`list_presets`), devices and settings, and the browser itself (`list_tabs`, `open_tab`, `navigate`, `page_text`,
`click`, `type`, `scroll`, `evaluate`, `screenshot`, `close_tab`, `get_cookies`, `set_cookies`).

- Assistants that connect over HTTP use `http://127.0.0.1:5310/mcp` while the manager
  runs.
- Assistants that start a program and talk to it use the bridge, which forwards to
  the running manager:

  ```json
  { "mcpServers": { "proteus": { "command": "node", "args": ["/path/to/manager/src/mcp-stdio.ts"] } } }
  ```

[`.claude/skills/proteus`](../.claude/skills/proteus/SKILL.md) is a skill that teaches an
assistant to do all of this: Claude Code picks it up by itself inside this repository,
and copying the folder to `~/.claude/skills/` makes it available everywhere.
A Proteus folder has it as `skill/proteus`. Settings, under "AI assistant", has a
prompt ready to paste into any assistant: where the skill is on this computer, the
manager's addresses, Proteus's own driver and what Proteus gives a script (also
`GET /api/ai-prompt`).

The API and the MCP endpoint have no login. They answer only requests addressed to
localhost and refuse requests from other websites' pages. Whoever can reach them can
run scripts in your profiles' pages and read their cookies, which is the point of
them — so do not put the manager's port behind a proxy that others can reach.
