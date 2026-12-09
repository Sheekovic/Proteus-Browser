# Roadmap

What is being worked on, in order, and what is done. An item is ticked when it is
built, tested and committed, not when it is started. Items are added as real use
shows what is missing; the ones marked *(needs)* wait for something outside the code.

## 1. Proxies you can rely on

A profile is only as good as its proxy, and proxies are where real use differs most
from tests.

- [x] Survive a residential proxy: time limits, several lookup services, retries, IPv4 for WebRTC
- [x] Check a proxy before using it: where it comes out, how fast, from the UI, the API and MCP
- [x] SOCKS5 against a real provider
- [x] A long session: what happens when the exit changes or goes away while browsing
- [x] The exit address of every profile, running or stopped, in the interface, the API and MCP
- [x] A start that does not wait for an exit already seen twice
- [x] A proxy that changes its exit moves the running profile: time zone, languages, position and WebRTC address become the new exit's in the open pages, their workers and every later process, without a restart (edit 0043, `place.json`); a proxy check moves it at once
- [x] A machine without a graphics card (a server, a virtual machine, a remote desktop): pages found no WebGL at all. Seen by its display adapters and drawn in software, on Windows with Direct3D's own software device, where WebGL reads as it does on a card; the WebGPU adapter of a profile that names a card does not call itself a fallback (edit 0044)
- [x] WebGPU on a Windows machine without a graphics card: a page asking for an adapter got none. A profile that names a card is given Windows' own software device under Direct3D 12, whose features and limits read as a card's; the subgroup sizes an adapter states are the claimed vendor's, on any machine (edit 0045)

## 2. Managing many profiles

- [x] Edit a profile from the interface (name, proxy, place, start page)
- [x] Duplicate a profile
- [x] Create many at once, each with its own identity and its own proxy from a list
- [x] Cookies in the interface: export a profile's, import a session into it
- [x] Tags, and filtering by them
- [x] Ready-made setups to choose from: common laptops, desktops and phones
- [x] One shape for a profile's state in every API and MCP reply
- [x] A report of the TLS and HTTP/2 shape a profile's browser makes, beside the version it claims

## 3. Proof that it works

