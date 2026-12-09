// The local HTTP API and the web UI it serves.
//
//   GET    /api/health
//   GET    /api/update                   is there a newer release? (asks GitHub)
//   GET    /api/update/status            what is known, and how far a download is (asks nobody)
//   POST   /api/update/download          fetch the newer release and make it ready
//   POST   /api/update/apply             put it in and start again (no profile may be running)
//   GET    /api/settings                 PUT /api/settings
//   GET    /api/profiles                 POST /api/profiles
//   GET    /api/profiles/:id             PATCH /api/profiles/:id      DELETE /api/profiles/:id
//   POST   /api/profiles/:id/regenerate  new identity, same name/proxy/browser data
//   POST   /api/profiles/:id/duplicate   a new profile with the same settings and an identity of its own
//   POST   /api/profiles/bulk            many at once (bulk.ts): {count, name, common, proxies, ...}
//   GET    /api/profiles/:id/status
//   POST   /api/profiles/:id/start       POST /api/profiles/:id/stop
//   GET    /api/profiles/:id/transport   the TLS and HTTP/2 shape its browser makes, beside what it claims to be
//   GET    /api/presets                  ready-made setups; POST /api/profiles {preset: "<id>"} uses one
//
// A profile's state has one shape in every reply: `state` ("running" or "stopped") and
// `status` (the details: pid, debuggerUrl, proxyExit, ...). A profile carries both
// beside its own fields; the status, start and stop replies carry both too, and keep
// the details at the top level as well, where they have always been. Where a proxy
// comes out (`proxyExit`, or `lastProxyExit` on a stopped profile) is at the top level
// of every one of them, a profile in the list included.
//   GET    /api/fingerprints             POST /api/fingerprints       a fingerprint read from a real device
//   GET    /api/fingerprints/:id         DELETE /api/fingerprints/:id
//   GET    /collect                      the page that reads a device's fingerprint
//   GET    /                             the web UI
//
// Driving a running profile's browser (browserControl.ts):
//   GET    /api/profiles/:id/tabs                      POST /api/profiles/:id/tabs  {url}
//   DELETE /api/profiles/:id/tabs/:tab
//   POST   /api/profiles/:id/tabs/:tab/navigate  {url}
//   POST   /api/profiles/:id/tabs/:tab/evaluate  {expression}
//   GET    /api/profiles/:id/tabs/:tab/text
//   POST   /api/profiles/:id/tabs/:tab/click     {selector} or {x, y}: the pointer travels there and clicks, as a hand does
//   POST   /api/profiles/:id/tabs/:tab/type      {text, selector?}: typed key by key; a selector is clicked first
//   POST   /api/profiles/:id/tabs/:tab/scroll    {y}: the wheel turned by that many pixels, down when positive
//   GET    /api/profiles/:id/tabs/:tab/screenshot      a PNG; ?full=1 for the whole page
//   GET    /api/profiles/:id/cookies                   PUT /api/profiles/:id/cookies  [cookie, ...]
//   GET    /api/profiles/:id/export                    the profile in one file (.proteus): settings and browser data
//   POST   /api/profiles/import                        such a file as the body (application/x-proteus-profile): a new profile
//   GET    /api/profiles/:id/reads                     the fingerprinting interfaces each site read (fingerprintReads.ts)
//   DELETE /api/profiles/:id/reads                     forgets them
//   GET    /api/chrome/profiles                        the profiles of the user's own Google Chrome
//   POST   /api/profiles/:id/from-chrome               {chromeProfile, cookies, history, bookmarks}: brought from it (realChrome.ts)
//
// Its DevTools protocol, for Puppeteer and Playwright, at an address that stays (cdpPassthrough.ts):
//   WS     /api/profiles/:id/cdp                       the browser's endpoint; ?start=1 starts a stopped profile
//   GET    /api/profiles/:id/cdp/json/version          and /json/list, /json/protocol
//
//   POST   /api/proxy/check              {proxy} or {profileId}: where that proxy comes out, or why it fails
//   GET    /api                          this list, as JSON
//   POST   /mcp                          the same abilities as Model Context Protocol tools (mcp.ts)

import { randomUUID } from 'node:crypto';
import { mkdir, readFile, rename, rm, writeFile } from 'node:fs/promises';
import { createServer, type IncomingMessage, type Server, type ServerResponse } from 'node:http';
import { join } from 'node:path';
import type { Duplex } from 'node:stream';

