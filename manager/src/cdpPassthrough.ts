// A running profile's DevTools protocol, reached through the manager.
//
//   ws://127.0.0.1:5310/api/profiles/:id/cdp        the browser's own endpoint
//   GET  /api/profiles/:id/cdp/json/version         /json/list, /json/protocol: the browser's answers,
//                                                   with its addresses written as addresses of this route
//   ws://.../api/profiles/:id/cdp/devtools/page/<tab>   one tab's endpoint, as those answers name it
//
// A browser listens on a port it picks at each start, with a path that changes too, so
// a script has to ask for `debuggerUrl` after every start. This address is the same
// for as long as the profile exists: a script needs the profile's id and nothing else.
// With ?start=1 a stopped profile is started first.
//
// The opening request is sent on to the browser and the two connections are joined,
// so a library speaks to the browser itself and what a page can tell is what it can
// tell of `debuggerUrl`. Only the script's input is read, and given a hand's way
// (cdpHand.ts): the pointer travels, keys come at a person's pace. With ?hand=0 the two
// connections are joined unread.

import type { IncomingMessage } from 'node:http';
import { connect } from 'node:net';
import type { Duplex } from 'node:stream';
import { FrameReader, frame, Hand } from './cdpHand.ts';

export const CDP_ROUTE = /^\/api\/profiles\/([^/]+)\/cdp(\/.*)?$/;

/** The browser's own listings a script may ask for. */
const LISTING = /^\/json(?:\/(?:version|list|protocol))?$/;
/** The endpoints those listings name. */
const ENDPOINT = /^\/devtools\/(?:browser|page)\/[0-9A-Fa-f-]{8,64}$/;

export class CdpError extends Error {
  readonly status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

/** The path after /cdp, without the slash a library may put at its end. */
function restOf(rest: string | undefined): string {
  return (rest ?? '').replace(/\/+$/, '');
}

async function ask(debuggerUrl: string, path: string): Promise<string> {
  try {
    const response = await fetch(debuggerUrl + path, { signal: AbortSignal.timeout(5000) });
    if (!response.ok) throw new Error(`it answered ${response.status}`);
    return await response.text();
  } catch (error) {
    throw new CdpError(502, `The profile's browser does not answer: ${(error as Error).message}`);
  }
}

/**
 * One of the browser's listings, with every address of the browser in it written as
 * an address of this route, so that what a library connects to next is the manager.
 * `host` is how the script addressed the manager.
 */
export async function listing(debuggerUrl: string, rest: string | undefined, host: string, id: string): Promise<string> {
  const path = restOf(rest) === '' ? '/json/version' : restOf(rest);
  if (!LISTING.test(path)) throw new CdpError(404, `nothing at /cdp${path}; there is /cdp/json/version, /cdp/json/list and /cdp/json/protocol`);
  const text = await ask(debuggerUrl, path);
  return text.split(`${new URL(debuggerUrl).host}/`).join(`${host}/api/profiles/${id}/cdp/`);
}

/** Where in the browser a connection to /cdp<rest> goes. */
async function endpointOf(debuggerUrl: string, rest: string | undefined): Promise<string> {
  const path = restOf(rest);
  if (ENDPOINT.test(path)) return path;
  if (path !== '') throw new CdpError(404, `nothing to connect to at /cdp${path}`);
  const version = JSON.parse(await ask(debuggerUrl, '/json/version')) as { webSocketDebuggerUrl?: string };
  if (!version.webSocketDebuggerUrl) throw new CdpError(502, "The profile's browser names no endpoint");
  return new URL(version.webSocketDebuggerUrl).pathname;
}

/** Answers a connection that will not be joined, as HTTP, and ends it. */
export function refuse(socket: Duplex, status: number, message: string): void {
  if (socket.destroyed) return;
  const body = JSON.stringify({ error: message });
  socket.end(
      `HTTP/1.1 ${status} Refused\r\nContent-Type: application/json; charset=utf-8\r\n` +
      `Content-Length: ${Buffer.byteLength(body)}\r\nConnection: close\r\n\r\n${body}`);
}

/**
 * Joins a script's connection to the browser at `debuggerUrl`. The opening request
 * goes on as it came, but for two lines: Host names the browser, and Origin is left
 * out (the caller has checked it; the browser refuses any it was not started with).
 */
export async function join(request: IncomingMessage, socket: Duplex, head: Buffer, debuggerUrl: string, rest: string | undefined, hand = true): Promise<void> {
  const path = await endpointOf(debuggerUrl, rest);
  const browser = new URL(debuggerUrl);
  const lines = [`GET ${path} HTTP/1.1`, `Host: ${browser.host}`];
  for (let i = 0; i + 1 < request.rawHeaders.length; i += 2) {
    const name = request.rawHeaders[i];
    if (/^(host|origin)$/i.test(name)) continue;
    // The hand reads the script's messages, so they must not come compressed.
    if (hand && /^sec-websocket-extensions$/i.test(name)) continue;
    lines.push(`${name}: ${request.rawHeaders[i + 1]}`);
  }
  const upstream = connect(Number(browser.port), browser.hostname);
  let refused = false;
  const end = () => {
    upstream.destroy();
    // A refusal ends the script's connection by itself, once its answer is sent.
    if (!refused) socket.destroy();
  };
  upstream.once('error', () => {
    if (!joined) {
      refused = true;
      refuse(socket, 502, "The profile's browser does not answer");
    }
    end();
  });
  socket.once('error', end);
  upstream.once('close', end);
  socket.once('close', end);
  let joined = false;
  upstream.once('connect', () => {
    joined = true;
    upstream.setNoDelay(true);
    upstream.write(`${lines.join('\r\n')}\r\n\r\n`);
    if (!hand) {
      if (head.length > 0) upstream.write(head);
      upstream.pipe(socket);
      socket.pipe(upstream);
      return;
    }
    handed(socket, upstream, head);
  });
}

/**
 * The joined connections with a hand between them: the script's messages go through
 * the hand, the browser's come back but for the answers to the hand's own commands.
 * Until the browser has answered the opening request its bytes pass as they are.
 */
function handed(socket: Duplex, upstream: ReturnType<typeof connect>, head: Buffer): void {
  const hand = new Hand((text) => upstream.write(frame(1, Buffer.from(text), true)), (raw) => upstream.write(raw));
  const fromScript = new FrameReader(
      (opcode, payload) => opcode === 1 ? hand.take(payload.toString('utf8')) : hand.takeRaw(frame(opcode, payload, true)),
      (raw) => hand.takeRaw(raw));
  const fromBrowser = new FrameReader(
      (opcode, payload) => { if (opcode !== 1 || !hand.isOwnAnswer(payload)) socket.write(frame(opcode, payload, false)); },
      (raw) => socket.write(raw));
  let opening: Buffer | undefined = Buffer.alloc(0);
  upstream.on('data', (chunk: Buffer) => {
    if (opening === undefined) return fromBrowser.push(chunk);
    opening = Buffer.concat([opening, chunk]);
    const end = opening.indexOf('\r\n\r\n');
    if (end < 0) return;
    socket.write(opening.subarray(0, end + 4));
    const after = opening.subarray(end + 4);
    opening = undefined;
    if (after.length > 0) fromBrowser.push(after);
  });
  if (head.length > 0) fromScript.push(head);
  socket.on('data', (chunk: Buffer) => fromScript.push(chunk));
}
