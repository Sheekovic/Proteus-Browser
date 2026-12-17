<sub>[← Proteus](../README.md) · [The API](api.md) · [Automation](automation.md) · [Updates](updates.md) · [Limitations](limitations.md)</sub>

# Limitations

Worth knowing before relying on it:

- **It is Chromium underneath.** An iPhone profile reports Safari's identity and
  lacks what Safari lacks, and its TLS and HTTP/2 handshake is Safari's, but a site
  that probes engine behaviour can still tell it is not WebKit. The handshake is that
  of the one Safari that was measured, and such a profile does not use HTTP/3. There
  is no Firefox kernel. (A Chrome profile always claims the Chrome its kernel is: one
  made for another kernel is moved to this one when it starts, so what it says and how
  it shakes hands are the same version.)
- **A generated identity is put together, not copied from one computer.** A new
  Windows or Mac identity takes a graphics card that Chrome reported on a real
  computer, with that card's own WebGL limits, extensions, shader precision and WebGPU
  names, and a processor it was seen with (178 cards on Windows, 16 Apple chips). Its
  screen is one that was read as well, with its work area, colour depth and pixel ratio
  (22 on Windows, 37 on a Mac, 22 on Linux). But card and screen are drawn each on its
  own, and the memory and the fonts are chosen from what is common, so the whole is a
  plausible computer, not a record of one; a profile made from a device's own reading
  is. A Linux identity still names a card without its capabilities and reports the
  machine's own: the readings have none complete for Linux. So did an Android
  identity up to 0.1.12 on six of the eight phones it could be (Pixels and Galaxy A
  phones with Mali cards, never read): a "Mali-G78" with a desktop card's limits and
  extensions. From the manager after 0.1.12 a generated Android identity is one of
  the phones that were read, a Galaxy S26 Ultra, a Galaxy Z Fold7 (whose card
  agreed with the S26's Adreno in every limit, extension and precision its reading
  has, and takes the rest from it) or, from the manager of 0.1.14, a Galaxy S25
  Ultra; the others remain as the `pixel-8` and
  `galaxy-a34` setups, with that flaw. Its WebGPU adapter states the phone's limits
  where this machine's are larger, and an Adreno's subgroups of 64, from the kernel
  after 0.1.12 (edit 0090; before, `maxInterStageShaderVariables` was this machine's
  28 where the phones read 16). The texture compression a phone's card has (ASTC,
  ETC) is not offered, in WebGL or WebGPU: this machine's card cannot decode it. From
  the kernel of 0.1.14 (edit 0103) a phone profile's list of WebGL extensions
  names them as the phone's does, but asking for one still gives nothing, so a page
  that tries to enable one can tell. A Galaxy draws emoji with Samsung's own font,
  which cannot come with Proteus: a phone profile draws Noto Color Emoji, which is
  wider (an emoji 199.22 where an S25 Ultra's is 187.83).
- **A phone profile has what its browser was read to have, as far as removing goes.**
  The kernel is desktop Chrome. What it offers a page was compared, name by name, with
  what Safari on an iPhone 17 Pro Max and Chrome on a Galaxy offer
  ([`read-surface.mjs`](../manager/tools/read-surface.mjs) serves the page that reads it).
  An iPhone profile hides everything Safari was read not to have: the 302 members of
  the global object (`EyeDropper`, `Notification`, `requestIdleCallback`, WebUSB,
  WebXR, …; all but `MediaSource` and its buffers, kept so that video in pieces still
  plays), what Safari has in a page and not in a worker or the other way round, the
  443 members of 121 interfaces, their static members and their constants. Read back
  on the kernel, four are left that nothing can remove from outside: `Symbol.dispose`
  and `Symbol.asyncDispose`, and the constants `PERSISTENT` and `TEMPORARY` of a
  page's global object. The other side, what Safari has and the kernel lacks, a page
  is given as far as a name goes: of the 99 names (`ApplePaySession`, `GestureEvent`,
  …) the profile has 96, each an interface with the members, constants and parent it
  was read to have on the phone, a function or an event handler, and none of them
  does anything: there are no objects of these interfaces, and they answer only the
  question whether they are there. Three are objects that are simply there in Safari
  and cannot be made up (`browser`, `openDatabase`, `pushManager`). Some 225 members
  of interfaces both browsers have are still missing, since one that did nothing
  would mislead a page that uses it; and `navigator.gpu` is hidden although Safari
  has it, because the kernel's would describe this machine's graphics card. From
  0.1.15 an iPhone profile also answers `permissions.query()` as Safari does (refusing
  the 18 names Safari refuses, with its kinds of error; edit 0108), draws
  `-apple-system` as its system font (0107), and has Safari's gamepad list, clocks of a
  millisecond and recordable types (0113). What stays Chromium's is the engine itself:
  its error messages and stack format, its CSS properties and its timing entries. An Android
  profile was compared with a Galaxy's Chrome before and after an update (152 and
  158, the kernel's own version) and hides what neither has (window
  sharing, local fonts, the built-in language models, …), with `navigator.contacts`,
  `NDEFReader`, `BarcodeDetector` and the like switched on. Read back on the kernel
  it has nothing the phone's Chrome 158 lacks, in a page or in a worker, and of the
  members the phone has, one is missing up to 0.1.7: a link's `hrefTranslate`, which
  waited for a translating service a profile's browser does not start; the kernel
  after 0.1.7 gives the member without the service (edit 0056). (The
  others the phone has and a desktop Chrome keeps switched off are switched on: a
  file field's `capture`, `navigator.globalPrivacyControl`, and the like.) Names a
  page reads as words and not as interfaces followed the Galaxy S26 Ultra's Chrome
  later: `permissions.query()` takes no "local-fonts" or "web-app-installation", and
  the permissions policy lists none of the features Android lacks, since the
  manager after 0.1.12 switches them off; `window.chrome.app`, which every computer's
  Chrome has, is gone, and "keyboard-lock" and "pointer-lock" are no permissions,
  with the kernel after 0.1.12 (edit 0085; before it a page found them), and
  `navigator.keyboard.getLayoutMap()` answers with no keys, as the phone's on-screen
  keyboard has none (edit 0087; before, a computer's 48); NFC's permission is
  "prompt" as on both Galaxies, not a computer's "denied" (edit 0092; asked for, it
  is refused without a word, as there is no NFC here to give); and the ICU data is
  Chrome on Android's own, so Intl lists 73 currencies and 11 collations as the
  phones do, not 159 and 10 (edit 0091, with a release after 0.1.12, which has the
  file); and a Galaxy S26 Ultra profile has its S Pen, a fine pointer besides the
  screen, as `(any-pointer: fine)` read there (edit 0093). So is
  `performance.memory` a phone's with that kernel (edit 0086): the heap limit is the
  one V8 on Android sets aside for the phone's memory (a phone that was read: what it
  reported), and the sizes are rounded to Chrome's steps, as for a page on a phone;
  before, they were a computer's, exact and with a limit no phone under 16 GB has.
  The memory each listed phone is sold with is the manager's guess where its maker
  sells more than one.
