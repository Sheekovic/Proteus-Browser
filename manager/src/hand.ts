// How a hand moves a pointer and types, for driving a profile's page.
//
// A program that drives a page usually clicks without moving the pointer there and
// types a word in one instant. Pages that judge a visitor look at exactly that: where
// the pointer was before a click, how it got there, how long a key was down. The
// commands of browserControl.ts that click, type and scroll use what is worked out
// here: a pointer that travels a curved way to a point somewhere inside its target,
// fast in the middle and slow at both ends, and keys pressed one after another at an
// uneven pace. Nothing here touches a browser; it only says where and when.

/** A source of numbers from 0 up to 1, like Math.random; tests give their own. */
export type Random = () => number;

export interface Point { x: number; y: number }
export interface Box { x: number; y: number; width: number; height: number }

/** One place of the pointer on its way, and how long after the one before it. */
export interface Step extends Point { waitMs: number }

/** A number around `middle`, mostly within `spread` of it (the sum of three draws). */
export function around(middle: number, spread: number, random: Random): number {
  return middle + spread * ((random() + random() + random()) / 1.5 - 1);
}

const clamp = (value: number, low: number, high: number) => Math.min(high, Math.max(low, value));

/**
 * Where in `box` a hand clicks: near the middle, rarely near an edge, never on the
 * outermost tenth of it.
 */
export function pointIn(box: Box, random: Random): Point {
  const along = (start: number, size: number) => start + size * clamp(around(0.5, 0.28, random), 0.1, 0.9);
  return { x: along(box.x, box.width), y: along(box.y, box.height) };
}

/**
 * How long a hand takes from `from` to a target `size` wide at `to`, in milliseconds:
 * longer for a far or a small target (Fitts's law), with a person's unevenness.
 */
export function travelMs(from: Point, to: Point, size: number, random: Random): number {
  const distance = Math.hypot(to.x - from.x, to.y - from.y);
  const difficulty = Math.log2(distance / Math.max(size, 4) + 1);
  return clamp(around(140 + 115 * difficulty, 60 + 20 * difficulty, random), 90, 1800);
}

/**
 * The way of the pointer from `from` to `to`: a curve bent to one side, travelled
 * slowly at both ends and fast between, each place a little off the line as a hand
 * is, one place for about every screen frame. The last place is `to` itself.
 */
export function pointerPath(from: Point, to: Point, size: number, random: Random): Step[] {
  const distance = Math.hypot(to.x - from.x, to.y - from.y);
  if (distance < 2) return [{ x: to.x, y: to.y, waitMs: Math.round(around(40, 20, random)) }];
  const total = travelMs(from, to, size, random);
  const count = clamp(Math.round(total / around(12, 3, random)), 4, 160);
  // Two points the curve is drawn towards, to one side of the straight line.
  const side = (random() < 0.5 ? -1 : 1) * distance * clamp(around(0.12, 0.1, random), 0.02, 0.3);
  const nx = -(to.y - from.y) / distance, ny = (to.x - from.x) / distance;
  const first = { x: from.x + (to.x - from.x) * 0.3 + nx * side, y: from.y + (to.y - from.y) * 0.3 + ny * side };
  const second = { x: from.x + (to.x - from.x) * 0.75 + nx * side * 0.6, y: from.y + (to.y - from.y) * 0.75 + ny * side * 0.6 };
  const steps: Step[] = [];
  let before = 0;
  for (let i = 1; i <= count; i++) {
    const time = i / count;
    // Slow, fast, slow: the place along the curve does not grow evenly with time.
    const t = time * time * time * (time * (time * 6 - 15) + 10);
    const u = 1 - t;
    const shake = i === count ? 0 : Math.min(1.2, distance / 200);
    const x = u * u * u * from.x + 3 * u * u * t * first.x + 3 * u * t * t * second.x + t * t * t * to.x + around(0, shake, random);
    const y = u * u * u * from.y + 3 * u * u * t * first.y + 3 * u * t * t * second.y + t * t * t * to.y + around(0, shake, random);
    const at = total * time;
    steps.push({ x: Math.round(x * 10) / 10, y: Math.round(y * 10) / 10, waitMs: Math.max(1, Math.round(at - before + around(0, 2, random))) });
    before = at;
  }
  steps[steps.length - 1].x = to.x;
  steps[steps.length - 1].y = to.y;
  return steps;
}

