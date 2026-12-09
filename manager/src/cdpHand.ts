// A hand for the scripts that drive a profile through its DevTools route.
//
// Puppeteer, Playwright and the like click by sending the browser three input events
// (the pointer is at the point, the button goes down, the button comes up) in the
// same instant, and type a word key after key with no time between. The events are
// the browser's own, but how they come is a program's: a pointer that jumps to its
// target, a button down for no time at all, keys at an even machine pace, text that
// appears with no key pressed. Pages that judge a visitor (reCAPTCHA's score, the
// bot checks of the large shops and ticket sellers) read exactly that.
//
// On the route a script connects to (cdpPassthrough.ts), the manager reads what the
// script sends and lets everything through as it came except input, which it gives
// a hand's way, as the manager's own click and type commands do (hand.ts):
//
//   the pointer moved to a point    travels there on a bent way, slow at both ends,
//                                   from where it was (one move becomes many)
//   a button down / up              a moment after the pointer arrives; held down for
//                                   as long as a finger holds it
//   a key down / up                 at a person's uneven pace, held for a moment
//   text put in (Input.insertText)  typed, key after key, as a keyboard types it;
//                                   a character a US keyboard has no key for is put
//                                   in alone, as an input method does. Longer texts
//                                   than LONGEST_TYPED go in at once, as a paste does
//
// The script waits for each answer as it always does, and gets it once the hand is
// done; it only takes longer. Moves the manager adds have numbers of their own and
// their answers are not passed on. Whatever else the script sends waits its turn
// behind the input it sent first, so nothing comes out of order. `?hand=0` on the
// route joins the two ends unread, as before.

import { around, keyFor, type Point, pointerPath, pressMs, type Random, typingPace } from './hand.ts';

/** Commands the manager adds are numbered from here; a script's own start at 1. */
const OWN_FROM = 1_000_000_000;
/** Longer texts are put in at once, as a paste is. */
export const LONGEST_TYPED = 200;
const MODIFIERS = new Set(['Shift', 'Control', 'Alt', 'Meta']);
const SHIFT = 8;

const clamp = (value: number, low: number, high: number) => Math.min(high, Math.max(low, value));
const sleep = (ms: number) => new Promise<void>((done) => setTimeout(done, Math.max(0, Math.round(ms))));

// --- WebSocket frames -----------------------------------------------------------------

/**
 * Reads WebSocket frames from a byte stream: whole messages (fragments joined) and
 * control frames as they came.
 */
export class FrameReader {
  private buffer: Buffer = Buffer.alloc(0);
  private parts: Buffer[] = [];
  private first = 0;
  private readonly onMessage: (opcode: number, payload: Buffer) => void;
  private readonly onControl: (raw: Buffer) => void;

  constructor(onMessage: (opcode: number, payload: Buffer) => void, onControl: (raw: Buffer) => void) {
    this.onMessage = onMessage;
    this.onControl = onControl;
  }

  push(chunk: Buffer): void {
    this.buffer = this.buffer.length === 0 ? chunk : Buffer.concat([this.buffer, chunk]);
    for (;;) {
      if (this.buffer.length < 2) return;
      const b0 = this.buffer[0], b1 = this.buffer[1];
      let length = b1 & 0x7f, at = 2;
      if (length === 126) {
        if (this.buffer.length < 4) return;
        length = this.buffer.readUInt16BE(2);
        at = 4;
      } else if (length === 127) {
        if (this.buffer.length < 10) return;
        length = Number(this.buffer.readBigUInt64BE(2));
        at = 10;
      }
      const masked = (b1 & 0x80) !== 0;
      const maskAt = at;
      if (masked) at += 4;
      if (this.buffer.length < at + length) return;
      const raw = this.buffer.subarray(0, at + length);
      let payload = this.buffer.subarray(at, at + length);
      if (masked) {
        payload = Buffer.from(payload);
        for (let i = 0; i < payload.length; i++) payload[i] ^= this.buffer[maskAt + (i & 3)];
      }
      this.buffer = this.buffer.subarray(at + length);
      const opcode = b0 & 0x0f;
      if (opcode >= 8) {
        this.onControl(Buffer.from(raw));
        continue;
      }
      if (opcode !== 0) this.first = opcode;
      this.parts.push(payload);
      if ((b0 & 0x80) !== 0) {
        const whole = this.parts.length === 1 ? this.parts[0] : Buffer.concat(this.parts);
        this.parts = [];
        this.onMessage(this.first, whole);
      }
    }
  }
}