- **A window's frame is this machine's, except a Mac's.** How thick the bars around
  the page are (the window's size less the page's) is what this machine's windows
  have, whatever system the profile claims; a Linux desktop's are not known and not
  imitated. A Mac profile reads a Mac's (no frame, 87 points of tabs and toolbar, as
  Google Chrome on a Mac was read to have) without a window since 0.1.9 and in a
  window since 0.1.12 (edit 0082); the window itself is still drawn
  as this machine draws it. A profile run without a window (`--headless=new` among the extra launch
  arguments) has the bars a window on Windows has: read in a window and without one,
  the same profile agreed in every one of thirty things a page reads, the browser's
  name, plugins, permissions, graphics card and voices among them.
  A phone's are a phone's: an Android profile's window is its screen, as Chrome's on
  an Android phone is (a Galaxy S26 Ultra read a window of 384 by 832 around a page
  of 721), since the kernel after 0.1.12 (edit 0083); before it the window was the
  page, with no bars at all. Its screen and page leave to the system's bars and
  Chrome's toolbar what that phone was read to leave (the S26 Ultra 53 and 111, the
  Z Fold7 47 and 145 and a page a point narrower than the screen, from the manager
  after 0.1.12; before, every phone took the S26's), the window as wide as the screen
  around that narrower page from the kernel after 0.1.13 (edit 0096; with 0.1.13's
  own it was the page's 749, where the Fold7 reads 750); an iPhone's page leaves
  160 to the status bar and Safari's bars, as an iPhone 17 Pro Max read (190 before).
- **A profile's page has the profile's scale, its window the machine's.** A screen
  comes with the pixel ratio it was read at (1536 by 864 is a 1920 by 1080 panel at
  125%, a Mac's is 2). Pages are laid out at that ratio, so that everything a page
  measures agrees with it, while the window and its bars are drawn at your monitor's
  own scale. Nothing is resampled: on a monitor at another scale a page's text is
  smaller or larger than in your other programs, as it would be on the profile's
  screen. Read back on Windows, on a monitor at 150% with two more beside it, a
  profile at 100%, 125% and 200% agreed with a browser really started at that scale
  in everything a page measures. What does not come out to the pixel: a window can
  only be as large as whole units of the machine allow, so a size a page asks of a
  window (`resizeTo`, a new window's size) may read back a pixel or two off, and a
  click a driving program places lands within a pixel of where it aimed. A profile
  made before this has no ratio and uses the machine's.
- **A limit above the machine's is the machine's.** What goes beyond a WebGL limit
  of the profile's card is refused as that card refuses it, where the drawing is
  done: a texture or renderbuffer too large, a canvas wider than it can draw, and a
  shader that uses more uniforms, varyings or samplers than it has. A limit the
  profile claims above the machine's own is the machine's when tried, and the memory
  a profile claims is a number: a page that allocates gets what the machine has.
- **On a machine without a graphics card, a profile draws in software.** A server, a
  virtual machine or a remote desktop with only the basic display adapter has no
  card a browser can use, and Chrome then draws nothing in 3D by itself: a page found
  no WebGL at all on a profile that claims a card. Proteus sees such a machine by its
  display adapters (the setting *Graphics* says so by hand) and draws in software. On
  Windows that is Direct3D's own software device, the same Direct3D a card's driver
  sits under: read back with the card turned off, a profile agreed with itself on the
  card in everything of WebGL a page reads, the renderer's name, the extensions, 23
  limits, the shader precision, a texture of the largest size, and a context asked
  for without a major performance caveat among them. WebGPU has an adapter there too,
  Windows' own software device under Direct3D 12: its features, its limits, its
  shader-language features, a triangle drawn to a canvas and a compute pass read the
  same as with the card. A shader that asks for the size of its subgroups still gets
  the software device's 4, where the adapter states the claimed vendor's. On Linux
  it is Chrome's software renderer, whose list of extensions is shorter and whose
  largest texture is 8192. Up to 0.1.7 `navigator.gpu.requestAdapter()` gave nothing
  there, as it does on a real machine whose card Chrome does not trust, and
  iphey.com held that against a Windows profile. With the kernel after 0.1.7 a
  profile that names a card has the browser's software device as its adapter, under
  the claimed card's vendor and architecture and not marked as a fallback. It still
  differs from a desktop card's: 19 features where a card has 22, three of them a
  phone's (`texture-compression-astc`, its sliced 3D form, and
  `texture-compression-etc2`), a largest texture of 8192 where a card has 16384, and
  `rgba8unorm` as the canvas format Chrome prefers on Linux, where Windows has
  `bgra8unorm`. What
  still tells, on either: drawing is much slower than the claimed card's (read on a
  Windows server: some 33 frames a second where a card gives the monitor's rate, and
  sixty WebGL frames in most of a second), and video is decoded by the processor.
  The frame rate alone is not the tell: Google Chrome on a Windows server with a real
  card (an RTX 4060) also counted 33 frames a second and 35 animation frames, as a
  machine reached over a remote desktop does. Sixty WebGL frames took it 41.5 ms.
  VP9, AV1 and H.264 are called power-efficient as the claimed card's are (edit
  0048), but HEVC, which Chrome only plays with a card's help, is not played. A
  profile whose card states 23 uniform buffer bindings, as half the cards read do,
  had no WebGL 2 at all, on any machine, until edit 0047; all 66 sets of
  capabilities were read back with both kinds of context.
  Up to 0.1.15 a profile whose WebGL or WebGPU was left "Real" showed there the
  software device as it is: WebGL named `Microsoft Basic Render Driver`, WebGPU had
  no adapter, and video was not power-efficient. From 0.1.16 such a profile names its
  own card wherever Proteus draws in software, and is left as it is on a machine with
  a card.
  A virtual server may also give pages a coarser clock. Where the processor does not
  say its time counter runs steadily, Chrome on Windows keeps, at every other start,
  a clock that steps by 1 ms instead of 0.1 ms: Google Chrome and Proteus both read
  1 ms on a Windows server without a card (2026-12-14), and 0.1 ms on one with an RTX
  4060, drawing on the card or in software. From 0.1.16 the manager starts every
  profile on Windows with the fine clock (`--force-high-res-timeticks=enabled`), but
  the card-less server still read 1 ms after it: the clock is chosen the first time
  anything asks the time, which can come before the switch is read. From 0.1.17 the
  kernel itself takes the fine clock wherever Windows has a performance counter
  (edit 0114).
