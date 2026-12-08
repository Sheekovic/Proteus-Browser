// What sites read to fingerprint a profile.
//
// The kernel (patch 0070) appends, for an active profile, one line per page or frame
// report to "Proteus Reads.jsonl" in the browser's profile folder: the time, the top
// site, the frame's origin and the fingerprinting interfaces it read, as Blink counts
// them. Nothing of this is visible to the page. Here those lines are gathered per
// site for the window and the API.

import { readFile, rm } from 'node:fs/promises';
import { join } from 'node:path';

export const READS_FILE = 'Proteus Reads.jsonl';

/** The file inside a profile's folder (the browser keeps its own in "browser/Default"). */
export function readsFile(profileDir: string): string {
  return join(profileDir, 'browser', 'Default', READS_FILE);
}

export interface SiteReads {
  site: string;
  /** Origins other than the site's own that read something inside it (frames). */
  frames: string[];
  /** Interface name -> how many page or frame reports named it. */
  reads: Record<string, number>;
  /** The kinds the reads fall in: canvas, webgl, audio, fonts, screen, ... */
  kinds: string[];
  first: number;
  last: number;
}

// The kind of an interface, from the name the kernel gives it.
const KINDS: Array<[RegExp, string]> = [
  [/^(canvas|offscreenCanvas)\./, 'canvas'],
  [/^webgl\./, 'webgl'],
  [/^webgpu\./, 'webgpu'],
  [/^audio\./, 'audio'],
  [/^(fonts\.|element\.getClientRects|range\.getClientRects|canvas\.measureText)/, 'fonts'],
  [/^(screen\.|window\.devicePixelRatio|window\.matchMedia)/, 'screen'],
  [/^(navigator\.|userAgentData\.)/, 'navigator'],
  [/^(mediaDevices\.|media\.|mediaCapabilities\.)/, 'media'],
  [/^webrtc\./, 'webrtc'],
  [/^speechSynthesis\./, 'voices'],
  [/^intl\./, 'time zone'],
];

export function kindOf(name: string): string {
  // measureText is a canvas call made to measure fonts: it counts as fonts.
  if (name === 'canvas.measureText') return 'fonts';
  for (const [pattern, kind] of KINDS) if (pattern.test(name)) return kind;
  return 'other';
}

interface Line {
  t?: unknown;
  site?: unknown;
  frame?: unknown;
  reads?: unknown;
}

/** Each site's reads, the latest first. A missing file is no reads. */
export async function readFingerprintReads(profileDir: string): Promise<SiteReads[]> {
  let text: string;
  try {
    text = await readFile(readsFile(profileDir), 'utf8');
  } catch (error) {
    if ((error as NodeJS.ErrnoException).code === 'ENOENT') return [];
    throw error;
  }
  const sites = new Map<string, { frames: Set<string>; reads: Map<string, number>; first: number; last: number }>();
  for (const raw of text.split('\n')) {
    if (raw.trim() === '') continue;
    let line: Line;
    try {
      line = JSON.parse(raw) as Line;
    } catch {
      // A line cut short when the browser was killed mid-write.
      continue;
    }
    if (typeof line.site !== 'string' || !Array.isArray(line.reads)) continue;
    const t = typeof line.t === 'number' ? line.t : 0;
    let entry = sites.get(line.site);
    if (entry === undefined) {
      entry = { frames: new Set(), reads: new Map(), first: t, last: t };
      sites.set(line.site, entry);
    }
    entry.first = Math.min(entry.first, t);
    entry.last = Math.max(entry.last, t);
    if (typeof line.frame === 'string' && line.frame !== line.site) entry.frames.add(line.frame);
    for (const name of line.reads) {
      if (typeof name === 'string') entry.reads.set(name, (entry.reads.get(name) ?? 0) + 1);
    }
  }
  return [...sites.entries()]
    .map(([site, entry]) => {
      const names = [...entry.reads.keys()].sort();
      return {
        site,
        frames: [...entry.frames].sort(),
        reads: Object.fromEntries(names.map((name) => [name, entry.reads.get(name) ?? 0])),
        kinds: [...new Set(names.map(kindOf))].sort(),
        first: entry.first,
        last: entry.last,
      };
    })
    .sort((a, b) => b.last - a.last);
}

/** Forgets what was kept. The browser starts a new file at its next report. */
export async function clearFingerprintReads(profileDir: string): Promise<void> {
  await rm(readsFile(profileDir), { force: true });
}
