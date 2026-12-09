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
// taken too, once the page reads the card's limits (its webglCaps).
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
    webglCaps: page.webglCaps, webgpu,
    screenColours: screenColoursOf(page.media),
    heapLimit: page.memory?.limit,
  };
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
    if (!listed) throw new Error(`${file} has no graphics capabilities: read the phone again`);
    Object.assign(listed, reading.screenColours ?? {}, androidOf(reading), heapOf(reading));
    continue;
  }
  const card = { vendor: reading.webgl.vendor, renderer: reading.webgl.renderer };
  if (/iPhone/.test(reading.userAgent)) {
    out.ios = {
      readFrom: reading.userAgent, readAt: reading.collectedAt, webgl: card, webglCaps: reading.webglCaps,
      webgpu: reading.webgpu ?? { vendor: '', architecture: '' },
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
      ...(reading.screenColours ? reading.screenColours : {}),
      ...androidOf(reading),
      ...heapOf(reading),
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