- **Protected video depends on a browser installed on the machine.** Widevine's
  module may not be passed on with Proteus. When Chrome or Edge is installed, the
  manager copies theirs beside the kernel, which registers it (edit 0046): the key
  system `com.widevine.alpha` answers and gives keys, as in Chrome. Without either
  browser a page is told there is none, which a real Chrome never says. And the
  kernel is not a build signed by Google, so a service that asks the module for a
  verified browser may refuse to play even though the key system is there.
  Since 0.1.7 the first message the module writes for a page is the one it writes
  in Chrome (before, a page that read it could tell the two apart on Windows), and
  a Windows profile on Windows 11 answers the PlayReady key systems where the
  machine's card can protect video, as Chrome on that machine. On a Linux machine,
  or one without such a card, PlayReady answers nothing. An Android profile's
  Widevine answers as a computer's module does: a phone's Chrome, which plays
  through the phone's own system, says the key system always keeps state and an
  identifier ("required" for both), and offers hardware-secure playback, HEVC and
  licences kept between visits (read on a Galaxy S26 Ultra), where the profile says
  "not-allowed" and has none of the three.
- **A proxy's detour can be timed.** What Chrome says of the connection's speed
  (`navigator.connection`, and the headers of the same) is the profile's own line
  and no longer what is measured through the proxy (edit 0049). But a page can time
  its own requests, and those take as long as the proxy makes them: a slow proxy
  is a slow connection to any site, whatever the browser says of itself.