/** One frame holding a whole message; a client's is masked. */
export function frame(opcode: number, payload: Buffer, masked: boolean): Buffer {
  const length = payload.length;
  const head = length < 126 ? 2 : length < 65536 ? 4 : 10;
  const out = Buffer.alloc(head + (masked ? 4 : 0) + length);
  out[0] = 0x80 | opcode;
  out[1] = (masked ? 0x80 : 0) | (length < 126 ? length : length < 65536 ? 126 : 127);
  if (head === 4) out.writeUInt16BE(length, 2);
  if (head === 10) out.writeBigUInt64BE(BigInt(length), 2);
  if (!masked) {
    payload.copy(out, head);
    return out;
  }
  const mask = [Math.random() * 256, Math.random() * 256, Math.random() * 256, Math.random() * 256].map(Math.floor);
  for (let i = 0; i < 4; i++) out[head + i] = mask[i];
  for (let i = 0; i < length; i++) out[head + 4 + i] = payload[i] ^ mask[i & 3];
  return out;
}

// --- The hand -------------------------------------------------------------------------

interface Message { id?: number; sessionId?: string; method?: string; params?: Record<string, unknown> }

/** What the hand knows of one page (one DevTools session). */
interface PageHand {
  pointer?: Point;
  /** When the last input of this page went to the browser. */
  lastAt: number;
  pressedAt: number;
  downAt: Map<string, number>;
  /** A modifier key that is down now, which the next key follows closely. */
  modifierDown: boolean;
}

/**
 * Takes what a script sends, in order, and sends it on to the browser, input a hand's
 * way. `send` writes one message to the browser.
 */
export class Hand {
  private chain: Promise<void> = Promise.resolve();
  private readonly pages = new Map<string, PageHand>();
  private readonly own = new Set<number>();
  private nextId = OWN_FROM;
  private readonly send: (text: string) => void;
  private readonly sendRaw: (raw: Buffer) => void;
  private readonly random: Random;

  constructor(send: (text: string) => void, sendRaw: (raw: Buffer) => void, random: Random = Math.random) {
    this.send = send;
    this.sendRaw = sendRaw;
    this.random = random;
  }

  /** A message of the script's, in its turn. */
  take(text: string): void {
    this.chain = this.chain.then(() => this.handle(text)).catch(() => undefined);
  }

  /** A control frame or a binary message of the script's, as it came, in its turn. */
  takeRaw(raw: Buffer): void {
    this.chain = this.chain.then(() => this.sendRaw(raw)).catch(() => undefined);
  }