/** How long a mouse button stays down in a click, in milliseconds. */
export function pressMs(random: Random): number {
  return Math.round(clamp(around(85, 40, random), 35, 190));
}

/** One key of a typed text: how long after the key before it, and how long it is held. */
export interface KeyTiming { waitMs: number; holdMs: number }

/**
 * The pace of typing `text`: a key every sixth of a second or so, slower after a
 * space or a full stop and at a capital, quicker inside a word, never even.
 */
export function typingPace(text: string, random: Random): KeyTiming[] {
  const pace: KeyTiming[] = [];
  let previous = '';
  for (const letter of text) {
    let wait = around(135, 70, random);
    if (previous === ' ') wait += around(60, 50, random);
    if (/[.,!?;:\n]/.test(previous)) wait += around(220, 140, random);
    if (letter !== letter.toLowerCase()) wait += around(70, 40, random);
    // Now and then a hand stops to think.
    if (random() < 0.03) wait += around(600, 300, random);
    pace.push({ waitMs: Math.round(clamp(wait, 35, 2500)), holdMs: Math.round(clamp(around(75, 35, random), 30, 170)) });
    previous = letter;
  }
  return pace;
}

/** One turn of a mouse wheel: how far, and how long after the one before it. */
export interface WheelStep { delta: number; waitMs: number }

/**
 * A wheel turned to scroll `distance` pixels (down when positive): notches of a
 * hundred pixels, in bursts as a finger turns it, the last one what is left.
 */
export function wheelSteps(distance: number, random: Random): WheelStep[] {
  const direction = distance < 0 ? -1 : 1;
  const steps: WheelStep[] = [];
  let left = Math.abs(Math.round(distance));
  let inBurst = 0;
  while (left > 0) {
    const notch = Math.min(left, 100);
    const pause = inBurst === 0 ? around(260, 160, random) : around(45, 25, random);
    steps.push({ delta: direction * notch, waitMs: Math.round(clamp(pause, 12, 900)) });
    left -= notch;
    inBurst = inBurst >= Math.round(around(4, 2, random)) ? 0 : inBurst + 1;
  }
  return steps;
}

/** What the keyboard sends for one character of a text, on a US keyboard. */
export interface Key { key: string; code: string; keyCode: number; shift: boolean; text: string }

const SHIFTED: Record<string, string> = { '!': '1', '@': '2', '#': '3', '$': '4', '%': '5', '^': '6', '&': '7', '*': '8', '(': '9', ')': '0',
  '_': '-', '+': '=', '{': '[', '}': ']', '|': '\\', ':': ';', '"': '\'', '<': ',', '>': '.', '?': '/', '~': '`' };
const PLAIN: Record<string, [string, number]> = { '-': ['Minus', 189], '=': ['Equal', 187], '[': ['BracketLeft', 219], ']': ['BracketRight', 221], '\\': ['Backslash', 220],
  ';': ['Semicolon', 186], '\'': ['Quote', 222], ',': ['Comma', 188], '.': ['Period', 190], '/': ['Slash', 191], '`': ['Backquote', 192], ' ': ['Space', 32] };

/**
 * The key that types `letter`, or undefined for a character a US keyboard has no key
 * for (it is then put in as text, as an input method would). A line feed is Enter and
 * a tab is Tab.
 */
export function keyFor(letter: string): Key | undefined {
  if (letter === '\n') return { key: 'Enter', code: 'Enter', keyCode: 13, shift: false, text: '\r' };
  if (letter === '\t') return { key: 'Tab', code: 'Tab', keyCode: 9, shift: false, text: '' };
  if (/^[a-z]$/.test(letter)) return { key: letter, code: 'Key' + letter.toUpperCase(), keyCode: letter.toUpperCase().charCodeAt(0), shift: false, text: letter };
  if (/^[A-Z]$/.test(letter)) return { key: letter, code: 'Key' + letter, keyCode: letter.charCodeAt(0), shift: true, text: letter };
  if (/^[0-9]$/.test(letter)) return { key: letter, code: 'Digit' + letter, keyCode: letter.charCodeAt(0), shift: false, text: letter };
  const base = SHIFTED[letter];
  if (base !== undefined) {
    const under = keyFor(base);
    return under && { ...under, key: letter, shift: true, text: letter };
  }
  const plain = PLAIN[letter];
  return plain && { key: letter, code: plain[0], keyCode: plain[1], shift: false, text: letter };
}