- **A profile is as new as its kernel.** A Chrome profile claims the kernel's
  version, so what a newer Chrome adds is missing until the kernel follows; the
  kernel is Chrome 159 (since 0.1.13), the one most people run. Read against Google
  Chrome 158 on the same machine with
  [the reading page](https://proteus-browser.com/reading.html)
  (`manager/tools/compare-chrome.mjs`), 15 of 17,900 readings differed: what follows
  from a profile's own claims (its memory, processors, screen and connection), and
  one name, a link's `hrefTranslate`, which the kernel after 0.1.7 gives too (edit
  0056). Read against Google Chrome 159 on two Windows machines (donated 2026-12-10),
  what differs is each machine's own (its Bluetooth, devices, time zone, Office's
  fonts, the hardware of its protected video) and the language detector (edit 0099,
  in 0.1.14). Google Chrome itself is not the same everywhere: Google
  switches some of what it has on and off per machine. Chrome 158 on a Windows
  server in the United States had no Topics API, attribution reporting or fenced
  frames and had `navigator.globalPrivacyControl`, where Chrome 158 on the desktop
  the readings were made on had the first three and not the last. Every Chrome 159
  read has fenced frames off and Global Privacy Control on, and from the manager
  of 0.1.14 so does a Chrome profile.
- **Chrome's built-in AI is answered for, not there.** A page that asks a computer
  profile whether the language model, the summarizer or the language detector can
  be had is told "downloadable", as a Google Chrome that never used them says, and
  creating one without a click is refused as Chrome refuses it (edit 0050). The
  models themselves are Google's and reach only Google Chrome: after a click the
  page waits as it would while Chrome fetches them, and the profile says
  "downloading" from then on, as Chrome does; here nothing arrives, and it never
  comes to say "available". A
  page that really uses them on its visitors gets no answer; the one that shows
  soonest is the language detector, a small model Chrome has within seconds of
  the click. Read against Google Chrome on the same machine, 27 of 28 answers
  were the same and that was the one that was not. A profile that states
  less than 8 GB of memory says "unavailable" for the language model, a line drawn
  near Chrome's own requirements and not read from a small computer. An Android
  profile has only the language detector, as the phone's Chrome does, and with the
  kernel after 0.1.12 it is answered for in the same way (edit 0085; before, it said
  "unavailable", as no Google Chrome does). Two Galaxies read said "available":
  the phone's Chrome fetches the small model by itself, and a profile, having none
  to offer, says "downloadable" as one that has not yet done so. From the kernel
  of 0.1.14 the language detector is there (edits 0099 and 0106): the release brings
  Chromium's own language detection model, the one its tests use, and a Chrome
  profile's detector, a computer's or an Android phone's, says "available", is made
  without a click and detects a text's language with it, as every Chrome read does.
  It is not the model Google sends Chrome now, and on a hard text the two may name
  a language apart; the language model, the summarizer and the rest stay as above.
