// Keeps the readings people donate from the reading page (docs/reading.html) in an R2
// bucket, for the build server to pull (release/pull-readings.sh).
//
// POST /reading   the reading's JSON, at most MAX_BYTES. Kept as
//                 readings/<day>/<random>.json, and nothing else is kept: not the sender's
//                 address, not a header, not the time of day.
// GET  /list?after=<key>   the keys kept after <key>, oldest first, for the puller;
// GET  /get?key=<key>      one reading. Both want "Authorization: Bearer <PULL_TOKEN>",
//                          a secret of the worker (wrangler secret put PULL_TOKEN).
//
// A donated reading is anyone's word: it is stored, never used as it comes. Proteus
// takes nothing from one until it has been looked at and agrees with others.

const MAX_BYTES = 4 * 1024 * 1024;
// The most readings kept in one day, so that a flood fills nothing.
const DAILY_LIMIT = 300;
// What every reading of the page holds; anything else is turned away.
const REQUIRED = ['navigator', 'uaData', 'shapes', 'machine'];

function reply(status, body, headers) {
  return new Response(typeof body === 'string' ? body : JSON.stringify(body), {
    status, headers: { 'Content-Type': 'application/json', ...headers },
  });
}

function sameSecret(given, secret) {
  if (!secret || typeof given !== 'string' || given.length !== secret.length) return false;
  let differ = 0;
  for (let i = 0; i < secret.length; i++) differ |= given.charCodeAt(i) ^ secret.charCodeAt(i);
  return differ === 0;
}

async function keep(request, env, cors) {
  const declared = Number(request.headers.get('Content-Length') || 0);
  if (declared > MAX_BYTES) return reply(413, { kept: false, why: 'too large' }, cors);
  const text = await request.text();
  if (text.length === 0 || text.length > MAX_BYTES) return reply(413, { kept: false, why: 'empty or too large' }, cors);
  let reading;
  try { reading = JSON.parse(text); } catch { return reply(400, { kept: false, why: 'not JSON' }, cors); }
  if (reading === null || typeof reading !== 'object' || Array.isArray(reading) ||
      REQUIRED.some((key) => !(key in reading))) {
    return reply(400, { kept: false, why: 'not a reading of the reading page' }, cors);
  }
  const day = new Date().toISOString().slice(0, 10);
  const today = await env.READINGS.list({ prefix: `readings/${day}/`, limit: DAILY_LIMIT });
  if (today.truncated || today.objects.length >= DAILY_LIMIT) {
    return reply(429, { kept: false, why: 'enough readings today; try tomorrow' }, cors);
  }
  await env.READINGS.put(`readings/${day}/${crypto.randomUUID()}.json`, text, {
    httpMetadata: { contentType: 'application/json' },
  });
  return reply(200, { kept: true }, cors);
}

async function pull(url, request, env) {
  if (!sameSecret(request.headers.get('Authorization'), env.PULL_TOKEN ? `Bearer ${env.PULL_TOKEN}` : '')) {
    return reply(401, { why: 'no' });
  }
  if (url.pathname === '/list') {
    const listed = await env.READINGS.list({
      prefix: 'readings/', startAfter: url.searchParams.get('after') || undefined, limit: 1000,
    });
    return reply(200, { keys: listed.objects.map((object) => object.key), more: listed.truncated });
  }
  const key = url.searchParams.get('key') || '';
  if (!/^readings\/\d{4}-\d{2}-\d{2}\/[0-9a-f-]{36}\.json$/.test(key)) return reply(400, { why: 'bad key' });
  const object = await env.READINGS.get(key);
  if (object === null) return reply(404, { why: 'none' });
  return new Response(object.body, { headers: { 'Content-Type': 'application/json' } });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const cors = {
      'Access-Control-Allow-Origin': env.ALLOWED_ORIGIN,
      'Access-Control-Allow-Methods': 'POST',
      'Access-Control-Allow-Headers': 'Content-Type',
      'Vary': 'Origin',
    };
    if (url.pathname === '/reading') {
      if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers: cors });
      if (request.method === 'POST') return keep(request, env, cors);
    }
    if (request.method === 'GET' && (url.pathname === '/list' || url.pathname === '/get')) return pull(url, request, env);
    return reply(404, { why: 'nothing here' });
  },
};