  /** Whether an answer of the browser's is to a command the hand added (and is dropped). */
  isOwnAnswer(payload: Buffer): boolean {
    const id = /^\{"id":(\d+)/.exec(payload.subarray(0, 32).toString('latin1'));
    if (id === null) return false;
    const number = Number(id[1]);
    return number >= OWN_FROM && this.own.delete(number);
  }

  private page(sessionId: string | undefined): PageHand {
    const key = sessionId ?? '';
    let page = this.pages.get(key);
    if (page === undefined) {
      page = { lastAt: 0, pressedAt: 0, downAt: new Map(), modifierDown: false };
      this.pages.set(key, page);
    }
    return page;
  }

  private ownCommand(message: Message, method: string, params: Record<string, unknown>): void {
    const id = this.nextId++;
    this.own.add(id);
    this.send(JSON.stringify(message.sessionId === undefined ? { id, method, params } : { id, sessionId: message.sessionId, method, params }));
  }

  /** The script's command with its own number: its answer goes back to the script. */
  private asTheScripts(message: Message, method: string, params: Record<string, unknown>): void {
    const { id, sessionId } = message;
    this.send(JSON.stringify(sessionId === undefined ? { id, method, params } : { id, sessionId, method, params }));
  }

  /** Waits until `ms` have passed since the page's last input. */
  private async since(page: PageHand, ms: number): Promise<void> {
    await sleep(ms - (Date.now() - page.lastAt));
  }

  private async handle(text: string): Promise<void> {
    if (!text.includes('"Input.')) return this.send(text);
    let message: Message;
    try {
      message = JSON.parse(text) as Message;
    } catch {
      return this.send(text);
    }
    if (typeof message.id !== 'number' || message.params === undefined) return this.send(text);
    switch (message.method) {
      case 'Input.dispatchMouseEvent': return this.mouse(message, text);
      case 'Input.dispatchKeyEvent': return this.key(message, text);
      case 'Input.insertText': return this.insert(message, text);
      default: return this.send(text);
    }
  }

  /** The pointer's way to `to`, as moves of the hand's own; the last one is left to the caller. */
  private async travel(message: Message, page: PageHand, to: Point, params: Record<string, unknown>): Promise<void> {
    const from = page.pointer ?? this.startNear(to);
    const steps = pointerPath(from, to, 24, this.random);
    for (let i = 0; i < steps.length - 1; i++) {
      await sleep(steps[i].waitMs);
      this.ownCommand(message, 'Input.dispatchMouseEvent', { ...params, type: 'mouseMoved', x: steps[i].x, y: steps[i].y });
    }
    await sleep(steps[steps.length - 1].waitMs);
    page.pointer = to;
  }

  /** Where a pointer the hand has not seen yet comes from: somewhere a little way off. */
  private startNear(to: Point): Point {
    const angle = this.random() * 2 * Math.PI;
    const distance = clamp(around(320, 160, this.random), 80, 700);
    return { x: Math.max(0, Math.round(to.x + Math.cos(angle) * distance)), y: Math.max(0, Math.round(to.y + Math.sin(angle) * distance)) };
  }

  private async mouse(message: Message, text: string): Promise<void> {
    const params = message.params!;
    const page = this.page(message.sessionId);
    const to = { x: Number(params.x), y: Number(params.y) };
    if (!Number.isFinite(to.x) || !Number.isFinite(to.y)) return this.send(text);
    const away = page.pointer === undefined || Math.hypot(page.pointer.x - to.x, page.pointer.y - to.y) >= 2;
    const moveOf = (button: unknown, buttons: number) => ({
      button: button ?? 'none', buttons, modifiers: params.modifiers ?? 0, pointerType: params.pointerType ?? 'mouse',
    });
    switch (params.type) {
      case 'mouseMoved':
        await this.travel(message, page, to, params);
        break;
      case 'mousePressed':
        if (away) await this.travel(message, page, to, moveOf('none', 0));
        await this.since(page, around(80, 40, this.random) + 25);
        break;
      case 'mouseReleased': {
        if (away) await this.travel(message, page, to, moveOf(params.button, params.button === 'right' ? 2 : params.button === 'middle' ? 4 : 1));
        await sleep(pressMs(this.random) - (Date.now() - page.pressedAt));
        break;
      }
      case 'mouseWheel':
        await this.since(page, around(55, 30, this.random) + 10);
        break;
      default:
        break;
    }
    this.send(text);
    page.pointer = to;
    page.lastAt = Date.now();
    if (params.type === 'mousePressed') page.pressedAt = page.lastAt;
  }

  private async key(message: Message, text: string): Promise<void> {
    const params = message.params!;
    const page = this.page(message.sessionId);
    const name = String(params.code ?? params.key ?? '');
    if (params.type === 'keyDown' || params.type === 'rawKeyDown') {
      const gap = page.modifierDown ? around(45, 25, this.random) + 15 : clamp(around(135, 70, this.random), 35, 600);
      await this.since(page, gap);
      this.send(text);
      page.downAt.set(name, Date.now());
      page.modifierDown = MODIFIERS.has(String(params.key));
    } else if (params.type === 'keyUp') {
      const hold = clamp(around(75, 35, this.random), 30, 170);
      await sleep(hold - (Date.now() - (page.downAt.get(name) ?? 0)));
      this.send(text);
      page.downAt.delete(name);
      if (MODIFIERS.has(String(params.key))) page.modifierDown = false;
    } else {
      this.send(text);
    }
    page.lastAt = Date.now();
  }

  private async insert(message: Message, text: string): Promise<void> {
    const params = message.params!;
    const typed = params.text;
    if (typeof typed !== 'string' || typed === '' || [...typed].length > LONGEST_TYPED) return this.send(text);
    const page = this.page(message.sessionId);
    const letters = [...typed];
    const pace = typingPace(typed, this.random);
    for (let i = 0; i < letters.length; i++) {
      const last = i === letters.length - 1;
      if (i === 0) await this.since(page, pace[0].waitMs);
      else await sleep(pace[i].waitMs);
      // A line feed or a tab put in as text stays text: as a key, Enter would send a
      // form and Tab would leave the field.
      const key = letters[i] === '\n' || letters[i] === '\t' ? undefined : keyFor(letters[i]);
      if (key === undefined) {
        if (last) this.asTheScripts(message, 'Input.insertText', { text: letters[i] });
        else this.ownCommand(message, 'Input.insertText', { text: letters[i] });
        continue;
      }
      const modifiers = key.shift ? SHIFT : 0;
      if (key.shift) {
        this.ownCommand(message, 'Input.dispatchKeyEvent', { type: 'rawKeyDown', key: 'Shift', code: 'ShiftLeft', windowsVirtualKeyCode: 16, modifiers: SHIFT });
        await sleep(around(45, 25, this.random) + 15);
      }
      const common = { key: key.key, code: key.code, windowsVirtualKeyCode: key.keyCode, nativeVirtualKeyCode: key.keyCode, modifiers };
      this.ownCommand(message, 'Input.dispatchKeyEvent', { type: 'keyDown', ...common, text: key.text, unmodifiedText: key.text });
      await sleep(pace[i].holdMs);
      const up = { type: 'keyUp', ...common };
      if (last && !key.shift) this.asTheScripts(message, 'Input.dispatchKeyEvent', up);
      else this.ownCommand(message, 'Input.dispatchKeyEvent', up);
      if (key.shift) {
        await sleep(around(30, 15, this.random) + 10);
        const shiftUp = { type: 'keyUp', key: 'Shift', code: 'ShiftLeft', windowsVirtualKeyCode: 16, modifiers: 0 };
        if (last) this.asTheScripts(message, 'Input.dispatchKeyEvent', shiftUp);
        else this.ownCommand(message, 'Input.dispatchKeyEvent', shiftUp);
      }
    }
    page.lastAt = Date.now();
  }
}
