// Translates a profile into what the Proteus kernel consumes: the JSON file read
// through --proteus-config, and the command line for the browser process.

import { addedFor, featuresSwitchedOff, hiddenFor, keptConstantsFor, phoneOnlyFeatures } from './surface.ts';
import { androidHasPen, androidHeapLimitFor, androidWebgpuFeaturesFor, androidWebgpuLimitsFor } from './android.ts';
import { IOS_WEBGPU, IOS_WEBGPU_FEATURES, IOS_WEBGPU_LIMITS } from './ios.ts';
import { createHash } from 'node:crypto';
import { existsSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { deflateSync } from 'node:zlib';

import { androidAnswers, buildFontSubstitutes } from './fontSubstitutes.ts';
import { graphicsArgs } from './graphics.ts';
import { cameraSource, NO_REAL, type Profile } from './profile.ts';
import { claimOf, shapeSwitches } from './transportClaim.ts';
import { withNewerExtensions } from './webglCaps.ts';
import type { Voice } from './profile.ts';

/**
 * The most characters a configuration may take on the command lines of the kernel's
 * child processes. Windows gives a command line 32,767. Measured on a running profile,
 * the kernel's own switches take some 1,500 of them on the longest (a page's
 * process); this leaves them more than three times that.
 */
export const MAX_PACKED_CONFIG = 27_500;

/**
 * How many characters `json`, a configuration as written to the profile's kernel.json,
 * takes on those command lines: the kernel deflates it and writes that in base64
 * (patch 0031: "z:<bytes>:<base64>"). Mostly names, it comes to about a third.
 */
export function packedConfigLength(json: string): number {
  const bytes = Buffer.byteLength(json);
  return `z:${bytes}:`.length + Math.ceil(deflateSync(json, { level: 9 }).length / 3) * 4;
}

/**
 * The voices' addresses (voiceURI) as the kernel takes them (patch 0030). A voice
 * without one of its own has its name for an address, and nothing is written. Safari's
 * are long and alike ("com.apple.voice.super-compact.en-US.Samantha"), and 68 of them
 * spelled out would not fit the configuration, so what they share is written once:
 * `shapes` holds them with "%l" for the voice's language and "%n" for its last part,
 * and `written` says per voice which shape ("#1"), with which last part when that is
 * not the name without its spaces ("#1:Deranged"); "" is the first shape as it is.
 */
export function voiceAddresses(voices: readonly Voice[]): { shapes: string[]; written: string[] } {
  if (!voices.some((voice) => voice.uri !== undefined && voice.uri !== voice.name)) {
    return { shapes: [], written: voices.map(() => '') };
  }
  const parts = voices.map((voice) => {
    const uri = voice.uri ?? voice.name;
    const dot = uri.lastIndexOf('.');
    // An address the shapes cannot say (no dot, or a mark of theirs in it) is written whole.
    if (dot <= 0 || uri.includes('%') || uri.startsWith('#')) return { uri, shape: null, last: '' };
    const head = uri.slice(0, dot);
    const at = voice.lang === '' ? -1 : head.lastIndexOf(voice.lang);
    const shape = (at < 0 ? head : head.slice(0, at) + '%l' + head.slice(at + voice.lang.length)) + '.%n';
    return { uri, shape, last: uri.slice(dot + 1) };
  });
  const count = new Map<string, number>();
  for (const part of parts) if (part.shape !== null) count.set(part.shape, (count.get(part.shape) ?? 0) + 1);
  // The commonest shape first: its voices then need nothing written at all.
  const shapes = [...count].sort((a, b) => b[1] - a[1]).slice(0, 16).map(([shape]) => shape);
  const written = parts.map((part, index) => {
    const number = part.shape === null ? -1 : shapes.indexOf(part.shape);
    if (number < 0) return part.uri;
    const plain = part.last === voices[index].name.replaceAll(' ', '');
    if (number === 0 && plain) return '';
    return plain ? `#${number}` : `#${number}:${part.last}`;
  });
  return { shapes, written };
}

/** A number from 0 up to 1 that belongs to this profile and `purpose`. */
function fraction(profile: Profile, purpose: string): number {
  return createHash('sha256').update(`${profile.seed}|${purpose}`).digest().readUInt32BE(0) / 2 ** 32;
}

const BATTERY_PERIOD_MS = 6 * 3600_000;

/**
 * The battery a page is told about, never this machine's own: a laptop's real charge
 * would be the same in every profile running on it. A computer is on its charger and
 * full, which is also what one without a battery reports. A phone runs on its
 * battery: it starts each quarter of the day well charged and loses a few percent an
 * hour, the same amount whether the browser was restarted in between or not.
 */
function batteryOf(profile: Profile, now: number): Record<string, unknown> {
  if (profile.mobile === null) return { charging: true, level: 1 };
  const period = Math.floor(now / BATTERY_PERIOD_MS);
  return {
    charging: false,
    level: Math.round((0.7 + 0.3 * fraction(profile, `battery ${period}`)) * 100) / 100,
    drainPerHour: Math.round((0.04 + 0.05 * fraction(profile, 'battery drain')) * 1000) / 1000,
    at: period * BATTERY_PERIOD_MS / 1000,
  };
}

/**
 * The line a page is told the device is on (kernel patch 0049), instead of what the
 * browser measures: through a proxy that is the proxy's detour, slow and moving. A
 * round trip of 50, 100 or 150 milliseconds and, for three profiles in four, more
 * than the ten megabits a page is ever told; the same for a profile at every start.
 */
function lineOf(profile: Profile): { rtt: number; downlinkKbps: number } {
  const rtt = [50, 50, 100, 100, 100, 150][Math.floor(fraction(profile, 'line rtt') * 6)];
  const speed = fraction(profile, 'line speed');
  const downlinkKbps = speed < 0.75 ? 12_000 : 3000 + Math.round(fraction(profile, 'line slower') * 120) * 50;
  return { rtt, downlinkKbps };
}

/**
 * The limits of a phone's WebGPU adapter worth sending to the kernel, which states
 * each one's weaker value, the card's or the machine's (patches 0090 and 0104):
 *  - an alignment (a name beginning with "min") only where it is at least 256, every
 *    desktop card's in Dawn. An iPhone's 32 is weaker on no machine, and a kernel
 *    without patch 0104 would state it, though a device could not be had with it;
 *  - not a count of 65535 or more (bindings in a group, dynamic buffers, workgroups):
 *    no desktop card in Dawn states more, so it lowers nothing and only takes room.
 */
function webgpuLimitsToSend(limits: Readonly<Record<string, number>>): Record<string, number> {
  return Object.fromEntries(Object.entries(limits).filter(([name, value]) =>
    name.startsWith('min') ? value >= 256 : name.endsWith('Size') || value < 65535));
}

/**
 * The JSON document the kernel's config loader (base/proteus/proteus_config.cc) parses.
 * `now` is the moment of the launch, in milliseconds; `fontDir` the folder of the fonts
 * that come with Proteus, when it is there (bundled.ts).
 */
export function buildKernelConfig(profile: Profile, now: number = Date.now(), fontDir?: string): Record<string, unknown> {
  // A profile saved before the real set existed has none: nothing is left as it is.
  const real = { ...NO_REAL, ...profile.real };
  const config: Record<string, unknown> = {
    seed: profile.seed,
    userAgent: profile.userAgent,
    platform: profile.platform,
    uaData: profile.uaData,
    hardwareConcurrency: profile.hardwareConcurrency,
    deviceMemory: profile.deviceMemory,
    // A phone's one screen is built in, which a page that may ask for the screens'
    // details is told (kernel patch 0033); a computer's is left as a monitor's.
    // A computer's scale goes to the kernel as pixelRatio: pages are laid out at it
    // while the window is drawn at the machine's own (kernel patch 0035).
    screen: profile.mobile !== null ? { ...profile.screen, internal: true }
        : profile.screen.devicePixelRatio === undefined ? profile.screen
        : { ...profile.screen, pixelRatio: profile.screen.devicePixelRatio },
    canvasNoise: profile.noise.canvas,
    audioNoise: profile.noise.audio,
    webglVendor: profile.webgl.vendor,
    webglRenderer: profile.webgl.renderer,
    webRtcPolicy: profile.webrtc,
    // A page that is shown keeps the focus, whatever window has the system's: one
    // profile of many side by side, or one driven by a script, is otherwise a page
    // that is clicked and typed into while it says no one is looking at it. A tab
    // behind another still loses it, as in any browser (kernel patch 0079).
    keepFocus: true,
  };
  // Withheld at the owner's choice (Profile.block); the kernel leaves both alone otherwise.
  if (profile.block?.canvas === true) config.canvasBlock = true;
  if (profile.block?.audio === true) config.audioBlock = true;
  // Empty values mean "use the machine's own", which the kernel does by default.
  if (profile.fonts.length > 0 && !real.fonts) {
    config.fonts = profile.fonts;
    // Lets a claimed font the machine lacks still be found (see fontSubstitutes.ts).
    // With the fonts that come with Proteus, the stand-ins are those and the folder
    // goes to the kernel, which counts its fonts as installed (kernel patch 0038).
    config.fontAliases = buildFontSubstitutes(profile.fonts, fontDir === undefined ? {} : { shippedFor: profile.os });
    if (fontDir !== undefined) {
      config.fontDir = fontDir;
      if (profile.os === 'android') config.fontAnswers = androidAnswers(profile.fonts);
    }
  }
  if (profile.webglCaps !== null && !real.webgl) {
    config.webglCaps = profile.mobile === null ? withNewerExtensions(profile.webglCaps) : profile.webglCaps;
  }
  if ((profile.webgpu.vendor !== '' || profile.webgpu.architecture !== '') && !real.webgpu) config.webgpu = profile.webgpu;
  // An iPhone profile made while its navigator.gpu was hidden names no card: its
  // adapter would answer as the machine's, so it answers as an iPhone's.
  else if (profile.os === 'ios' && !real.webgpu) config.webgpu = { ...IOS_WEBGPU };
  // The kernel takes a voice for a local one that is not the default unless told
  // otherwise, so only what differs is written: a phone's 92 voices are a third shorter.
  if (profile.voices.length > 0 && !real.voices) {
    const addresses = voiceAddresses(profile.voices);
    if (addresses.shapes.length > 0) config.voiceUris = addresses.shapes;
    config.voices = profile.voices.map((voice, index) => ({
      name: voice.name,
      lang: voice.lang,
      ...(voice.local ? {} : { local: false }),
      ...(voice.default ? { default: true } : {}),
      ...(addresses.written[index] === '' ? {} : { uri: addresses.written[index] }),
    }));
  }
  if (profile.mediaDevices !== null && !real.media) config.mediaDevices = profile.mediaDevices;
  if (profile.webrtc === 'proxyOnly' && profile.webrtcPublicIp !== '') {
    config.webRtcPublicIp = profile.webrtcPublicIp;
  }
  if (profile.mobile !== null) {
    // A phone with a pen has a fine pointer besides its screen (kernel patch 0093).
    config.mobile = profile.os === 'android' && androidHasPen(profile.uaData?.model) ? { ...profile.mobile, pen: true } : profile.mobile;
  }
  config.battery = batteryOf(profile, now);
  // Chrome on a phone also says which kind of connection it is on; on Wi-Fi it
  // gives no upper speed. Desktop Chrome has neither value, and Safari (below) has
  // no navigator.connection or navigator.getBattery at all.
  // How fast the connection is comes from the profile on both (lineOf).
  if (profile.colorScheme !== '') config.colorScheme = profile.colorScheme;
  if (profile.os !== 'ios') config.connection = { ...(profile.os === 'android' ? { type: 'wifi' } : {}), ...lineOf(profile) };
  // What desktop Chrome has and the profile's browser does not (surface.ts). A kernel
  // from before patch 0029 knows only interface names and leaves the rest.
  if (!real.surface) {
    const hidden = hiddenFor(profile.os);
    if (Object.keys(hidden).length > 0) config.hide = hidden;
    const kept = keptConstantsFor(profile.os);
    if (Object.keys(kept).length > 0) config.keepConstants = kept;
    const added = addedFor(profile.os);
    if (added !== null) config.add = added;
  }
  if (profile.os === 'ios') {
    // Safari: Apple's vendor string, no client hints in script or in requests, no
    // window.chrome, none of the Navigator members Safari lacks, and (unlike an
    // Android phone) the built-in PDF viewer plugins.
    delete config.uaData;
    delete config.deviceMemory;
    delete config.battery;
    config.vendor = 'Apple Computer, Inc.';
    // And Safari's network handshake (kernel patch 0028; an older kernel ignores it).
    config.transport = 'safari';
    config.clientHints = false;
    config.chromeObject = false;
    if (profile.mobile !== null) config.mobile = { ...profile.mobile, pdfViewer: true };
  }
  if (profile.geolocation !== null && !real.location) config.geolocation = profile.geolocation;
  if (profile.languages.length > 0 && !real.languages) config.languages = profile.languages;
  if (profile.timezone !== '' && !real.timezone) config.timezone = profile.timezone;
  // The surfaces the owner left as they are (Profile.real): the kernel's change for
  // each is switched off by not giving it the value. A phone keeps its screen, which
  // the page is laid out in.
  if (real.webgl) { delete config.webglVendor; delete config.webglRenderer; }
  if (real.hardware) { delete config.hardwareConcurrency; delete config.deviceMemory; }
  // An Android phone's script heap is smaller than a computer's, by its memory (kernel
  // patch 0086; an older kernel ignores it and reports the machine's).
  if (profile.os === 'android' && profile.mobile !== null && !real.hardware) {
    config.jsHeapSizeLimit = androidHeapLimitFor(profile.uaData?.model, profile.deviceMemory);
  }
  // A phone that was read states its WebGPU adapter's limits, each where the machine's
  // is larger, and only the machine's features that its card has (kernel patches 0090
  // and 0104; an older kernel ignores the features).
  const readPhone = profile.mobile !== null && !real.webgl;
  const webgpuLimits = !readPhone ? undefined
    : profile.os === 'android' ? androidWebgpuLimitsFor(profile.uaData?.model)
    : profile.os === 'ios' ? IOS_WEBGPU_LIMITS : undefined;
  if (webgpuLimits) config.webgpuLimits = webgpuLimitsToSend(webgpuLimits);
  const webgpuFeatures = !readPhone ? undefined
    : profile.os === 'android' ? androidWebgpuFeaturesFor(profile.uaData?.model)
    : profile.os === 'ios' ? IOS_WEBGPU_FEATURES : undefined;
  if (webgpuFeatures) config.webgpuFeatures = [...webgpuFeatures];
  if (real.screen && profile.mobile === null) delete config.screen;
  if (real.battery) delete config.battery;
  if (real.connection) delete config.connection;
  if (real.focus) delete config.keepFocus;
  return config;
}

export interface LaunchPaths {
  /** Chromium user data directory for this profile. */
  userDataDir: string;
  /** Where the kernel config JSON for this launch was written. */
  configFile: string;
  /**
   * Proxy for the kernel to use instead of the profile's own, as a --proxy-server
   * value: the local relay of a proxy that needs a login.
   */
  proxyServer?: string;
  /**
   * A sound file of silence, for a profile whose camera picture is not the machine's:
   * its microphone plays this.
   */
  silenceFile?: string;
  /** The video of a covered lens, for a profile whose camera shows that (coveredLens.ts). */
  coveredLensFile?: string;
  /**
   * False when the kernel's sandboxed network service could not be given access to
   * the kernel's own files (see winSandbox.ts). It would die at start and take the
   * first page with it, so the kernel is then started without that one sandbox.
   */
  networkSandbox?: boolean;
  /**
   * True when the profile's WebRTC UDP goes through the manager's relay on 127.0.0.1
   * (udpRelay.ts). On Windows the sandboxed network service may not send UDP to
   * 127.0.0.1, so the kernel is then started without that one sandbox; the others
   * (the pages' above all) stay.
   */
  udpRelay?: boolean;
  /** The system the manager runs on, when it is not this one (the tests). */
  hostPlatform?: NodeJS.Platform;
  /**
   * True when this machine has no screen to open a window on (a Linux server): the
   * kernel is started without a window, which it would otherwise refuse to start for.
   */
  noDisplay?: boolean;
  /** Whether this machine is taken to have no graphics card a browser can draw with (graphics.ts). */
  softwareGraphics?: boolean;
  /** The ICU data file, in the kernel's folder, the profile runs on (icuDataFor). */
  icuData?: string;
}

/** The ICU data Chrome on Android has, beside the kernel in a release (kernel patch 0091). */
export const ANDROID_ICU_DATA = 'icudtl-android.dat';

/**
 * The ICU data file a profile runs on, where it is not the kernel's own: an Android
 * phone's lists 73 currencies and 11 collations, as both Galaxies read, where a
 * computer's lists 159 and 10. Undefined where the kernel has no such file (a release
 * up to 0.1.12, or a kernel without patch 0091, which would not take it).
 */
export function icuDataFor(profile: Profile, kernelPath: string): string | undefined {
  if (profile.os !== 'android' || profile.mobile === null) return undefined;
  return existsSync(join(dirname(kernelPath), ANDROID_ICU_DATA)) ? ANDROID_ICU_DATA : undefined;
}

/**
 * Keeps a starting browser from talking to anyone before the user does: without
 * these it fetches component updates, field trials and new-tab content from the
 * browser vendor's servers, through the profile's proxy, on every start.
 */
const QUIET_START_ARGS = [
  '--disable-background-networking',
  '--disable-component-update',
  '--disable-domain-reliability',
  '--disable-sync',
  '--disable-default-apps',
  '--no-pings',
];

/** Browser features that phone home or fetch content on their own; switched off for the same reason. */
const QUIET_DISABLED_FEATURES = [
  'OptimizationHints', 'MediaRouter', 'InterestFeedContentSuggestions', 'Translate', 'PreconnectToSearch',
  'Prewarm', 'AimEnabled', 'AimServerEligibilityEnabled', 'AimServerRequestOnStartupEnabled', 'DnsOverHttpsUpgrade',
];

/**
 * Features Google switches on in its own Chrome, from its servers, and that a Chromium
 * build may leave off: `navigator.globalPrivacyControl`. Every Chrome read on
 * 2026-12-09 and 10 has it: Chrome 158 on a Mac and three Galaxies, and Chrome 159 on
 * two Windows computers (an RTX 4060 and an RX 6800 XT). Until then Chrome 158 on a
 * computer had no such name, and the manager switched it off; the kernel's own list
 * of experiments now switches it on as Chrome does, and this keeps it so whatever that
 * list says. Safari has no such name (an iPhone profile's surface takes it away).
 * Chrome 158 also had the Topics API and attribution reporting
 * (`document.browsingTopics`, `attributionSrc` on links and images); Chrome 159 has
 * neither, and they are no longer switched on.
 * Read side by side with Google Chrome (tools/compare-chrome.mjs).
 */
export const CHROME_ONLY_FEATURES = ['GlobalPrivacyControlApi'];

/**
 * The other way round: what a Chromium build may have and Google's Chrome no longer
 * has. Fenced frames (`HTMLFencedFrameElement`, `window.fence`): Google switched them
 * off everywhere (the same readings: none of the ten has them), where the manager had
 * switched them on for computers to match Chrome 158.
 */
export const CHROMIUM_ONLY_FEATURES = ['FencedFrames'];

/** Without it a browser on Windows has no PlayReady key system (see buildKernelArgs). */
export const WINDOWS_ONLY_FEATURE = 'HardwareSecureDecryption';

/**
 * Started "as administrator" on Windows, Chrome starts itself again without those
 * rights and the process that was started ends at once. Whoever started it then
 * believes the browser was closed: the manager stopped itself and left its window
 * with nothing to connect to, and a profile was reported as stopped while it ran.
 * With this the process that was started is the browser. Other systems ignore it.
 */
export const DO_NOT_DE_ELEVATE = '--do-not-de-elevate';

/**
 * A window under another stays a shown window. Chrome marks a covered window's pages
 * hidden, and a hidden page's timers run once a second and its frames stop: with ten
 * profiles side by side, nine were pages a script clicked while they said no one could
 * see them (measured on the kernel: "hidden", 4 of 200 timer ticks, no frames). With
 * this they say "visible" and run as the window in front does. Only covering is
 * changed: a tab behind another is hidden and slowed as in any browser, which the
 * switches libraries add (--disable-background-timer-throttling and the like) give
 * away, since a hidden page whose timers are not slowed is a browser being driven.
 */
export const COVERED_IS_SHOWN = '--disable-backgrounding-occluded-windows';

/**
 * What Chrome has on every system but Linux, and a kernel built for Linux therefore
 * lacks: Web Bluetooth (navigator.bluetooth and 13 interfaces), sharing
 * (navigator.share, navigator.canShare) and payment by a passkey (the
 * "extension:payment" a page reads of PublicKeyCredential.getClientCapabilities()).
 * A profile that claims another system is
 * given them on a Linux machine, so that it has what its claim has. An iPhone's
 * list of hidden names takes away what Safari does not have of them.
 */
export const NOT_ON_LINUX = ['WebBluetooth', 'WebShare', 'SecurePaymentConfirmation'];

/**
 * A browser without a window has no mouse as far as a page can tell: (hover: none),
 * (pointer: none). A computer has one, so a computer's profile started that way is
 * told it has: a hovering, fine pointer, which is what a window gives.
 */
export const POINTER_OF_A_MOUSE = '--blink-settings=primaryHoverType=2,availableHoverTypes=2,primaryPointerType=4,availablePointerTypes=4';

/** How much smaller than its screen, each way, a profile's window is asked for without a window. */
export const WINDOWLESS_ROOM = 40;

/** Whether a Linux machine has no screen a window could open on. */
export function withoutDisplay(platform: NodeJS.Platform = process.platform, env: NodeJS.ProcessEnv = process.env): boolean {
  return platform === 'linux' && !env.DISPLAY && !env.WAYLAND_DISPLAY;
}

/** Command-line arguments for launching the kernel with `profile`. */
/** A page's (prefers-reduced-motion) is "no-preference", whatever the machine says. */
export const NO_REDUCED_MOTION = '--force-prefers-no-reduced-motion';

/**
 * A page's clock (performance.now) steps by a tenth of a millisecond, as on almost
 * every computer. Where the processor does not say its time counter runs steadily,
 * as on most virtual servers, Chrome on Windows tosses a coin at each start and
 * half the time keeps a clock that steps by a whole millisecond: Google Chrome and
 * Proteus on such a server both read 1 ms, where the same Proteus on a computer read
 * 0.1. With this switch the kernel takes the fine clock on such a machine too, and
 * passes the choice to its other processes; where the counter is steady it is
 * already fine and the switch changes nothing.
 */
export const FINE_CLOCK = '--force-high-res-timeticks=enabled';

/** Switches that each name a list, and of which Chrome keeps only the last one given. */
const LIST_SWITCHES = [
  ['--enable-features', '--disable-features'],
  ['--enable-blink-features', '--disable-blink-features'],
] as const;

/**
 * `args` with each list switch given once. Chrome keeps only the last of a switch
 * given twice, so a `--disable-features` among the extra arguments took away the
 * manager's whole list: a desktop profile then had `navigator.globalPrivacyControl`,
 * which Chrome on a computer then had not, and lost the Topics API, attribution
 * reporting and fenced frames, which it then had. Both lists are now joined into one, in the place
 * of the first. A name one list adds and the other takes away is the later's: what
 * is asked for by hand wins over the manager's choice.
 */
export function mergeFeatureSwitches(args: readonly string[]): string[] {
  let result = [...args];
  for (const [on, off] of LIST_SWITCHES) {
    const lists = new Map<string, string[]>([[on, []], [off, []]]);
    const seen = new Set<string>();
    for (const arg of result) {
      const at = arg.indexOf('=');
      const name = at < 0 ? arg : arg.slice(0, at);
      const list = lists.get(name);
      if (list === undefined || at < 0) continue;
      seen.add(name);
      for (const feature of arg.slice(at + 1).split(',')) {
        const plain = feature.trim();
        if (plain === '') continue;
        const other = lists.get(name === on ? off : on)!;
        // A feature may carry parameters ("Name:key/value" or "Name<Trial"); it is the
        // name that is the same one.
        const key = (text: string) => text.split(/[:<]/)[0];
        const at2 = other.findIndex((f) => key(f) === key(plain));
        if (at2 >= 0) other.splice(at2, 1);
        if (!list.some((f) => key(f) === key(plain))) list.push(plain);
      }
    }
    if (seen.size === 0) continue;
    const placed = new Set<string>();
    const next: string[] = [];
    for (const arg of result) {
      const at = arg.indexOf('=');
      const name = at < 0 ? arg : arg.slice(0, at);
      if (!lists.has(name) || at < 0) {
        next.push(arg);
        continue;
      }
      if (placed.has(name)) continue;
      placed.add(name);
      const list = lists.get(name)!;
      if (list.length > 0) next.push(`${name}=${list.join(',')}`);
    }
    result = next;
  }
  return result;
}

export function buildKernelArgs(profile: Profile, paths: LaunchPaths, extraArgs: readonly string[]): string[] {
  // No screen: no window. Asked for by hand (among the extra arguments) it is the same.
  const windowless = extraArgs.some((arg) => /^--headless(=|$)/.test(arg));
  // Without a window the page gets the whole size asked for, less the browser's own
  // bars, and the kernel states a window's frame around it a little way in from the
  // screen's corner: asked for at the screen's size, the window a page read was wider
  // than its screen (2576 on a screen of 2560) and ran off its right and lower edges.
  // So it is asked for smaller, by more than the frame and the corner take together.
  const room = paths.noDisplay === true || windowless ? WINDOWLESS_ROOM : 0;
  const args = [
    `--user-data-dir=${paths.userDataDir}`,
    `--proteus-config=${paths.configFile}`,
    ...(paths.icuData ? [`--proteus-icu-data=${paths.icuData}`] : []),
    // Port 0 lets the kernel choose a free port; it reports the choice in
    // <user data dir>/DevToolsActivePort, which the launcher reads back.
    '--remote-debugging-port=0',
    '--no-first-run',
    '--no-default-browser-check',
    DO_NOT_DE_ELEVATE,
    COVERED_IS_SHOWN,
    // What the browser draws with where the machine has no graphics card (graphics.ts).
    ...graphicsArgs(paths.softwareGraphics === true),
    // The window must fit the screen the profile claims to have.
    // A phone's page area is emulated inside the window, which only has to be roomy
    // enough to show it under the browser's own toolbar.
  ];
  const real = { ...NO_REAL, ...profile.real };
  // A computer left with its own screen opens its window as Chrome would.
  if (profile.mobile !== null) args.push(`--window-size=${Math.max(520, profile.mobile.viewWidth + 40)},${profile.mobile.viewHeight + 140}`);
  else if (!real.screen) args.push(`--window-size=${profile.screen.availWidth - room},${profile.screen.availHeight - room}`);
  // A computer's pixel ratio is the scale its system shows things at. The browser is
  // started at the profile's, so everything that follows from it (the ratio a page
  // reads, media queries, how text is laid out) is that scale's and not the host's.
  // A kernel that knows the scale from the profile (pixelRatio, above) drops this
  // switch and keeps its window at the machine's scale; an earlier one obeys it.
  if (profile.mobile === null && profile.screen.devicePixelRatio !== undefined && !real.screen) {
    args.push(`--force-device-scale-factor=${profile.screen.devicePixelRatio}`);
  }
  if (profile.languages.length > 0 && !profile.real?.languages) {
    // Sets the locale Intl formats with; navigator.languages comes from the config.
    args.push(`--lang=${profile.languages[0]}`);
  }
  // Pages test for touch by looking for touch events, which exist from the start
  // only when asked for here.
  if (profile.mobile !== null) args.push('--touch-events=enabled');
  // A camera picture from a file: the kernel's stand-in devices take the place of the
  // machine's (their names are still the profile's), the picture is the file's and
  // the microphone plays a file of silence, where the stand-in would beep.
  // Without a file of its own, a profile whose devices are not the machine's shows a
  // covered lens: the machine's room and voice are not a profile's to give away.
  const source = cameraSource(profile);
  const picture = real.media ? undefined : source === 'file' ? profile.cameraFile : source === 'covered' ? paths.coveredLensFile : undefined;
  if (picture !== undefined) {
    args.push('--use-fake-device-for-media-stream', `--use-file-for-fake-video-capture=${picture}`);
    if (paths.silenceFile !== undefined) args.push(`--use-file-for-fake-audio-capture=${paths.silenceFile}`);
  }
  const switchedOn = real.surface ? [] : phoneOnlyFeatures(profile.os);
  if (!real.surface && (paths.hostPlatform ?? process.platform) === 'linux' && profile.os !== 'linux') switchedOn.push(...NOT_ON_LINUX);
  if (switchedOn.length > 0) args.push(`--enable-blink-features=${switchedOn.join(',')}`);
  const switchedOff = real.surface ? [] : featuresSwitchedOff(profile.os);
  if (switchedOff.length > 0) args.push(`--disable-blink-features=${switchedOff.join(',')}`);
  if (paths.noDisplay === true && !windowless) args.push('--headless=new');
  if ((paths.noDisplay === true || windowless) && profile.mobile === null) args.push(POINTER_OF_A_MOUSE);
  // What Google Chrome has switched on and a Chromium build may not (CHROME_ONLY_FEATURES).
  if (profile.os !== 'ios') args.push(`--enable-features=${CHROME_ONLY_FEATURES.join(',')}`);
  args.push(...QUIET_START_ARGS);
  // Whether the page is asked to keep still is the machine's setting, and a machine
  // reached over a remote desktop has animations turned off: Google Chrome on such a
  // Windows server answered (prefers-reduced-motion: reduce), which hardly any
  // computer a profile claims does. A profile answers as most do. Asked for by hand
  // (--force-prefers-reduced-motion among the extra arguments) the other wins.
  args.push(NO_REDUCED_MOTION);
  if ((paths.hostPlatform ?? process.platform) === 'win32') args.push(FINE_CLOCK);
  // The handshake must be that of the browser the profile claims to be (transportClaim.ts).
  const disabled = [...QUIET_DISABLED_FEATURES, ...shapeSwitches(claimOf(profile))];
  // Safari's handshake is reproduced for TLS over TCP and HTTP/2. Over QUIC the
  // kernel would be Chrome again, so a Safari profile does not use it.
  if (profile.os === 'ios') args.push('--disable-quic');
  disabled.push(...CHROMIUM_ONLY_FEATURES);
  // PlayReady is Windows' own: Chrome on Windows 11 has its key systems and no other
  // Chrome does. A kernel on Windows answers them where the machine can (patch 0055),
  // so a profile that is not a Windows one is started without what they need.
  if (profile.os !== 'windows') disabled.push(WINDOWS_ONLY_FEATURE);
  const relayedOnWindows = paths.udpRelay === true && (paths.hostPlatform ?? process.platform) === 'win32';
  if (paths.networkSandbox === false || relayedOnWindows) disabled.push('NetworkServiceSandbox');
  // Blocked at the owner's choice (Profile.block): WebGPU then finds no adapter, as on
  // a machine whose card it does not support, and WebGL gets no context.
  if (profile.block?.webgpu === true) disabled.push('WebGPUService');
  if (profile.block?.webgl === true) args.push('--disable-webgl', '--disable-webgl2');
  args.push(`--disable-features=${disabled.join(',')}`);
  if (paths.proxyServer !== undefined) {
    args.push(`--proxy-server=${paths.proxyServer}`);
  } else if (profile.proxy) {
    const scheme = profile.proxy.type === 'socks5' ? 'socks5' : 'http';
    args.push(`--proxy-server=${scheme}://${profile.proxy.host}:${profile.proxy.port}`);
  }
  args.push(...extraArgs);
  const merged = mergeFeatureSwitches(args);
  args.length = 0;
  args.push(...merged);
  // Without a start page the kernel would open its new-tab page, which loads
  // content from the browser vendor's servers.
  args.push(profile.startUrl !== '' ? profile.startUrl : 'about:blank');
  return args;
}
