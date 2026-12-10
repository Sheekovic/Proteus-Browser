<sub>[← Proteus](../README.md) · [The API](api.md) · [Automation](automation.md) · [Updates](updates.md) · [Limitations](limitations.md)</sub>

# The API

```bash
# Create a profile
curl -X POST http://127.0.0.1:5310/api/profiles \
     -H 'Content-Type: application/json' \
     -d '{"name": "Shop account", "os": "windows", "timezone": "Europe/Berlin"}'

# Start it; the reply carries a DevTools endpoint ("debuggerUrl")
curl -X POST http://127.0.0.1:5310/api/profiles/<id>/start \
     -H 'Content-Type: application/json' -d '{}'

# Ten at once, each with its own identity and its own proxy from a list
curl -X POST http://127.0.0.1:5310/api/profiles/bulk \
     -H 'Content-Type: application/json' \
     -d '{"count": 10, "name": "Shop", "common": {"os": "windows"}, "proxies": "host:port:user:password\n…"}'

# Where does a proxy come out?
curl -X POST http://127.0.0.1:5310/api/proxy/check \
     -H 'Content-Type: application/json' -d '{"profileId": "<id>"}'

# Open a page in it, read what it shows, take a picture
curl -X POST http://127.0.0.1:5310/api/profiles/<id>/tabs \
     -H 'Content-Type: application/json' -d '{"url": "https://example.com/"}'
curl http://127.0.0.1:5310/api/profiles/<id>/tabs/<tab>/text
curl -o page.png http://127.0.0.1:5310/api/profiles/<id>/tabs/<tab>/screenshot

# Run a script in the page
curl -X POST http://127.0.0.1:5310/api/profiles/<id>/tabs/<tab>/evaluate \
     -H 'Content-Type: application/json' -d '{"expression": "document.title"}'

# Click, type and scroll as a hand does: the pointer travels to the element along a
# curved way, keys go down one after another, the wheel turns notch by notch
curl -X POST http://127.0.0.1:5310/api/profiles/<id>/tabs/<tab>/click \
     -H 'Content-Type: application/json' -d '{"selector": "#search"}'
curl -X POST http://127.0.0.1:5310/api/profiles/<id>/tabs/<tab>/type \
     -H 'Content-Type: application/json' -d '{"selector": "#search", "text": "red shoes\n"}'
curl -X POST http://127.0.0.1:5310/api/profiles/<id>/tabs/<tab>/scroll \
     -H 'Content-Type: application/json' -d '{"y": 900}'

# Move a session in: set cookies exported from another browser
curl -X PUT http://127.0.0.1:5310/api/profiles/<id>/cookies \
     -H 'Content-Type: application/json' \
     -d '[{"name": "sid", "value": "…", "domain": ".example.com", "path": "/", "secure": true}]'

# Bring cookies, history and bookmarks from the user's own Google Chrome (Chrome closed)
curl http://127.0.0.1:5310/api/chrome/profiles
curl -X POST http://127.0.0.1:5310/api/profiles/<id>/from-chrome \
     -H 'Content-Type: application/json' -d '{"chromeProfile": "Default", "cookies": true, "history": true, "bookmarks": true}'

# A whole profile in one file, and back (stopped profiles only)
curl -o shop.proteus http://127.0.0.1:5310/api/profiles/<id>/export
curl -X POST http://127.0.0.1:5310/api/profiles/import \
     -H 'Content-Type: application/x-proteus-profile' --data-binary @shop.proteus

# What each site read to fingerprint the profile, and forgetting it
curl http://127.0.0.1:5310/api/profiles/<id>/reads
curl -X DELETE http://127.0.0.1:5310/api/profiles/<id>/reads

# Withhold surfaces from sites, and add switches of your own
curl -X PATCH http://127.0.0.1:5310/api/profiles/<id> -H 'Content-Type: application/json' \
     -d '{"block": {"webgpu": true, "location": true},
          "launchArgs": ["--mute-audio"], "notes": "work account"}'
```

