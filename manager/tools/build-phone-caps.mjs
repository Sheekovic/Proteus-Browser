// Makes manager/src/phone-caps.json from readings of real phones' hardware: what the
// collector page (manager/ui/collect.html) read on each, as tools/read-surface.mjs
// saves it when the page is opened on a phone.
//
// A generated phone identity names a graphics card. Without a reading of that card it
// reports the limits of the card of whatever machine it runs on. With one, an iPhone
// profile has what Safari on an iPhone says its card can do (every iPhone says "Apple
// GPU", so one reading serves all of them), and each Android phone that was read
// becomes a phone a profile can be: its model, screen, processor count, memory and
// card, with the card's own limits.
//
// A reading of the reading page (docs/reading.html, as readings donated there are) is
// taken too, once the page reads the card's limits (its webglCaps). One from before
// then, of a phone not listed, is taken when a phone listed has a card of its family
// that agrees with every limit, extension and precision it read: that phone's
// capabilities serve it (capsFrom names it). The readings of the card's siblings
// come first on the command line.
//
// usage: node build-phone-caps.mjs <fingerprint.json> [<fingerprint.json> ...]

import { readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const files = process.argv.slice(2);
if (files.length === 0) {
  console.error('usage: node build-phone-caps.mjs <fingerprint.json> [<fingerprint.json> ...]');
  process.exit(2);
}
const out = {
  note: 'Made by manager/tools/build-phone-caps.mjs from readings of real phones. Not edited by hand.',
  ios: null,
  android: [],
};
// The WebGL enums of the limits the reading page names in its "params" (machine.webgl).
const PARAM_ENUMS = {
  MAX_TEXTURE_SIZE: 3379, MAX_RENDERBUFFER_SIZE: 34024, MAX_CUBE_MAP_TEXTURE_SIZE: 34076, MAX_VERTEX_ATTRIBS: 34921,
  MAX_VERTEX_UNIFORM_VECTORS: 36347, MAX_FRAGMENT_UNIFORM_VECTORS: 36349, MAX_VARYING_VECTORS: 36348,
  MAX_COMBINED_TEXTURE_IMAGE_UNITS: 35661, MAX_TEXTURE_IMAGE_UNITS: 34930, MAX_VERTEX_TEXTURE_IMAGE_UNITS: 35660,
  ALIASED_LINE_WIDTH_RANGE: 33902, ALIASED_POINT_SIZE_RANGE: 33901, MAX_VIEWPORT_DIMS: 3386, MAX_3D_TEXTURE_SIZE: 32883,
  MAX_ARRAY_TEXTURE_LAYERS: 35071, MAX_DRAW_BUFFERS: 34852, MAX_SAMPLES: 36183, MAX_UNIFORM_BUFFER_BINDINGS: 35375,
  MAX_COLOR_ATTACHMENTS: 36063,
};
// What an older reading page read of the card (before it read the whole of webglCaps):
// some limits by name, the extensions and the precision of four formats per shader.
function partialCaps(page) {
  const caps = {};
  for (const [key, kind] of [['1', 'webgl'], ['2', 'webgl2']]) {
    const gl = page.machine?.[kind];
    if (!gl || typeof gl.params !== 'string') continue;
    const p = {};
    for (const item of gl.params.split(' ')) {
      const [name, value] = item.split('=');
      if (!(name in PARAM_ENUMS)) continue;
      const numbers = value.split('/').map(Number);
      p[PARAM_ENUMS[name]] = numbers.length === 1 ? numbers[0] : numbers;
    }
    caps[key] = { p, e: String(gl.extensions ?? '').split(' ').filter(Boolean), precision: String(gl.precision ?? '') };
  }
  return caps['1'] ? caps : null;
}
// The precision a full reading has, in the older page's form: per shader low, medium
// and high float, then high int.
function precisionOf(s) {
  const at = (i) => s.slice(i * 3, i * 3 + 3).join('.');
  return `${at(0)} ${at(1)} ${at(2)} ${at(5)} | ${at(6)} ${at(7)} ${at(8)} ${at(11)}`;
}
// The full capabilities of a phone already read whose card is of the same family
// (WebGPU vendor and architecture) and which agrees with every value the older reading
// has: Adreno 830 and 840 answer alike in every limit, extension and precision read.
function siblingCaps(reading, partial) {
  for (const phone of out.android) {
    if (phone.webgpu.vendor !== reading.webgpu?.vendor || phone.webgpu.architecture !== reading.webgpu?.architecture) continue;
    const agrees = Object.entries(partial).every(([key, part]) => {
      const full = phone.webglCaps?.[key];
      return full && Object.entries(part.p).every(([gl, value]) => JSON.stringify(full.p[gl]) === JSON.stringify(value)) &&
        JSON.stringify([...full.e].sort()) === JSON.stringify([...part.e].sort()) &&
        (!part.precision || precisionOf(full.s) === part.precision);
    });
    if (agrees) return { caps: phone.webglCaps, from: phone.model };
  }
  return null;
}

// A reading of the reading page (docs/reading.html), as donated readings are, in the
// collector page's form. The page is served over https only; its file is named by the
// day it was donated on.
function fromReadingPage(page, file) {
  const [width, height, , pixelRatio] = String(page.machine?.screen ?? '').split('/').map(Number);
  let webgpu = { vendor: '', architecture: '' };
  try {
    const info = JSON.parse(page.machine?.gpuInfoAll ?? '{}');
    webgpu = { vendor: String(info.vendor ?? ''), architecture: String(info.architecture ?? '') };
  } catch { /* none */ }
  return {
    secureContext: true, userAgent: page.navigator.userAgent,
    collectedAt: (/(\d{4}-\d{2}-\d{2})/.exec(file) ?? [])[1] ?? null,
    uaData: { model: page.uaData?.high?.model ?? page.uaData?.model, platformVersion: page.uaData?.high?.platformVersion },
    screen: { width, height }, devicePixelRatio: pixelRatio,
    hardwareConcurrency: page.navigator.hardwareConcurrency, deviceMemory: page.navigator.deviceMemory,
    webgl: { vendor: page.machine.webgl.vendor, renderer: page.machine.webgl.renderer },
    webglCaps: page.webglCaps, partialCaps: page.webglCaps ? null : partialCaps(page), webgpu,
    screenColours: screenColoursOf(page.media),
    heapLimit: page.memory?.limit,
    bars: barsOf(page.speed?.screen),
    webgpuLimits: webgpuLimitsOf(page.machine?.gpuLimits),
    webgpuFeatures: webgpuFeaturesOf(page.machine?.gpuFeatures),
    // A pen besides the touch screen: a fine pointer among the phone's pointers.
    pen: page.media?.['(any-pointer: fine)'] === true ? true : page.media && typeof page.media === 'object' ? false : undefined,
  };
}
// The WebGPU adapter's limits, as the reading page reads them ("name=value ...").
function webgpuLimitsOf(text) {
  if (typeof text !== 'string') return null;
  const limits = {};
  for (const item of text.split(' ')) {
    const [name, value] = item.split('=');
    if (/^max|^min/.test(name) && /^\d+$/.test(value ?? '')) limits[name] = Number(value);
  }
  return Object.keys(limits).length > 0 ? limits : null;
}
// The WebGPU adapter's features, as the reading page reads them ("name name ...").
function webgpuFeaturesOf(text) {
  if (typeof text !== 'string') return null;
  const features = text.split(' ').filter((name) => /^[a-z0-9-]+$/.test(name));
  return features.length > 0 ? features : null;
}
// What the system's bars and Chrome's toolbar leave of the screen, as the phone read
// it: screen.availHeight, and the page's innerWidth and innerHeight (a Galaxy S26
// Ultra leaves 779 and 384 by 721 of 384 by 832, a Galaxy Z Fold7 unfolded 785 and
// 749 by 687 of 750 by 832).
function barsOf(screen) {
  const [width, height, , availHeight] = screen?.size ?? [];
  const [, , viewWidth, viewHeight] = screen?.window ?? [];
  const fits = (value, most) => Number.isInteger(value) && value > 0 && value <= most;
  return fits(availHeight, height) && fits(viewWidth, width) && fits(viewHeight, availHeight)
    ? { availHeight, viewWidth, viewHeight } : null;
}
// What the screen shows, from the media features: kernel patch 0078 answers them so.
function screenColoursOf(media) {
  if (!media || typeof media['(dynamic-range: high)'] !== 'boolean') return null;
  return {
    dynamicRange: media['(dynamic-range: high)'] ? 'high' : 'standard',
    colorGamut: media['(color-gamut: rec2020)'] ? 'rec2020' : media['(color-gamut: p3)'] ? 'p3' : 'srgb',
  };
}

// The Android version the phone was read on: a profile of it gets that one or a later.
function androidOf(reading) {
  const version = reading.uaData?.platformVersion;
  return typeof version === 'string' && /^\d+(\.\d+){0,2}$/.test(version) ? { platformVersion: version } : {};
}

// The heap limit the phone reports (performance.memory), for kernel patch 0086.
function heapOf(reading) {
  return Number.isSafeInteger(reading.heapLimit) && reading.heapLimit > 0 ? { heapLimit: reading.heapLimit } : {};
}

for (const file of files) {
  const raw = JSON.parse(readFileSync(file, 'utf8'));
  const reading = raw.machine && raw.navigator ? fromReadingPage(raw, file) : raw;
  if (!reading.secureContext) throw new Error(`${file} was not read on a secure page: the model and version details are missing`);
  const androidModel = /Android/.test(reading.userAgent) ? reading.uaData?.model : undefined;
  if (!reading.webglCaps || !reading.webglCaps['1']) {
    // A reading without the card's limits (the reading page read them only later)
    // still tells a phone already listed what its screen shows and its Android.
    const listed = out.android.find((phone) => phone.model === androidModel);
    if (listed) {
      Object.assign(listed, reading.screenColours ?? {}, androidOf(reading), heapOf(reading), reading.bars ?? {},
      reading.webgpuLimits ? { webgpuLimits: reading.webgpuLimits } : {},
      reading.webgpuFeatures ? { webgpuFeatures: reading.webgpuFeatures } : {}, reading.pen ? { pen: true } : {});
      continue;
    }
    // A phone not listed yet, whose card answers as one already read does.
    const sibling = androidModel && reading.partialCaps ? siblingCaps(reading, reading.partialCaps) : null;
    if (!sibling) throw new Error(`${file} has no graphics capabilities: read the phone again`);
    reading.webglCaps = sibling.caps;
    reading.capsFrom = sibling.from;
  }
  const card = { vendor: reading.webgl.vendor, renderer: reading.webgl.renderer };
  if (/iPhone/.test(reading.userAgent)) {
    out.ios = {
      readFrom: reading.userAgent, readAt: reading.collectedAt, webgl: card, webglCaps: reading.webglCaps,
      webgpu: reading.webgpu ?? { vendor: '', architecture: '' },
      ...(reading.webgpuLimits ? { webgpuLimits: reading.webgpuLimits } : {}),
      ...(reading.webgpuFeatures ? { webgpuFeatures: reading.webgpuFeatures } : {}),
    };
  } else if (/Android/.test(reading.userAgent)) {
    const model = reading.uaData?.model;
    if (!model) throw new Error(`${file}: the phone did not tell its model`);
    out.android = out.android.filter((phone) => phone.model !== model);
    out.android.push({
      model, readFrom: reading.userAgent, readAt: reading.collectedAt,
      width: reading.screen.width, height: reading.screen.height, pixelRatio: reading.devicePixelRatio,
      cores: reading.hardwareConcurrency, memory: reading.deviceMemory,
      webgl: card, webglCaps: reading.webglCaps, webgpu: reading.webgpu ?? { vendor: '', architecture: '' },
      ...(reading.capsFrom ? { capsFrom: reading.capsFrom } : {}),
      ...(reading.screenColours ? reading.screenColours : {}),
      ...androidOf(reading),
      ...heapOf(reading),
      ...(reading.bars ?? {}),
      ...(reading.webgpuLimits ? { webgpuLimits: reading.webgpuLimits } : {}),
      ...(reading.webgpuFeatures ? { webgpuFeatures: reading.webgpuFeatures } : {}),
      ...(reading.pen ? { pen: true } : {}),
    });
  } else {
    throw new Error(`${file} is not a phone's reading`);
  }
}
out.android.sort((a, b) => a.model.localeCompare(b.model));
const target = join(dirname(fileURLToPath(import.meta.url)), '..', 'src', 'phone-caps.json');
writeFileSync(target, JSON.stringify(out, null, 1) + '\n');
console.log(`iPhone: ${out.ios ? `${Object.keys(out.ios.webglCaps['1'].p).length} limits, ${out.ios.webglCaps['1'].e.length} extensions` : 'not read'}`);
for (const phone of out.android) console.log(`Android ${phone.model}: ${phone.webgl.renderer}, ${phone.width}x${phone.height} @${phone.pixelRatio}`);
console.log('written:', target);