import * as browser from './browserControl.ts';
import { type BulkRequest, createProfiles } from './bulk.ts';
import { aiPrompt, findSkill } from './aiPrompt.ts';
import * as cdp from './cdpPassthrough.ts';
import { describeCollected } from './collected.ts';
import { generateIdentity } from './fingerprint.ts';
import { entryStateOf, LaunchError, type Launcher, PENDING_COOKIES, stateOf } from './launcher.ts';
import { listPresets } from './presets.ts';
import { handleMcp } from './mcp.ts';
import { type Profile, validateProxy, ValidationError } from './profile.ts';
import { toProfileInput } from './profileInput.ts';
import { ArchiveError, readProfileArchive, writeProfileArchive } from './profileArchive.ts';
import { clearFingerprintReads, readFingerprintReads } from './fingerprintReads.ts';
import { checkProxy } from './proxyExit.ts';
import { chromeUserDataDir, copyFromChrome, listChromeProfiles, RealChromeError } from './realChrome.ts';
import { NotFoundError, type Store, type StoredFingerprint } from './store.ts';
import { Updater } from './updater.ts';

class HttpError extends Error {
  readonly status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

/** Large enough for a profile's cookies or a long script. */
const MAX_BODY_BYTES = 4 * 1024 * 1024;

/** What the API offers, for GET /api. */
const ROUTES = [
  'GET /api/health', 'POST /api/open', 'GET /api/update', 'GET /api/update/status', 'POST /api/update/download', 'POST /api/update/apply', 'GET /api/settings', 'PUT /api/settings', 'GET /api/ai-prompt', 'POST /api/proxy/check', 'GET /api/presets',
  'GET /api/profiles', 'POST /api/profiles', 'GET /api/profiles/:id', 'PATCH /api/profiles/:id', 'DELETE /api/profiles/:id',
  'GET /api/profiles/:id/status', 'POST /api/profiles/:id/start', 'POST /api/profiles/:id/stop', 'GET /api/profiles/:id/transport', 'POST /api/profiles/:id/regenerate', 'POST /api/profiles/:id/duplicate', 'POST /api/profiles/bulk',
  'GET /api/profiles/:id/tabs', 'POST /api/profiles/:id/tabs', 'DELETE /api/profiles/:id/tabs/:tab',
  'POST /api/profiles/:id/tabs/:tab/navigate', 'POST /api/profiles/:id/tabs/:tab/evaluate',
  'GET /api/profiles/:id/tabs/:tab/text', 'GET /api/profiles/:id/tabs/:tab/screenshot',
  'POST /api/profiles/:id/tabs/:tab/click', 'POST /api/profiles/:id/tabs/:tab/type', 'POST /api/profiles/:id/tabs/:tab/scroll',
  'GET /api/profiles/:id/cookies', 'PUT /api/profiles/:id/cookies', 'GET /api/chrome/profiles', 'POST /api/profiles/:id/from-chrome',
  'GET /api/profiles/:id/export', 'POST /api/profiles/import', 'GET /api/profiles/:id/reads', 'DELETE /api/profiles/:id/reads',
  'WS /api/profiles/:id/cdp', 'GET /api/profiles/:id/cdp/json/version', 'GET /api/profiles/:id/cdp/json/list',
  'GET /api/fingerprints', 'POST /api/fingerprints', 'GET /api/fingerprints/:id', 'DELETE /api/fingerprints/:id',
  'POST /mcp',
];

/** A stored fingerprint as lists show it: what device it is, not every value read. */
function fingerprintSummary(stored: StoredFingerprint) {
  return {
    id: stored.id,
    addedAt: stored.addedAt,
    label: stored.collected.label,
    ...describeCollected(stored.collected),
    fonts: stored.collected.fonts.length,
    voices: stored.collected.voices.length,
  };
}

async function readJsonBody(request: IncomingMessage): Promise<unknown> {
  // Requiring a JSON content type means a web page cannot send this request with a
  // plain HTML form, and any cross-origin script attempt needs a CORS preflight
  // that this server never approves.
  const contentType = (request.headers['content-type'] ?? '').split(';')[0].trim().toLowerCase();
  if (contentType !== 'application/json') {
    throw new HttpError(415, 'Content-Type must be application/json');
  }
  const chunks: Buffer[] = [];
  let size = 0;
  for await (const chunk of request) {
    size += (chunk as Buffer).length;
    if (size > MAX_BODY_BYTES) throw new HttpError(413, 'request body too large');
    chunks.push(chunk as Buffer);
  }
  if (size === 0) return {};
  try {
    return JSON.parse(Buffer.concat(chunks).toString('utf8'));
  } catch {
    throw new HttpError(400, 'request body is not valid JSON');
  }
}

function sendJson(response: ServerResponse, status: number, value: unknown): void {
  const body = JSON.stringify(value);
  response.writeHead(status, {
    'Content-Type': 'application/json; charset=utf-8',
    'Content-Length': Buffer.byteLength(body),
    'Cache-Control': 'no-store',
  });
  response.end(body);
}

export interface ServerOptions {
  store: Store;
  launcher: Launcher;
  /** Directory holding index.html for the web UI. */
  uiDir: string;
  /** Fetches and puts in newer releases; made from `uiDir` when not given. */
  updater?: Updater;
  /** Ends the manager, for an update to take its place. Without it nothing is put in. */
  quit?: () => void;
  /**
   * Opens an address in the user's own browser. The manager's window is drawn by the
   * kernel, and a link it opened itself became a browser window of the kernel's, with
   * tabs and an address bar and no profile: a page from the web goes to the user's
   * browser instead. Without it the route answers 409.
   */
  openExternal?: (url: string) => void;
}

/** An address the manager's window may hand to the user's browser: a web page, nothing else. */
export function externalAddress(raw: unknown): string {
  if (typeof raw !== 'string') throw new HttpError(400, 'url must be a string');
  let url: URL;
  try { url = new URL(raw); } catch { throw new HttpError(400, `"${raw}" is not an address`); }
  if (url.protocol !== 'https:' && url.protocol !== 'http:') throw new HttpError(400, 'only web pages (http and https) are opened');
  return url.href;
}

export function createApiServer({ store, launcher, uiDir, updater: given, quit, openExternal }: ServerOptions): Server {
  const updater = given ?? new Updater({ managerDir: join(uiDir, '..'), dataDir: store.dataDir });
  /**
   * The API has no login, so it must only ever answer the local user. Binding to
   * 127.0.0.1 keeps other machines out; these checks keep other web pages out:
   *  - Host must be a loopback name (defeats DNS rebinding), and
   *  - a request carrying an Origin must come from this server's own pages.
   */
  function checkLocalRequest(request: IncomingMessage): void {
    const host = request.headers.host ?? '';
    if (!/^(127\.0\.0\.1|localhost|\[::1\])(:\d+)?$/i.test(host)) {
      throw new HttpError(403, 'requests must be addressed to localhost');
    }
    const origin = request.headers.origin;
    if (origin !== undefined && origin !== `http://${host}`) {
      throw new HttpError(403, 'cross-origin requests are not allowed');
    }
  }

  /** A profile as every reply shows it: its fields, `state` and `status`. */
  async function described(profile: Profile) {
    return { ...profile, ...entryStateOf(await launcher.statusOf(profile)) };
  }

  async function withStatus(id: string) {
    return described(await store.getProfile(id));
  }

  /** The reply of the status, start and stop routes: the details, and the one shape around them. */
  async function statusReply(id: string) {
    const status = await launcher.statusOf(await store.getProfile(id));
    return { ...status, ...stateOf(status) };
  }

  /** Where a profile's browser listens; with `start`, a stopped profile is started first. */
  async function browserOf(id: string, start: boolean): Promise<string> {
    const profile = await store.getProfile(id);
    if (start && !launcher.isRunning(id)) await launcher.start(profile);
    const status = launcher.status(id);
    if (status.state !== 'running' || !status.debuggerUrl) throw new HttpError(409, 'start the profile first, or add ?start=1');
    return status.debuggerUrl;
  }

  /** A script connecting to a profile's DevTools protocol (cdpPassthrough.ts). */
  async function upgrade(request: IncomingMessage, socket: Duplex, head: Buffer): Promise<void> {
    // A web page may open a WebSocket to any address, so the same checks stand here.
    checkLocalRequest(request);
    const url = new URL(request.url ?? '/', 'http://localhost');
    const route = cdp.CDP_ROUTE.exec(url.pathname);
    if (!route || (request.headers.upgrade ?? '').toLowerCase() !== 'websocket') throw new HttpError(404, `nothing to connect to at ${url.pathname}`);
    await cdp.join(request, socket, head, await browserOf(route[1], url.searchParams.get('start') === '1'), route[2],
        url.searchParams.get('hand') !== '0');
  }

  async function route(request: IncomingMessage, response: ServerResponse): Promise<void> {
    checkLocalRequest(request);
    const method = request.method ?? 'GET';
    const path = new URL(request.url ?? '/', 'http://localhost').pathname;

    if (method === 'GET' && (path === '/' || path === '/index.html')) {
      const html = await readFile(join(uiDir, 'index.html'));
      response.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store' });
      response.end(html);
      return;
    }
    if (method === 'GET' && path === '/api') {
      return sendJson(response, 200, { name: 'proteus-manager', routes: ROUTES, mcp: '/mcp' });
    }
    if (path === '/mcp') {
      if (method !== 'POST') throw new HttpError(405, 'the MCP endpoint takes POST requests');
      const reply = await handleMcp(await readJsonBody(request), { store, launcher });
      if (reply === undefined) {
        response.writeHead(202).end();
        return;
      }
      return sendJson(response, 200, reply);
    }
    if (method === 'GET' && path === '/api/health') {
      return sendJson(response, 200, { ok: true, name: 'proteus-manager', version: updater.current });
    }
    if (method === 'POST' && path === '/api/open') {
      const body = (await readJsonBody(request)) as Record<string, unknown> | null;
      const url = externalAddress(body?.url);
      if (openExternal === undefined) throw new HttpError(409, 'This manager cannot open a browser from here.');
      openExternal(url);
      return sendJson(response, 200, { opened: url });
    }
    // This one contacts GitHub; the status below does not.
    if (method === 'GET' && path === '/api/update') return sendJson(response, 200, await updater.check());
    if (method === 'GET' && path === '/api/update/status') return sendJson(response, 200, updater.status());
    if (method === 'POST' && path === '/api/update/download') {
      await readJsonBody(request);
      try {
        return sendJson(response, 202, await updater.prepare());
      } catch (error) {
        throw new HttpError(409, (error as Error).message);
      }
    }
    if (method === 'POST' && path === '/api/update/apply') {
      const body = (await readJsonBody(request)) as Record<string, unknown> | null;
      // Putting the new version in ends every browser of this one: that is the user's
      // work, so it is done only when asked for ({"force": true}, the window's button):
      // the running profiles are then stopped as Stop stops them, their data kept.
      const running = launcher.runningCount();
      if (running > 0 && body?.force !== true) {
        throw new HttpError(409, `${running} profile(s) are running. Stop them, or update with {"force": true} to stop them first.`);
      }
      if (quit === undefined) throw new HttpError(409, 'This manager cannot be restarted from here.');
      let message: string;
      try {
        message = await updater.apply();
      } catch (error) {
        throw new HttpError(409, (error as Error).message);
      }
      if (running > 0) {
        await launcher.stopAll();
        message += ` ${running} running profile(s) were closed first.`;
      }
      sendJson(response, 200, { message });
      // After the answer is on its way.
      setTimeout(quit, 300);
      return;
    }
    if (method === 'GET' && path === '/api/chrome/profiles') {
      // The profiles of the user's own Google Chrome, to bring cookies, history and bookmarks from.
      return sendJson(response, 200, { found: chromeUserDataDir() !== undefined, profiles: await listChromeProfiles() });
    }
    const exported = /^\/api\/profiles\/([^/]+)\/export$/.exec(path);
    if (exported && method === 'GET') {
      const profile = await store.getProfile(exported[1]);
      // Its running browser changes and locks these files.
      if (launcher.isRunning(profile.id)) throw new HttpError(409, 'Stop the profile first, then export it.');
      const fileName = (profile.name.replace(/[^A-Za-z0-9_. -]+/g, '_').trim() || 'profile') + '.proteus';
      response.writeHead(200, {
        'Content-Type': 'application/gzip', 'Cache-Control': 'no-store',
        'Content-Disposition': `attachment; filename="${fileName}"`,
      });
      await writeProfileArchive(store.profileDir(profile.id), response, JSON.stringify(profile, null, 2));
      return;
    }
    const reads = /^\/api\/profiles\/([^/]+)\/reads$/.exec(path);
    if (reads && (method === 'GET' || method === 'DELETE')) {
      const profile = await store.getProfile(reads[1]);
      if (method === 'DELETE') {
        await clearFingerprintReads(store.profileDir(profile.id));
        return sendJson(response, 200, { cleared: true });
      }
      return sendJson(response, 200, { sites: await readFingerprintReads(store.profileDir(profile.id)) });
    }
    if (path === '/api/profiles/import' && method === 'POST') {
      // A type no form can send, as for JSON: a web page would need a preflight.
      const contentType = (request.headers['content-type'] ?? '').split(';')[0].trim().toLowerCase();
      if (contentType !== 'application/x-proteus-profile') throw new HttpError(415, 'Content-Type must be application/x-proteus-profile');
      // Unpacked apart first, so that a bad file leaves nothing behind.
      const staging = join(store.dataDir, `import-${randomUUID()}`);
      await mkdir(staging, { recursive: true });
      try {
        const stored = await readProfileArchive(request, staging);
        const profile = await store.createProfile(toProfileInput(stored));
        const into = store.profileDir(profile.id);
        for (const name of ['browser', PENDING_COOKIES]) {
          await rename(join(staging, name), join(into, name)).catch((error: NodeJS.ErrnoException) => {
            if (error.code !== 'ENOENT') throw error;
          });
        }
        return sendJson(response, 201, await described(profile));
      } finally {
        await rm(staging, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 });
      }
    }
    const fromChrome = /^\/api\/profiles\/([^/]+)\/from-chrome$/.exec(path);
    if (fromChrome && method === 'POST') {
      const id = fromChrome[1];
      await store.getProfile(id);
      // History and bookmarks are written into the profile's browser folder, which its
      // running browser holds.
      if (launcher.isRunning(id)) throw new HttpError(409, 'Stop the profile first, then bring what you chose from Chrome.');
      const body = ((await readJsonBody(request)) ?? {}) as Record<string, unknown>;
      const choice = { cookies: body.cookies !== false, history: body.history !== false, bookmarks: body.bookmarks !== false };
      const result = await copyFromChrome(typeof body.chromeProfile === 'string' ? body.chromeProfile : 'Default',
          join(store.profileDir(id), 'browser'), choice);
      // The cookies wait for the profile's next start, when its browser takes them in.
      if (result.cookies.length > 0) await writeFile(join(store.profileDir(id), PENDING_COOKIES), JSON.stringify(result.cookies));
      return sendJson(response, 200, { cookies: result.cookies.length, history: result.history, bookmarks: result.bookmarks });
    }
    if (path === '/api/profiles/bulk' && method === 'POST') {
      const made = await createProfiles(store, (await readJsonBody(request)) as BulkRequest);
      return sendJson(response, 201, await Promise.all(made.map(described)));
    }
    if (method === 'GET' && path === '/api/presets') return sendJson(response, 200, listPresets());
    if (path === '/api/proxy/check' && method === 'POST') {
      // Either a proxy to try, or the id of a profile whose proxy to try.
      const body = (await readJsonBody(request)) as Record<string, unknown> | null;
      const proxy = typeof body?.profileId === 'string' ? (await store.getProfile(body.profileId)).proxy : body?.proxy;
      if (proxy === null || proxy === undefined) throw new ValidationError('there is no proxy to check');
      validateProxy(proxy);
      try {
        const check = await checkProxy(proxy, (await store.getSettings()).exitLookupUrl);
        // Remembered, so the profiles using this proxy can show where it comes out.
        // The timing and the reputation belong to the check, not to the stored exit.
        const { ms: _ms, reputation: _reputation, ...exit } = check;
        await launcher.noteExit(proxy, exit);
        return sendJson(response, 200, check);
      } catch (error) {
        // The proxy's own failure is a result of the check, not a fault of the request.
        return sendJson(response, 200, { error: (error as Error).message });
      }
    }
    // A prompt for an AI assistant: where the skill is, what Proteus gives automation.
    if (path === '/api/ai-prompt' && method === 'GET') {
      const settings = await store.getSettings();
      return sendJson(response, 200, aiPrompt(`http://${request.headers.host ?? '127.0.0.1:5310'}`, await findSkill(join(uiDir, '..')), settings.kernelPath));
    }
    if (path === '/api/settings') {
      if (method === 'GET') return sendJson(response, 200, await store.getSettings());
      if (method === 'PUT') {
        const body = await readJsonBody(request);
        if (typeof body !== 'object' || body === null) throw new ValidationError('settings must be an object');
        return sendJson(response, 200, await store.updateSettings(body));
      }
    }
    if (path === '/api/profiles') {
      if (method === 'GET') {
        const profiles = await store.listProfiles();
        return sendJson(response, 200, await Promise.all(profiles.map(described)));
      }
      if (method === 'POST') {
        const body = await readJsonBody(request);
        // "fingerprintId" names a stored device fingerprint to take the identity from.
        // "preset" names a ready-made setup (GET /api/presets) to take it from instead.
        const { fingerprintId, preset } = (body ?? {}) as Record<string, unknown>;
        if (fingerprintId !== undefined && typeof fingerprintId !== 'string') {
          throw new ValidationError('fingerprintId must be a string');
        }
        if (preset !== undefined && typeof preset !== 'string') throw new ValidationError('preset must be a string');
        return sendJson(response, 201, await described(await store.createProfile(toProfileInput(body), fingerprintId, preset)));
      }
    }

    if (method === 'GET' && path === '/collect') {
      const html = await readFile(join(uiDir, 'collect.html'));
      response.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store' });
      response.end(html);
      return;
    }
    if (path === '/api/fingerprints') {
      if (method === 'GET') {
        return sendJson(response, 200, (await store.listFingerprints()).map(fingerprintSummary));
      }
      if (method === 'POST') {
        return sendJson(response, 201, fingerprintSummary(await store.addFingerprint(await readJsonBody(request))));
      }
    }
    const fingerprint = /^\/api\/fingerprints\/([^/]+)$/.exec(path);
    if (fingerprint) {
      if (method === 'GET') return sendJson(response, 200, await store.getFingerprint(fingerprint[1]));
      if (method === 'DELETE') {
        await store.deleteFingerprint(fingerprint[1]);
        response.writeHead(204).end();
        return;
      }
      throw new HttpError(405, `${method} is not supported on ${path}`);
    }

    const protocol = cdp.CDP_ROUTE.exec(path);
    if (protocol) {
      if (method !== 'GET') throw new HttpError(405, `${method} is not supported on ${path}`);
      const start = new URL(request.url ?? '/', 'http://localhost').searchParams.get('start') === '1';
      const body = await cdp.listing(await browserOf(protocol[1], start), protocol[2], request.headers.host as string, protocol[1]);
      response.writeHead(200, { 'Content-Type': 'application/json; charset=utf-8', 'Content-Length': Buffer.byteLength(body), 'Cache-Control': 'no-store' });
      response.end(body);
      return;
    }

    // A running profile's browser.
    const control = /^\/api\/profiles\/([^/]+)\/(tabs|cookies)(?:\/([^/]+)(?:\/(navigate|evaluate|text|screenshot|click|type|scroll))?)?$/.exec(path);
    if (control) {
      const [, id, what, tab, action] = control;
      await store.getProfile(id);
      const status = launcher.status(id);
      if (status.state !== 'running' || !status.debuggerUrl) throw new HttpError(409, 'start the profile first');
      const address = status.debuggerUrl;
      const field = async (name: string) => ((await readJsonBody(request)) as Record<string, unknown> | null)?.[name];
      if (what === 'cookies' && tab === undefined) {
        if (method === 'GET') return sendJson(response, 200, await browser.getCookies(address));
        if (method === 'PUT') {
          // A list of cookies, or {text} holding an export file as it is.
          const body = await readJsonBody(request);
          const cookies = Array.isArray(body) ? body : browser.cookiesFromText((body as { text?: unknown } | null)?.text);
          return sendJson(response, 200, { added: await browser.setCookies(address, cookies) });
        }
      } else if (what === 'tabs' && tab === undefined) {
        if (method === 'GET') return sendJson(response, 200, await browser.listTabs(address));
        if (method === 'POST') return sendJson(response, 201, await browser.openTab(address, (await field('url')) ?? 'about:blank'));
      } else if (what === 'tabs' && tab !== undefined && action === undefined) {
        if (method === 'DELETE') {
          await browser.closeTab(address, tab);
          response.writeHead(204).end();
          return;
        }
      } else if (what === 'tabs' && tab !== undefined) {
        if (action === 'navigate' && method === 'POST') return sendJson(response, 200, await browser.navigate(address, tab, await field('url')));
        if (action === 'evaluate' && method === 'POST') {
          return sendJson(response, 200, { value: (await browser.evaluate(address, tab, await field('expression'))) ?? null });
        }
        if (action === 'text' && method === 'GET') return sendJson(response, 200, await browser.pageText(address, tab));
        // As a hand does it (hand.ts): the pointer travels, keys go down one by one.
        if ((action === 'click' || action === 'type' || action === 'scroll') && method === 'POST') {
          const body = ((await readJsonBody(request)) ?? {}) as Record<string, unknown>;
          if (action === 'click') return sendJson(response, 200, await browser.click(address, tab, body));
          if (action === 'type') return sendJson(response, 200, await browser.type(address, tab, body.text, body));
          return sendJson(response, 200, await browser.scroll(address, tab, body.y));
        }
        if (action === 'screenshot' && method === 'GET') {
          const full = new URL(request.url ?? '/', 'http://localhost').searchParams.get('full') === '1';
          const png = await browser.screenshot(address, tab, full);
          response.writeHead(200, { 'Content-Type': 'image/png', 'Content-Length': png.length, 'Cache-Control': 'no-store' });
          response.end(png);
          return;
        }
      }
      throw new HttpError(405, `${method} is not supported on ${path}`);
    }

    const match = /^\/api\/profiles\/([^/]+)(?:\/(status|start|stop|regenerate|duplicate|transport))?$/.exec(path);
    if (match) {
      const [, id, action] = match;
      if (!action) {
        if (method === 'GET') return sendJson(response, 200, await withStatus(id));
        if (method === 'PATCH') {
          await store.updateProfile(id, toProfileInput(await readJsonBody(request)));
          return sendJson(response, 200, await withStatus(id));
        }
        if (method === 'DELETE') {
          if (launcher.isRunning(id)) throw new HttpError(409, 'stop the profile before deleting it');
          await store.deleteProfile(id);
          response.writeHead(204).end();
          return;
        }
      } else if (action === 'status' && method === 'GET') {
        return sendJson(response, 200, await statusReply(id));
      } else if (action === 'transport' && method === 'GET') {
        return sendJson(response, 200, await launcher.transport(await store.getProfile(id)));
      } else if (action === 'start' && method === 'POST') {
        await launcher.start(await store.getProfile(id));
        return sendJson(response, 200, await statusReply(id));
      } else if (action === 'stop' && method === 'POST') {
        await store.getProfile(id);
        await launcher.stop(id);
        return sendJson(response, 200, await statusReply(id));
      } else if (action === 'duplicate' && method === 'POST') {
        return sendJson(response, 201, await described(await store.duplicateProfile(id)));
      } else if (action === 'regenerate' && method === 'POST') {
        if (launcher.isRunning(id)) throw new HttpError(409, 'stop the profile before changing its identity');
        const current = await store.getProfile(id);
        const settings = await store.getSettings();
        await store.updateProfile(id, generateIdentity(current.os, settings.kernelVersion));
        return sendJson(response, 200, await withStatus(id));
      }
      throw new HttpError(405, `${method} is not supported on ${path}`);
    }

    throw new HttpError(404, `nothing at ${path}`);
  }