- [x] The whole kernel test suite and the end-to-end test on Linux, on the current kernel
- [x] The Linux sandbox helper's install step, run for real: on Ubuntu 24.04, as an ordinary user, the kernel refused to start with its sandbox before ("No usable sandbox"), started after `linux-sandbox.sh --install`, and refused again after `--remove`
- [x] A check of the public detection sites that judges every verdict, to run by hand or from a scheduler, so a regression is noticed
- [ ] Windows 10, macOS hosts *(needs: machines)*
- [x] A check that Puppeteer and Playwright, driving a profile, leave nothing a page can tell them by
- [x] A Windows profile on a Linux server, read beside itself on a Windows desktop (144 of 17,900 readings differed, 65 now): started without a window where there is no screen, a computer keeps its mouse there (`hover`, `pointer`), and it has the Bluetooth and share interfaces Chrome leaves out on Linux
- [x] On a machine without sound a page read 44,100 samples a second and not the 48,000 of a Windows computer. A profile that names speakers reads 48,000 there (edit 0051, in the kernel of 0.1.6; with 0.1.5 a null sound output, see the automation guide)
- [x] A keyboard's layout map on a Linux machine without a window had 49 keys, Windows 48: a yen key, and "<" beside the left Shift. A profile that claims Windows has Windows' 48 (edit 0051, in the kernel of 0.1.6)
- [x] `navigator.cpuPerformance`, which Chrome 158 works out from the machine's processor, from the cores the profile states: a profile of 24 cores on a machine of 8 said 3 where a computer of 24 says 4 (edit 0052, in the kernel of 0.1.6). Read again on the server with both edits, the Windows profile differs from itself on a desktop in 61 readings, 65 before
- [x] Light or dark from the profile: `prefers-color-scheme` was the machine's setting, one answer for every profile on it. A profile can state `colorScheme` ("light" or "dark"; empty keeps the machine's, a new profile is light), in its settings, the API and the assistant's tools (edit 0053, in the kernel of 0.1.6)
- [ ] The monitor's rate: a page that counts `requestAnimationFrame` reads how often this machine's monitor is drawn (144 on the desktop the readings were made on), the same in every profile on it. Tried: frames begun by a clock of the profile's rate and not by the monitor's signal. Without a window, and on the Linux build, a page then counts the rate stated (30, 60, 75 and 120 were read back). In a real window on Windows with a card it does not: a frame is shown when the monitor is next drawn, so 60 on a monitor of 144 read 48 (every third drawing), and with drawing not waiting for the monitor 56, uneven, which no monitor gives. Not put in. *(needs: frames shown by a clock of their own on Windows, or only the rates a monitor's own divides into)*
- [x] One address per profile for Puppeteer and Playwright (`ws://127.0.0.1:5310/api/profiles/<id>/cdp`): the same at every start, starts a stopped profile with `?start=1`, and joins the script to the browser without reading what they say
- [x] The same for Selenium: a driver program built with the kernel, which leaves none of the names the stock one does
- [x] A page that reads a browser (`docs/reading.html`) and a tool that reads Google Chrome and a profile with it and lists every difference (`manager/tools/compare-chrome.mjs`): some 17,900 readings, about 60 differing
- [x] Clicks, typing and scrolling as a hand does, for programs and assistants that drive a profile (`manager/src/hand.ts`; routes and MCP tools `click`, `type`, `scroll`): read back in a page as trusted events with the pointer's way before the click

## 4. A kernel that gives less away

- [x] Media devices: the number, kind and names of cameras, microphones and speakers from the profile
- [x] Generated Windows and Mac identities with a graphics card's real capabilities, from published readings of real browsers
- [ ] The same for Linux and for phones — phones: an iPhone profile has what Safari on an iPhone 17 Pro Max was read to say its card can do (every iPhone names the same card), and a Galaxy that was read (SM-S948B, Adreno 840) is a phone a generated identity can be, with its card's own limits (`manager/tools/build-phone-caps.mjs`). Left: the other Android phones in the list, which still name a card without its limits, and Linux *(needs: readings of those)*
- [x] Screens from readings, each with the pixel ratio it was read at, and the browser started at that ratio
- [ ] Card, screen, memory and fonts from one reading, so an identity is one computer's and not a plausible mix *(needs: whole readings; the published model keeps them apart)*
- [x] An iPhone profile without what Safari was read not to have, and an Android one without what a phone's Chrome was read not to have
- [x] The members of every interface, not only the most looked-at: the configuration reaches the kernel's child processes deflated, so there is room for all of them
- [x] Static members, constants, and what a browser has in a page and not in a worker: read back, an Android profile has nothing its phone lacks and an iPhone profile four things nothing can remove
- [x] One screen, whatever the machine has; a Mac's work area below its menu bar
- [x] A camera picture from a video file instead of the machine's camera, with a silent microphone
- [x] Battery and network information that fit the claimed device
- [x] A phone profile's voices as its browser was read to list them: 92 from Chrome on a Galaxy, 68 from Safari on an iPhone, same names, languages and order
- [x] A voice's address (`voiceURI`) from the profile, as Safari's is not its name, and an empty first answer followed by the event, as Chrome on a phone gives
- [x] A memory value its browser can report, fitting the processor, and checked when set by hand
- [x] A TLS hello like stock Chrome's: without the experiment a Chromium build adds to it
- [x] Safari's TLS and HTTP/2 shape for iPhone profiles, as recorded from an iPhone (not over HTTP/3, which they do not use)
- [x] The machine's languages saved in the profile at its first start, so it is the same profile on another computer
- [x] What Google's own Chrome has and a Chromium build lacks, found by reading both: the Privacy Sandbox names (switched on for computer profiles), two voices' names as Chrome spells them
- [x] WebGL 2 for the half of the cards that state 23 uniform buffer bindings (edit 0047), and a context that cannot be made names the profile's card and not the machine's
- [x] The Widevine key system, with the module of a Chrome or Edge installed on the machine (edit 0046) — on Windows; a service that asks for a verified browser is not answered by that
- [x] The Widevine module's first message as Google Chrome's: a page can read the licence request the module writes, and in a Chromium build it was the whole request with the client described in it (some 1,700 bytes) where Chrome writes two bytes asking for the service's certificate. iphey.com reads it: a Windows profile was "Unreliable" (90) there in 0.1.4 to 0.1.6 and "Trustworthy" (100) once the module was taken away. On Windows the browser now shows the module its own files as Chrome does, and the message is Chrome's two bytes with the module in place (edit 0054, in the kernel of 0.1.7; `kernel/tests/widevine.test.sh`)
- [x] The PlayReady key systems Chrome on Windows 11 answers (`com.microsoft.playready.recommendation` and its `.3000`): the kernel answered neither, so two questions told it from Chrome. Windows does the work and Chromium builds the code only for Google Chrome; it is now built in every Windows build (edit 0055, in the kernel of 0.1.7). Read beside Chrome 158 on one machine: eight key-system names in five askings each, the same answers. A machine whose card cannot protect video answers nothing, as Chrome there (`kernel/tests/playready.test.sh`, which opens a window: a browser without one has no protected video)
- [x] A link's `hrefTranslate`, the one name left that Google Chrome had and a profile had not (it is there when the translating service is, which a profile does not start). A Chrome profile's pages have the member and the service stays off; a Safari profile has none, as Safari (edit 0056, in the kernel after 0.1.7). Read beside Chrome 158 with the reading page, which now also asks for the Widevine module's first message and the hardware-secure PlayReady key system: 17,911 readings the same, and the 15 that differ are a profile's own claims and its window
- [ ] A Windows profile on a machine that is not Windows has that machine's CSS system colours: read on Windows 11 and on a Linux server, nine of 42 names differ in the light scheme (`ActiveText`, `LinkText`, `VisitedText`, `ButtonFace` and its three likes, `GrayText`, `Highlight`) and `Highlight` in the dark; a red `ActiveText` is one of creepjs's signs of a browser without a window. And Chrome on Linux styles a `select` and a slider its own way (`rgb(239, 239, 239)` and `rgb(157, 150, 142)`, where Windows has `rgb(255, 255, 255)` and `rgb(16, 16, 16)`). Edit 0059 is built into the Linux kernel and passes its test (`syscolors`, 2026-12-08). Left: a Mac profile's colours, read now from Google Chrome on a Mac (macOS 26.6): twelve names differ from a Mac profile on Windows; edit 0067 is built into both kernels and passes its checks (in `syscolors` and `syscolors-win`, 2026-12-09). The nine Windows colours of edit 0059 were read the same in Google Chrome on a second Windows machine (a server with an RTX 4060).
- [ ] A text field's own width follows the font it is drawn with, not the font claimed: read from one Windows profile, an `<input>` is 177 wide on Windows and 205 on a Linux server, a `<textarea>` 168 and 182, a time field 98 and 104. The stand-ins have the advance widths of Arial and Courier New and not the average and largest widths their files state, which is what a field's width is made from, and `monospace` on Windows is Consolas, which has no stand-in of its measures. Chrome on Windows makes the width from the advance of the letter x and the font's glyph box (36 fields measured on Windows 11 agree with that, from the font files' numbers). Edit 0060, a table of those numbers for 65 of Windows' fonts (`kernel/scripts/read-field-widths.py`) and its test (`fieldwidth`): built into the Linux kernel, and the test passes (2026-12-08). Left: a Mac profile's fields *(needs: a reading of a Mac's fonts)*
- [x] A Windows profile on Linux has the machine's system font: `font: menu`, `small-caption` and `status-bar` read Arial 16px where Windows has "Segoe UI" 12px, and text in `system-ui` is not as wide as in Segoe UI, which it is on Windows. Edits 0061 and 0066 (the built kernel drew `system-ui` with the default font, because the system font's lookup did not try the stand-ins of a font the machine lacks), built into the Linux kernel and passing `sysfont` (2026-12-08). (The other generic families are done in the manager, after 0.1.7: `monospace` is Consolas, and so on.)
- [x] An Android or Linux profile on Windows draws emoji with Windows' Segoe UI Emoji, though it claims Noto Color Emoji, which comes with Proteus, and a canvas that draws an emoji is read back as Windows'. Edit 0064: on the Windows kernel built with it (2026-12-08), an Android profile's emoji are as wide in `sans-serif` and in an unknown family as in Noto Color Emoji, and a Windows profile's are not (`emoji-win`). (A Windows profile on Linux keeps Noto Color Emoji: Segoe UI Emoji may not be passed on.)
- [x] An Android profile styles its form controls with the machine's sheets: a select is white on Windows, a slider rgb(16, 16, 16), and neither system gives it android.css; a phone has linux.css and android.css. Edit 0065, built into both kernels (2026-12-08): a select rgb(239, 239, 239) and a slider rgb(157, 150, 142) on both (`syscolors-win`, `syscolors`).
- [ ] An Android profile draws `system-ui` with the machine's system font (Segoe UI on Windows, the desktop's on Linux) where a phone has its default typeface, Roboto. Edit 0063 (with 0066 on Linux), built into both kernels and passing `syscolors-win` and `sysfont` (2026-12-08). Left: an Android profile's text field is 166 wide on Windows and 185 on Linux, and which a phone has has not been read *(needs: a phone's reading)*
- [ ] The same the other way round: a Linux profile on Windows has Windows' system colours (the same nine names, and `Highlight` in the dark scheme) and Windows' fonts for menus, small captions and the status bar. An Android profile has them too, and Chrome on Android takes both from where Chrome on Linux does (from the source; no phone was read for it). Edit 0062 is built into the Windows kernel and passes its test (`syscolors-win`, 2026-12-08). A Linux profile's text fields on Windows now have Linux's widths: edit 0075, a table read from Ubuntu 24.04's font files (96 fields measured with the Linux kernel and those fonts agree with it), is built into the Windows kernel and passes its test (`fieldwidth-win`, 2026-12-09). Left after it: a Mac or iPhone profile on either system has that system's colours and fonts *(needs: a reading of each)*
- [x] The software WebGPU adapter of a Linux machine (edit 0057) lists three texture-compression features of a phone's card and prefers `rgba8unorm`. Edit 0058 is built into the Linux kernel and passes its test (`voices`, 2026-12-08). Google Chrome on a second Windows machine (a server with an RTX 4060) agrees with what it gives: 22 features, none of the three, and `bgra8unorm`
- [ ] A page that times real work on the card (a compute benchmark, as iphey runs) measures this machine's card whatever the profile names: a fast card under a modest name can be told from its speed
- [x] A Windows profile on a Linux machine was told by iphey.com ("an inconsistent browser fingerprint", 70; read with 0.1.7 on an Ubuntu server), where a Linux, a Mac and an iPhone profile on the same server were not. It went by three things, found by reading what its checker gathers before it sends it, and each alone was enough. The ways of looking for a font did not agree: of the 74 fonts of Windows it knows, measuring text found 62, measuring before `serif` only 59 and asking by name (`local()`) 38, where Windows finds 74 in every way (a stand-in was not found by name when its full name is "Arimo Regular", a face Windows answers to as a family, "Segoe UI Light", was not measured, and a stand-in that is what `sans-serif` is drawn with did not change the text before it). There was no WebGPU adapter for a profile that names a card (edit 0057: the browser's own software device, as edit 0045 gave Windows its own). And a Windows 10 profile is told there by its fonts and not by its version (with the fonts Windows 11 added, any two or three of them, it reads "Trustworthy"; a Windows 11 profile without them does not; whether a real Windows 10 computer is told the same way needs one to read), so a new Windows profile on a machine that is not Windows is Windows 11. After the three, on the same server: 6 of 6 fresh Windows profiles "Trustworthy", 100 (after 0.1.7; the kernel part needs the next kernel)
- [x] VP9, AV1 and H.264 called power-efficient on a profile that names a card, whatever decodes them (edit 0048)
- [x] How fast the connection is (`navigator.connection`'s `effectiveType`, `rtt`, `downlink`, and the request headers of the same) from the profile and not from what is measured through the proxy, where a profile read "3g" beside Chrome's "4g" (edit 0049)
- [x] Chrome's built-in AI answering as a Google Chrome that never used it does: "downloadable" on a computer profile, creation without a click refused, what Chrome has in no case still "unavailable" (edit 0050). The models are Google's and do not arrive
- [x] The kernel on the Chrome most people run: moved from 157 to 158.0.8127.108 with every patch, and read beside Google Chrome 158 again (15 of 17,900 readings differ, all a profile's own claims but a link's `hrefTranslate`). What a Chromium build switches on and Chrome does not (`navigator.globalPrivacyControl` in 158) is switched off
- [ ] The TLS handshake of a non-Chrome identity *(large: another network stack's fingerprint)*
- [ ] A Firefox kernel *(large: a second engine)*

## 5. Shipping

- [x] Preview bundles for Windows and Linux that run as they are
- [x] An optimised "official" build in the bundles (`make-release.ps1 <version> -Official`): link-time optimisation, without profile-guided optimisation, which needs Google's profiles of its own builds
- [x] An installer in the Windows bundle: a copy under the user's programs, shortcuts, an entry to remove it (no administrator rights)
- [ ] A signed one *(needs: a code-signing certificate)*
- [x] "Is there a newer version?", asked of GitHub when the user asks
- [x] Fetching and putting in place the newer version from inside the app: asked for at each start, fetched when the user says so, checked against the release's checksums
- [x] Releases that are signed, so that an update shows who made it and not only that it arrived whole — an Ed25519 signature of the list of checksums, made when a release is fetched for publishing (`release/sign-release.mjs`) and checked by the updater (`manager/src/releaseKey.ts`). The key exists and the manager knows its public half; a whole update with a signed pretend release was put in on Windows
- [x] Release builds made by one command on the build server (`release/make-release.ps1`)

## 6. No limitation left in the README

The goal: every entry under [Limitations](guide/limitations.md) removed because it
stopped being true, not reworded. One item per entry, with what removing it takes;
an entry is struck from the README in the commit that ticks its item here.

- [ ] **Chromium underneath** — HTTP/3 for the profiles whose browser uses it, first (done through a SOCKS5 proxy, see section 7); the engine itself is the Firefox and WebKit items of section 4 *(large; a WebKit engine on Windows and Linux may never be ours to ship)*
- [x] **One kernel, two handshakes** — settled the other way round: instead of a handshake for each Chrome version a profile might claim, a Chrome profile cannot claim another version than its kernel's. It is moved to the kernel's when it starts (kernelVersion.ts), so claim and handshake are one version; Safari's one measured handshake is said under "Chromium underneath"
- [ ] **An identity put together** — card, screen, memory and fonts from one reading (the item in section 4), from readings of our own if the published ones stay apart *(needs: whole readings)*
- [ ] **Linux identities without a card's capabilities** — complete Linux readings *(needs: readings)*
- [ ] **A phone profile, as far as removing goes** — removing is done but for four names nothing can remove from outside (`Symbol.dispose` and `asyncDispose`, which a switch of the JavaScript engine would take away together with what Safari does have; `PERSISTENT` and `TEMPORARY` of a page's global object, fixed when the kernel is built). Adding, for Android: done, `hrefTranslate` with edit 0056 (it needed a translating service that calls home, and is now given without it; the two others came with the kernel's move to Chrome 158, and what desktop Chrome 158 added and the phone's lacks, `navigator.install` and its element, is hidden). For Safari: the kernel can now give a page names it lacks (edit 0040: an interface with its members, a function, an event handler, another name for something it has), and the page that reads a phone says what kind of thing each name is. The iPhone was read with it and its profile now has 96 of the 99 names; read back on the Windows kernel, three are left that are objects simply there in Safari (`browser`, `openDatabase`, `pushManager`). Left: the some 225 members of interfaces both browsers have, which need to do what Safari's do and not only be there; `navigator.gpu` described from the profile
- [x] **The second screen** — two paths did show the machine's, found on a machine with three screens: `getScreenDetails()` listed all of them with their monitors' names, and a window on another screen was at a place its one screen does not have, as were the clicks in it. Edits 0033 and 0041 give the list the profile's one screen, with the profile's scale, and keep the window and the pointer inside it. Read back on that machine with the window on each of the three: one screen, no name, the profile's scale, places inside it
- [x] **A window at the profile's scale** — edits 0035, 0039 and 0041: pages are laid out at the profile's ratio and the window is drawn at the machine's. A page reads what a browser really started at that ratio reads: 118 checks at 1.25, 1.5 and 2 on the Linux build, and on Windows at 1, 1.25 and 2 on a monitor at 150%, the wheel's step and a driving program's clicks included. What is left is said in the README and stays: sizes asked of a window come out within a pixel or two, since a window is whole units of the machine
- [ ] **A window's frame** — a profile without a window has a window's bars (edit 0042), and the screen's colours follow the claimed system for computers and iPhones. A Mac's bars were read (0 by 87, Google Chrome on macOS 26.6); edit 0068 is built into both kernels and passes its check (in `colours`, 2026-12-09). Left: a Linux desktop's bars and an Android phone's screen colours *(needs: readings of those)*
- [ ] **A limit above the machine's** — done for every WebGL limit a profile claims below the machine's (edits 0034 and 0037: sizes and counts, and in the graphics process the shader compiler's uniforms, varyings and samplers). Left, and perhaps for good: a limit claimed above the machine's cannot be given, and claimed memory is not a limit a real machine refuses at either
- [ ] **One thing from the machine** — fonts: done, the stand-ins come with Proteus and are the same on every machine (edit 0038, `release/fonts.txt`). Left: graphics limits always from a reading, for the profiles that have none *(needs: readings for Linux and phones)*
- [ ] **Stand-in fonts** — done where the licences allow: Android's own fonts are shipped and drawn as themselves, and six of Windows' and Apple's are drawn with fonts of the same measures. Left, and for good unless licences change: the letters themselves of Windows' and Apple's fonts *(they cannot be redistributed)*; Android's Chinese and Korean faces (Japanese stands in)
- [ ] **One picture for every camera** — done: a covered lens by default (manager), offered in a camera's sizes and without pan, tilt or zoom (edit 0036). Left: the size list of the claimed camera itself *(needs: readings of cameras)*, a picture of its own for each camera a phone lists, sizes for a `.mjpeg` video
- [ ] **Tested on few machines** — Windows 10, Windows Server, macOS and more Linux hosts in the site check *(needs: machines; Windows Server 2022 was run once, by hand)*
- [ ] **No protection is complete** — stays: address reputation, behaviour and account history are not a browser's to control. The entry is kept and says only that.

## 7. Ahead of Kameleo and GoLogin

From a study of how both build profiles (2026-12-08, their files on one machine; our
own way, nothing of theirs copied). Done from it: the profile window's Advanced part
(threads, memory, noise, position, launch arguments, notes) and bringing cookies,
history and bookmarks from the user's own Chrome.

- [ ] **A common canvas, not a unique one** — a page's canvas drawing answered with a real output of the claimed browser, system and card class, recorded by our own reading page, with the seed's noise where there is none *(needs: readings of many machines)*
- [x] **UDP through a SOCKS5 proxy** — WebRTC and HTTP/3 through the proxy, so a profile has a WebRTC address and QUIC as Chrome does, instead of neither. The manager holds the proxy's UDP association (`udpRelay.ts`, checked at each start); edit 0071 sends every WebRTC datagram through it, and edits 0073 and 0074 let Chrome try HTTP/3 behind a SOCKS5 proxy, giving the proxy the site's name and never a datagram of its own. Their tests (`webrtcrelay`, `quicrelay`) pass on Windows and Linux; on Windows a relayed profile runs without the network sandbox, which blocks UDP to the relay
- [ ] **A card's whole WebGPU adapter** — device, description, subgroup sizes, fallback flag, limits and features of the claimed card, not the machine's. The reading page now reads the adapter's limits, features and subgroup sizes, and a reading keeps them; the kernel does not use them yet *(needs: readings of cards)*
- [ ] **Fonts of a machine that is used** — optional layers (Office, Adobe, language packs) on the default installation, so profiles do not all share one fresh-install list *(needs: stand-ins of the same measures)*
- [ ] **Voices of the claimed language** — a German Windows has German voices *(needs: readings of other-language systems)*
- [x] **A fingerprint inspector** — per profile, which fingerprinting APIs each site read. Edit 0070 keeps, in the browser process, the use counts Blink already sends that name some 50 fingerprinting interfaces, and the window lists them per site (*What sites read*); built into both kernels, and its test (`reads`) passes on Windows and Linux (2026-12-09)
- [ ] **One mode model per field** — real, protected, manual, block, or from the proxy, for each surface. Done in the manager for canvas, audio, WebGL, WebGPU and location (protected, real where it applies, blocked); canvas and audio blocking are the kernel's, built, and their test (`blocks`) passes on both systems. Left: the other surfaces, and manual and from-the-proxy modes where they apply
- [x] **A profile in one file** — export and import of settings and browser data together: a `.proteus` file (the profile menu's Export the whole profile, Import a profile…, or GET /api/profiles/:id/export and POST /api/profiles/import); caches and locks stay behind, and reading one back takes only files under the new profile's own folder
- [x] **Passwords at rest in the system's key store** — proxy passwords out of profile.json: sealed (AES-256-GCM) under a key of the data folder that Windows protects for its user (DPAPI); elsewhere a file only the user reads. Old plain ones are sealed when read; an exported profile carries its password readable, and the importing folder seals it again

## Done before this list existed

Kernel patches 0001–0025 (0026 and 0027 are the two items ticked in section 4) (identity, hardware, graphics and their capabilities, canvas,
WebGL and audio noise, fonts, locale, WebRTC, geolocation, voices, phone profiles,
Safari-on-iPhone profiles, the Proteus name and icon); the manager with its
interface, API and MCP endpoint; device readings from real hardware; the website with
its browser test; automated manager tests on every push.