- **One thing still comes from the machine a profile runs on.** A profile without a
  device reading reports the machine's graphics limits (above). Moved to another
  computer, a profile keeps everything else.
- **Some fonts of another system are stand-ins.** A profile of a system other than
  the machine's own claims that system's fonts and hides the machine's. Android's
  fonts come with Proteus (Roboto, Noto Sans and Serif, the emoji, Droid Sans Mono and
  the rest: they may be passed on), so an Android profile draws them as a phone does,
  and draws the names Android only answers to (Arial, Times New Roman, …) with the
  faces Android uses. Up to 0.1.12 that held for regular text only: bold and the
  other weights were drawn with the regular face's widths, Roboto and Noto Serif were
  Google Fonts' later files (Noto Serif a little wider and taller than the phone's),
  and a name nobody has fell to Noto Serif where the phone takes Roboto. A release
  after 0.1.12 has Android's own Roboto and Noto Serif and a file for each weight,
  and the manager after 0.1.12 makes Roboto the standard font: measured beside a
  Galaxy Z Fold7, "x" and "0" are its widths to the thousandth in both fonts and
  both weights. A text field's width follows the phone's from the kernel after 0.1.12
  (edit 0088); before, it was sized as on Windows (182 pixels where the phone has
  221). It is the phone's to a 64th of a pixel, not exactly: the phone counts device
  pixels (579, which is 220.5714 at its 2.625) and a profile here CSS pixels in
  64ths (220.578), on any screen scale from the kernel after 0.1.13 (edit 0095; with
  0.1.13's own kernel the field was narrower on a screen above 100%, 219.97 at 150%
  for a Galaxy S26 Ultra profile where the phone has 222.58), and on a phone whose
  scale puts text at a fraction of a device pixel from the kernel after that (edit
  0097; an unstyled field on the S26 Ultra, 13.33 pixels at 2.8125, was 183.47
  where the phone has 182.76), and in Courier New, which Android draws with its own
  build of Cutive Mono, from the release after 0.1.13 (196 pixels at 16 with Google
  Fonts' build, 204 on the phone). So does the height of text (edit 0089): a line in Roboto was set with the
  Windows ascent of the font, taller than the phone's (a canvas's
  fontBoundingBoxAscent 17 at 16px, the phone 15). A phone lays a page out in its
  own, smaller pixels, and rounds there: a field's width is now worked out in them
  (monospace 192.38 as on the phone, where a profile rounding in CSS pixels had
  192.67), but a line of text is still rounded in CSS pixels, 19 where the phone's
  is 18.67 (a canvas, which a phone does not zoom, agrees). Windows' and Apple's fonts may not be passed on. Six of them
  are drawn with fonts made to have their measures, so text breaks its lines where
  the real one does though the letters differ (Arial and Helvetica as Arimo, Times
  New Roman as Tinos, Courier New as Cousine, Calibri as Carlito, Cambria as Caladea,
  Georgia as Gelasio); the others with a font of their kind, the same on every
  machine. A page finds every name; careful measurement of the glyphs can tell such a
  stand-in from the real font. Japanese stands in for all of Android's Chinese,
  Japanese and Korean. Read back on Windows and on Linux, an Android profile finds
  every one of Android's fonts and they measure the same on both. Without the `fonts`
  folder (running from the repository, or a release updated from one that had none)
  the stand-ins are fonts of the machine. Emoji are drawn with the machine's own emoji
  font except where the claimed system's comes with Proteus: an Android or Linux
  profile has Noto Color Emoji on Linux, and on Windows only with the kernel after 0.1.7
  (edit 0064; before, Windows' Segoe UI Emoji). A Windows profile on Linux, and a Mac
  or iPhone profile anywhere, draws them with another system's emoji: Segoe UI Emoji
  and Apple Color Emoji may not be passed on, and a page that draws an emoji on a
  canvas and reads it back sees the difference. What a Mac's Chrome makes of names
  follows a Mac with the kernel after 0.1.12 (edit 0084): `BlinkMacSystemFont` is the
  system's interface font, as `system-ui` is, and `font: menu`, `small-caption` and
  `status-bar` are Arial at 16 pixels; before, a Mac profile had Windows' Segoe UI at
  12 for those and the default font for the other. A Mac profile's text field in a
  family it lacks (`-apple-system`, which only Safari has; `SF Pro`, which a page
  cannot ask for) is as wide as the Mac makes it, with the next family of the list
  the profile has, or with none the Mac's Times (edit 0094; before, 194 pixels at 16
  where a Mac has 166). The Mac readings behind these widths are of a screen at a
  ratio of 1; a Mac profile with a Retina screen (ratio 2) lays its page out at 2 and
  its fields come out half a pixel apart from them (166.5), which no reading of a
  Retina Mac has yet confirmed or ruled out; with the read Mac's screen, at 1, 59 of
  the 67 fields read are the Mac's to the pixel on 0.1.13. The other eight are of
  American Typewriter, Geneva, Gill Sans and Lucida Grande, which Chrome measures by
  the digit zero: the stand-ins' zeros made them 193, 180, 163 and 163 where the Mac
  has 204, 214, 160 and 203, and from the kernel of 0.1.14 they take the Mac's own
  (edit 0098). Android's Roboto and Noto Serif, which
  come with Proteus from the release after 0.1.12, keep the Windows ascent and descent
  of the builds before them, so a claimed font drawn with one (a Mac profile's
  Helvetica Neue) stays 15 pixels high at 16 as on the Mac (0.1.13's bundle read 17).
- **A profile's cameras show one picture.** A covered lens, or a `.y4m` video, is
  offered in the sizes a camera has, cut and scaled from the one picture: since the
  0.1.12 each camera the profile lists is a device of its own and goes up
  to the largest size the profile gives it (a laptop's 1280 by 720, a MacBook's or a
  phone's 1920 by 1080); before it, one list served every camera and only the first
  could be opened. The sizes are the usual ladder up to that one, not a reading of
  the claimed camera's own list. A `.mjpeg` video has its one size, and every camera a
  profile lists shows the same picture. A profile set to use the
  machine's camera gives this machine's picture and sound and the sizes its hardware
  offers.
- **Tested on few machines.** Results on detection sites depend on the host; what
  holds on one Windows 11 machine is not a guarantee elsewhere.
- **No protection is complete.** Sites combine many signals — address reputation,
  behaviour, account history — that no browser controls.