  function httpStatusOf(error: unknown): number {
    if (error instanceof HttpError || error instanceof cdp.CdpError) return error.status;
    if (error instanceof ValidationError) return 400;
    if (error instanceof NotFoundError) return 404;
    if (error instanceof LaunchError) return 502;
    if (error instanceof browser.BrowserError) return 422;
    if (error instanceof RealChromeError) return 409;
    if (error instanceof ArchiveError) return 400;
    return 500;
  }

  const server = createServer((request, response) => {
    route(request, response).catch((error: unknown) => {
      const status = httpStatusOf(error);
      const message = error instanceof Error ? error.message : String(error);
      if (status === 500) console.error(error);
      if (response.headersSent) response.end();
      else sendJson(response, status, { error: message });
    });
  });
  // Joined connections outlive their request: closing the server ends them too.
  const joined = new Set<Duplex>();
  const close = server.close.bind(server);
  server.close = (done) => {
    for (const socket of joined) socket.destroy();
    return close(done);
  };
  server.on('upgrade', (request, socket, head) => {
    joined.add(socket);
    socket.once('close', () => joined.delete(socket));
    upgrade(request, socket, head).catch((error: unknown) => {
      const status = httpStatusOf(error);
      if (status === 500) console.error(error);
      cdp.refuse(socket, status, error instanceof Error ? error.message : String(error));
    });
  });
  return server;
}