**Modes of what sites measure.** Each surface is *protected* (the profile's own
values, the same on every visit), *real* (this machine's) or *blocked* (withheld):
`noise.canvas` / `noise.audio` switch between protected and real, and `block` holds
one boolean per surface (`canvas`, `audio`, `webgl`, `webgpu`, `location`, `media` for
the camera and microphone). A surface a request does not name keeps what it had. Few
real browsers block anything, so a blocked surface stands out; it is off unless chosen.

**WebRTC behind a SOCKS5 proxy.** When the proxy relays UDP (SOCKS5 UDP ASSOCIATE),
the profile's WebRTC traffic goes through it: STUN finds the proxy's address the real
way and calls connect. (On Windows such a profile is started without the network
process's sandbox, which may not pass UDP to the manager; the pages keep theirs.)
Behind an HTTP proxy, or a SOCKS5 one without UDP, WebRTC has
no UDP and shows a made-up candidate with the exit's address.

**HTTP/3 behind a SOCKS5 proxy.** Through the same relay, a profile (but a Safari one)
uses HTTP/3 where a site offers it, as Chrome without a proxy does; the proxy finds
the site by its name, and no QUIC datagram goes around it. A proxy that relays UDP
badly leaves the page on an ordinary connection.

**Proxy passwords** are kept sealed in `profile.json`, with a key the system protects
(DPAPI on Windows). The API takes and returns them readable; an exported `.proteus`
file holds the password readable too.

`GET /api` lists every route; they are described at the top of
[`manager/src/server.ts`](../manager/src/server.ts).

**A profile's state has one shape in every reply.** `state` is `"running"` or
`"stopped"`, and `status` holds the details:

```json
{ "id": "…", "name": "Shop account", "…": "…",
  "state": "running",
  "status": { "state": "running", "pid": 4242, "startedAt": "…", "debuggerUrl": "http://127.0.0.1:41233",
              "proxyExit": { "ip": "203.0.113.50", "timezone": "Asia/Tokyo" }, "exitSeenAt": "…" } }
```

The list, a single profile, and the replies to creating, editing and duplicating one
all look like that. They also carry `proxyExit` (or `lastProxyExit`), `exitSeenAt`,
`exitNow` and `exitProblem` at the top level when there is one, so `entry.proxyExit`
reads the same on a list entry as on a start reply. The status, start and stop replies carry `state` and `status` too,
and also keep the details at the top level (`debuggerUrl`, `pid`, …), where they were
before, so both `reply.status.debuggerUrl` and `reply.debuggerUrl` work there.

In `status`:

| Field | When | Meaning |
| --- | --- | --- |
| `proxyExit` | running, with a proxy | The address (and time zone, position) the proxy comes out on. With `matchProxy` on it is always there and the browser was matched to it. With `matchProxy` off nobody is asked at a start, so it is what the last proxy check or matched run found, if anything. |
| `exitSeenAt` | with `proxyExit` | When that address was last seen. |
| `lastProxyExit` | stopped, with a proxy | Where the proxy came out the last time it was asked, with `at`. |
| `exitMovedAt` | running | When the browser was last moved to a new exit while it ran: `proxyExit` is that exit, and the time zone, languages, position and WebRTC address are its. |
| `exitNow` | running | The proxy comes out at this address now and the browser could not be moved there (a kernel from release 0.1.0 or before, or an exit whose time zone nobody can tell): restart the profile to match it. |
| `exitProblem` | running | Why the proxy could not be reached at the last look. |
| `lastExit` | stopped | How the last run ended, if it ended on its own. |

**Ready-made setups.** `GET /api/presets` lists them (`windows-office-laptop`,
`windows-laptop`, `windows-desktop`, `windows-gaming-desktop`, `macbook-air`,
`macbook-pro-14`, `linux-desktop`, `galaxy-s26-ultra`, `galaxy-s25-ultra`, `galaxy-z-fold7`, `pixel-8`,
`galaxy-a34`, `iphone-15`). Passing
`"preset": "<id>"` when creating a profile (or to the bulk route) fixes the screen,
graphics card, processor and memory to that device; the noise seed is new each time,
so two profiles from one preset are two devices of the same model. Without a preset
an identity is generated as before. They are hand-written compositions of common
configurations, not readings of real devices, except the two Galaxy phones, which
are the phones that were read (`pixel-8` and `galaxy-a34` name a card whose limits
were never read, and report this machine's); for whole readings, see
[Device fingerprints from real devices](../README.md#identities-from-real-devices).

**How a profile introduces itself.** Before any page loads, a server sees the shape of
the browser's TLS hello and of its HTTP/2 opening, and can compare it with the version
the browser claims. `GET /api/profiles/<id>/transport` measures both and sets them
beside the claim:

```json
{ "claims":   { "browser": "Chrome", "version": "158.0.8127.108", "userAgent": "Mozilla/5.0 …" },
  "kernel":   { "version": "158.0.8127.108" },
  "produces": { "tls":   { "ja4": "t13d1517h2_8daaf6152771_cb7bf5808d99", "ciphers": ["1301", "…"], "extensions": ["0000", "…"], "…": "…" },
                "http2": { "fingerprint": "1:65536;2:0;4:6291456;6:262144|15663105|0|m,a,s,p", "settings": [[1, 65536], "…"],
                           "pseudoHeaders": [":method", ":authority", ":scheme", ":path"], "headers": ["sec-ch-ua", "…"] },
                "userAgent": "Mozilla/5.0 …" },
  "expected": { "ja4": "t13d1517h2_8daaf6152771_cb7bf5808d99", "http2": "1:65536;…|m,a,s,p", "measuredFrom": "Chrome 157.0.8103.79 and 158.0.8127.89, Windows 11" },
  "agrees": true, "differences": [], "notes": ["…"] }
```

`produces` is measured, each time: a second, windowless copy of the kernel is started
with the profile's settings in a folder of its own and sent to a recorder on
`localhost` ([`transport.ts`](../manager/src/transport.ts)). It takes about half a second,
works on a running or a stopped profile, touches neither its browser data nor its
tabs, uses no proxy and can reach nothing but the recorder. `tls.ja4` is the
[JA4](https://github.com/FoxIO-LLC/ja4) TLS fingerprint; `http2.fingerprint` is
settings, window update, priority frames and pseudo-header order. `expected` is what a
stock browser of the claimed kind sent to the same recorder, and `differences` says in
words what does not fit (an extra TLS extension, a claimed version the kernel is not,
…). `agrees` is true when there is none.

A profile is started so that its handshake is the one its claim goes with
([`transportClaim.ts`](../manager/src/transportClaim.ts)). Chromium builds that are not
Google's switch on an experiment Chrome has off (`AddTLSServerHandshakePadding`), which
adds a TLS extension, `0x12e0`; with it a profile sent
`t13d1518h2_8daaf6152771_4980c97edce0`. The manager now turns it off. What each
ready-made setup claims and produces, measured on Windows 11 with kernel 158.0.8127.108:

| Setup | Claims | TLS (JA4) | HTTP/2 | Agrees |
| --- | --- | --- | --- | --- |
| `windows-office-laptop` | Chrome 158.0.8127.108, Windows | `t13d1517h2_8daaf6152771_cb7bf5808d99` | `1:65536;2:0;4:6291456;6:262144\|15663105\|0\|m,a,s,p` | yes |
| `windows-laptop` | Chrome 158.0.8127.108, Windows | same | same | yes |
| `windows-desktop` | Chrome 158.0.8127.108, Windows | same | same | yes |
| `windows-gaming-desktop` | Chrome 158.0.8127.108, Windows | same | same | yes |
| `macbook-air` | Chrome 158.0.8127.108, macOS | same | same | yes |
| `macbook-pro-14` | Chrome 158.0.8127.108, macOS | same | same | yes |
| `linux-desktop` | Chrome 158.0.8127.108, Linux | same | same | yes |
| `galaxy-s26-ultra` | Chrome 158.0.8127.108, Android | same | same | yes |
| `galaxy-z-fold7` | Chrome 158.0.8127.108, Android | same | same | yes |
| `pixel-8` | Chrome 158.0.8127.108, Android | same | same | yes |
| `galaxy-a34` | Chrome 158.0.8127.108, Android | same | same | yes |
| `iphone-15` | Safari 27.2, iPhone | `t13d2013h2_a09f3c656075_7f0f34a4126d` | `2:0;3:100;4:2097152;9:1\|10420225\|0\|m,s,a,p` | yes |

Eleven of them claim the Chrome the kernel is, so they produce one shape: the same as
stock Chrome 158 on the same machine (158.0.8127.89, and 157.0.8103.79 before it), byte
for byte in what the fingerprints cover. The kernel follows the Chrome most people
run: stable Chrome was 158.0.8127.108 for 99% of its users when the kernel moved to it,
and a browser on a version almost nobody has yet, or one most have left, stands out by
that alone. (The kernel before was 157.0.8103.79; its patch series is in the history
of `kernel/patches`.) The version a
setup names is the kernel's: the manager reads it from the kernel itself, and a Chrome
profile made for another kernel version is moved to this one the next time it starts
(only the version changes; the device stays the same). So a newer kernel moves claim
and shape together. Three things the
table does not show:

- The reference was measured on Windows only. Chrome uses the same network code on
  macOS, Linux and Android, but no stock Chrome there was measured.
- The iPhone setup shakes hands as Safari does: the kernel (patch 0028) makes Safari's
  TLS hello and HTTP/2 opening when a profile's configuration asks for it. What it is
  held to was recorded from Safari 27.2 on an iPhone 17 Pro Max: the cipher suites,
  the extensions with their content and order, the HTTP/2 settings and window, and
  the headers of a page load (their order, Safari's `Accept`, and none of the two
  Chrome adds, `Upgrade-Insecure-Requests` and `Sec-Fetch-User`). Three things are not
  Safari's: such a profile stays off QUIC (HTTP/3), where the kernel would be Chrome
  again; the headers of requests other than a page load (pictures, scripts, `fetch`)
  were not measured, and over HTTP/1.1 they are Chrome's; and an iPhone profile made before
  this keeps the Safari 18.5 or 18.6 it claimed, held to the same shape.
- A profile whose User-Agent names another Chrome version than the kernel (set by
  hand, or made for an older kernel) still shakes hands as the kernel's version. The
  report says so; a new identity brings the claim back in line.

A connection that resumes an earlier session carries one more extension (`0x0029`),
in every Chrome; fingerprints taken on a second visit therefore differ from these.

**Light or dark.** `colorScheme` is `"light"`, `"dark"` or `""`. It is what a page is
told the user likes (`prefers-color-scheme`, and the header of the same name); empty
leaves it to the machine's own setting, which is then one answer for every such
profile on that machine. A new profile is `"light"`; a profile made before 0.1.6 has
`""` until it is set. The browser's own pages keep following the machine.

**The processor's strength.** Chrome 158 gives a page `navigator.cpuPerformance`, a
number from 1 to 4 it works out from the machine's processor. A profile says what
Chrome says of a processor with the cores the profile states (`hardwareConcurrency`);
it is not set on its own.

**Memory.** `deviceMemory` is held to what the profile's browser can report:
`2, 4, 8, 16, 32` for Chrome on a computer and `1, 2, 4, 8` for Chrome on Android
(checked against an unmodified Chromium 158, which reports 32 on a machine with more;
Chrome versions before the limit was raised stopped at 8). A value outside that is
refused with `{"error": …}` naming the accepted ones, when the value or the system is
set. A generated profile gets a value that fits its processor. Profiles saved earlier
keep whatever they have.

**Start times.** Measured on Windows 11 with the earlier kernel, 158: a profile without a proxy
starts in about 1.5 s. Behind a proxy almost all of the time is the exit lookup: 3 s
to 27 s in our runs through a residential proxy. Once the exit has been the same
twice it is remembered for `exitCacheMinutes` (30 by default, a setting) and the
start takes about 1.4 s; the lookup then runs while the browser comes up, and
the browser is moved if the exit has moved after all. A proxy that gives a new address
on every connection never qualifies and is always asked first, as is any proxy with
the setting at 0.

**A proxy that changes its exit.** A running profile follows it: no restart. While a
matched profile runs its proxy is asked again every `exitWatchMinutes` (10 by default,
a setting; fractions are taken), and when it comes out somewhere else the browser is
moved there as it stands: the time zone, the languages (unless you chose them), the
position and the address WebRTC shows become the new exit's, in the pages that are
open, in their workers and in everything opened afterwards. A page sees what it would
see on a laptop carried to another country: the clock changes, and `languagechange`
fires. `proxyExit` is then the new exit and `exitMovedAt` says when.

A program that makes the proxy change (a rotation link, a provider's API) need not
wait for the next look: `POST /api/proxy/check` with `{"profileId": "<id>"}` asks the
proxy now, and the running profile is moved by the time the reply comes.

What does not move: the language the browser's own texts and `Intl` formats default
to (`--lang`, set at the start, as a real Chrome's is until it is restarted), and
connections that were already open, which stay on the address they were made from.

**A machine without a graphics card.** The setting `graphics` is `"auto"` (find out
from the machine's display adapters), `"software"` (it has none) or `"card"`. See
[Limitations](limitations.md) for what a page reads there.

**Lists a profile carries.** Fonts, voices and media devices are part of a profile
from the moment it is made. Its languages are not, unless given: the first time such a
profile runs, the manager asks its browser which languages (and, for profiles saved
by early versions, voices) it reported and saves them in the profile, so that it
reports the same on any computer afterwards.
