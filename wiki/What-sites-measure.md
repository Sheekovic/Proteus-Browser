# What sites measure

## Modes

Under **Advanced → What sites may measure**, each surface has a mode:

| Surface | Protected (default) | Real | Blocked |
| --- | --- | --- | --- |
| Canvas pictures | A faint pattern of the profile's own, the same on every visit | Your computer's own | Drawn text and 3D read back blank |
| Audio | The same, for sound pages work out | Your computer's own | Offline renders come back silent |
| WebGL | The profile's graphics card | — | No WebGL context |
| WebGPU | The profile's graphics card | — | No adapter, as on a machine whose card WebGPU does not support |
| Location | The proxy's place, or the one you set | — | Refused to every site |
| Camera and microphone | The profile's devices, and a covered lens | — | Refused to every site; pages still see that devices exist, without their names |

**Few real browsers block anything**, so a blocked surface is itself unusual and
some sites break. Leave the defaults unless you have a reason. *Blocked canvas and
audio need a kernel newer than 0.1.8; WebGL, WebGPU, location, camera and microphone
work with any.*

Through the API the modes are `noise.canvas` / `noise.audio` (protected or real) and
`block` (`canvas`, `audio`, `webgl`, `webgpu`, `location`, `media`); a surface a
request does not name keeps what it had.

## What sites read

**•••** → **What sites read** shows, per site, which fingerprinting interfaces it
measured while the profile visited it:

| Kind | Examples |
| --- | --- |
| canvas | `toDataURL`, `getImageData`, `isPointInPath` |
| webgl / webgpu | `getParameter`, the debug renderer info, extensions, `requestAdapter` |
| audio | `OfflineAudioContext`, `startRendering`, `getChannelData` |
| fonts | `measureText`, `getClientRects`, `queryLocalFonts` |
| screen | `screen.width`, `devicePixelRatio`, `matchMedia` |
| navigator | `userAgent`, `platform`, `hardwareConcurrency`, `deviceMemory`, client hints |
| media / webrtc / voices | `enumerateDevices`, `canPlayType`, `RTCPeerConnection`, `getVoices` |
| time zone, other | `Intl.DateTimeFormat`, permissions, battery, gamepads, keyboard layout |

Frames of other sites inside a page (ad and anti-fraud scripts) are listed with it.

The browser counts these itself, as Chromium already does for its usage statistics;
**pages never see the list** and nothing is added to them. It stays in the profile's
folder and is not sent anywhere. **Forget** clears it. *Needs a kernel newer than
0.1.8.*

Use it to understand why a site flags a profile, and attach it to a
[detection report](https://github.com/Sheekovic/Proteus-Browser/issues/new?template=detection_report.yml).
