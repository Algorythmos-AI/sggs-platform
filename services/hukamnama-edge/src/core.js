// The public Hukamnama API, served at the edge from the service's snapshot files.
//
//   GET /v1/hukamnama/today            the current Amritsar day (published | pending)
//   GET /v1/hukamnama/YYYY-MM-DD       one day, from the first archived date up to today
//   GET /v1/hukamnama?limit=N          the latest published days, N in 1..30 (default 7);
//                                      &include=lines adds every line of each day
//   GET /v1/hukamnama/index            every published day, newest first (date, Ang, range hash,
//                                      when; no text): what a sitemap or an archive lists
//   GET /v1/hukamnama/audio/<file>     a day's recording (MP3, with Range), named by the day's
//                                      `audio.url`; only while the service keeps recordings
//   GET /v1/status                     today's status and the latest published date
//
// The Hukamnama service (services/hukamnama, `public.py`) writes one file per published day and
// an index. This Worker only reads those files: it holds no scripture, computes no text and never
// talks to the service for a read, so public traffic cannot reach the process that polls SGPC and
// sends the pushes.
//
// Rules it enforces by itself:
//   * "today" is the Amritsar date computed here, at request time. A day's file is served only
//     when its own `amritsar_date` equals the date asked for; anything else is an error, never a
//     different day's Hukamnama.
//   * A day without a file is `pending`. Held days have no file, so they read as pending too.
//     One exception, for the iOS app only: see appFallback (a dated earlier day, never relabelled).
//   * A recording can never cost a reader the text: when the audio index is missing, switched off
//     or not what it should be, the day is served without its `audio` block. The index is also
//     the only list of files that may be served, so taking a day out of it withdraws the file.
//   * Reads are open to any origin (CORS) and carry a strong ETag. Device registration and
//     /health are passed to the service, with no CORS headers added here: to ORIGIN_URL when it
//     is set (the service's own https origin; needed when this Worker owns its hostname as a
//     Custom Domain and nothing sits behind it), otherwise to the same URL (a Worker on a route
//     in front of the service).

export const PREFIX = "v1/hukamnama/";
export const INDEX = PREFIX + "index.json";
export const AUDIO_PREFIX = "v1/hukamnama-audio/";      // services/hukamnama/audio.py writes these
export const AUDIO_INDEX = AUDIO_PREFIX + "index.json";
export const AUDIO_ROUTE = "/v1/hukamnama/audio/";
export const EARLIEST = "2026-11-01";      // the archive is permanent: any date from here to today
export const DEFAULT_LIMIT = 7;
export const MAX_LIMIT = 30;
// Where a person (or a crawler) who opens the bare host is sent: the page that documents this API.
export const DOCS_URL = "https://gurbanisoul.com/en/developers";

const IST_OFFSET_MS = (5 * 60 + 30) * 60 * 1000;      // Amritsar is a fixed UTC+05:30: no DST
const EXPECTED_BY_UTC = "T00:00:00+00:00";            // 05:30 IST on the Amritsar date, in UTC
const DAY_RE = /^\d{4}-\d{2}-\d{2}$/;
const HEX64 = /^[0-9a-f]{64}$/;

const CACHE = {
  today: "public, max-age=60",
  past: "public, max-age=3600, s-maxage=86400",
  pending: "public, max-age=30",
  list: "public, max-age=60",
  // A day, not a year: a withdrawn recording stops here at once and in players within a day.
  audio: "public, max-age=86400",
  none: "no-store",
};

const SECURITY = {
  "X-Content-Type-Options": "nosniff",
  "X-Frame-Options": "DENY",
  "Referrer-Policy": "no-referrer",
};

const CORS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "GET, HEAD, OPTIONS",
  "Access-Control-Allow-Headers": "If-None-Match",
  "Access-Control-Expose-Headers": "ETag",
  "Access-Control-Max-Age": "86400",
};

// A player asks for ranges, and a page on another origin may read the answer's size.
const AUDIO_CORS = {
  ...CORS,
  "Access-Control-Allow-Headers": "If-None-Match, If-Range, Range",
  "Access-Control-Expose-Headers": "Accept-Ranges, Content-Length, Content-Range, ETag",
};

/** The Amritsar calendar date ("YYYY-MM-DD") at an instant. */
export function amritsarDate(now) {
  return new Date(now.getTime() + IST_OFFSET_MS).toISOString().slice(0, 10);
}

/** A real calendar date in strict YYYY-MM-DD form, or null. */
export function parseDay(s) {
  if (!DAY_RE.test(s)) return null;
  const t = Date.parse(s + "T00:00:00Z");
  if (Number.isNaN(t) || new Date(t).toISOString().slice(0, 10) !== s) return null;
  return t;
}

async function readJson(bucket, key) {
  const obj = await bucket.get(key);
  if (obj === null || obj === undefined) return null;
  return JSON.parse(await obj.text());
}

class Corrupt extends Error {}

/** A day's file, only if it is what its name says it is. Null when there is no file. */
async function readDay(bucket, day) {
  const rec = await readJson(bucket, `${PREFIX}${day}.json`);
  if (rec === null) return null;
  if (rec.amritsar_date !== day || rec.status !== "published" || !HEX64.test(rec.range_sha256 || "")
      || !Array.isArray(rec.lines) || rec.lines.length === 0) {
    throw new Corrupt(`snapshot for ${day} is not a published record for that day`);
  }
  return rec;
}

async function readIndex(bucket) {
  const idx = await readJson(bucket, INDEX);
  if (idx === null) return { scripture_sha256: null, latest: null, days: [] };
  if (!Array.isArray(idx.days)) throw new Corrupt("index has no days");
  return idx;
}

// --- The day's recording (services/hukamnama/audio.py; ADR-0016) ---

const AUDIO_FILE = /^(\d{4}-\d{2}-\d{2})-([0-9a-f]{16})\.mp3$/;

function isRecording(e, day) {
  const m = e && typeof e.file === "string" ? AUDIO_FILE.exec(e.file) : null;
  return m !== null && m[1] === day && HEX64.test(e.sha256 || "") && e.sha256.startsWith(m[2])
    && Number.isSafeInteger(e.bytes) && e.bytes > 0;
}

/** The recordings by day, or null. Never throws: no fault here may cost a reader the text. */
async function readAudio(bucket) {
  try {
    const idx = await readJson(bucket, AUDIO_INDEX);
    return idx && idx.enabled === true && idx.days && typeof idx.days === "object" ? idx.days : null;
  } catch {
    return null;
  }
}

/** The day's record with its `audio` block, when there is a recording for that very day. */
function withAudio(rec, days, origin) {
  const day = rec.amritsar_date;
  const e = days && Object.hasOwn(days, day) ? days[day] : null;
  if (!isRecording(e, day) || !Number.isSafeInteger(e.seconds) || e.seconds <= 0) return rec;
  return {
    ...rec,
    audio: {
      url: origin + AUDIO_ROUTE + e.file,
      content_type: "audio/mpeg",
      duration_seconds: e.seconds,
      bytes: e.bytes,
      sha256: e.sha256,
      credit: "Recording: SGPC, Sri Amritsar",
      source_url: e.source_url,
    },
  };
}

/** One byte range of a file of `size` bytes: {offset, length}, "unsatisfiable", or null to send it all. */
export function parseRange(header, size) {
  const m = /^bytes=(\d*)-(\d*)$/.exec((header || "").trim());
  if (!m || (m[1] === "" && m[2] === "")) return null;      // no range, another unit, or several ranges
  if (m[1] === "") {
    const last = Number(m[2]);
    return last === 0 ? "unsatisfiable" : { offset: Math.max(0, size - last), length: Math.min(last, size) };
  }
  const first = Number(m[1]);
  if (m[2] !== "" && Number(m[2]) < first) return null;
  if (first >= size) return "unsatisfiable";
  const end = m[2] === "" ? size - 1 : Math.min(Number(m[2]), size - 1);
  return { offset: first, length: end - first + 1 };
}

async function audioFile(request, env, today, name) {
  const m = AUDIO_FILE.exec(name);
  const days = m && m[1] <= today ? await readAudio(env.BUCKET) : null;
  const entry = days && Object.hasOwn(days, m[1]) ? days[m[1]] : null;
  const known = entry ? [entry, ...(Array.isArray(entry.previous) ? entry.previous : [])] : [];
  const file = known.find((e) => isRecording(e, m[1]) && e.file === name);
  if (!file) return fail(request, 404, "not_found", "no such recording");
  const etag = `"${file.sha256}"`;
  const headers = new Headers({
    "Content-Type": "audio/mpeg", "Accept-Ranges": "bytes", ETag: etag, "Cache-Control": CACHE.audio,
    ...SECURITY, ...AUDIO_CORS,
  });
  const seen = request.headers.get("If-None-Match");
  if (seen && seen.split(",").map((s) => s.trim().replace(/^W\//, "")).includes(etag)) {
    return new Response(null, { status: 304, headers });
  }
  if (request.method === "HEAD") {
    headers.set("Content-Length", String(file.bytes));
    return new Response(null, { status: 200, headers });
  }
  const ifRange = request.headers.get("If-Range");
  const range = ifRange && ifRange !== etag ? null : parseRange(request.headers.get("Range"), file.bytes);
  if (range === "unsatisfiable") {
    return fail(request, 416, "range_not_satisfiable", "range not satisfiable", { "Content-Range": `bytes */${file.bytes}` });
  }
  const obj = await env.BUCKET.get(AUDIO_PREFIX + name, range ? { range } : undefined);
  if (!obj || obj.size !== file.bytes) throw new Corrupt(`recording ${name} is not what the index says`);
  headers.set("Content-Length", String(range ? range.length : file.bytes));
  if (range) headers.set("Content-Range", `bytes ${range.offset}-${range.offset + range.length - 1}/${file.bytes}`);
  return new Response(obj.body, { status: range ? 206 : 200, headers });
}

function pending(day, idx) {
  return {
    amritsar_date: day,
    status: "pending",
    scripture_sha256: idx.scripture_sha256,
    expected_by: day + EXPECTED_BY_UTC,
    latest: idx.latest,
  };
}

function summary(rec) {
  const { lines, translation, ...rest } = rec;
  return rest;
}

async function etagOf(text) {
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  const hex = [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, "0")).join("");
  return `"${hex.slice(0, 32)}"`;
}

function requestId(request) {
  return request.headers.get("cf-ray") || crypto.randomUUID();
}

async function json(request, status, body, cache) {
  const text = JSON.stringify(body);
  const headers = new Headers({
    "Content-Type": "application/json; charset=utf-8",
    "Cache-Control": status === 200 ? cache : CACHE.none,
    ...SECURITY,
    ...CORS,
  });
  if (status === 200) {
    const etag = await etagOf(text);
    headers.set("ETag", etag);
    const seen = request.headers.get("If-None-Match");
    if (seen && seen.split(",").map((s) => s.trim().replace(/^W\//, "")).includes(etag)) {
      return new Response(null, { status: 304, headers });
    }
  }
  return new Response(request.method === "HEAD" ? null : text, { status, headers });
}

function fail(request, status, code, message, extra = {}) {
  // `error` stays a plain string: it is what the first clients of this API read.
  const res = json(request, status, { error: message, code, request_id: requestId(request) }, CACHE.none);
  return res.then((r) => {
    for (const [k, v] of Object.entries(extra)) r.headers.set(k, v);
    return r;
  });
}

async function limited(request, limiter) {
  if (!limiter) return false;
  const key = request.headers.get("CF-Connecting-IP") || "unknown";
  const { success } = await limiter.limit({ key });
  return !success;
}

async function day(request, env, today, arg) {
  let want = today;
  if (arg !== "today") {
    if (parseDay(arg) === null) return fail(request, 400, "invalid_request", "date must be YYYY-MM-DD");
    if (arg > today) return fail(request, 404, "not_found", "not yet");
    if (arg < EARLIEST) return fail(request, 404, "not_found", "no Hukamnama is archived before " + EARLIEST);
    want = arg;
  }
  const [rec, audio] = await Promise.all([readDay(env.BUCKET, want), readAudio(env.BUCKET)]);
  const { origin } = new URL(request.url);
  let res;
  if (rec !== null) {
    res = await json(request, 200, withAudio(rec, audio, origin), want === today ? CACHE.today : CACHE.past);
  } else {
    const idx = await readIndex(env.BUCKET);
    res = (arg === "today" && await appFallback(request, env, today, idx, audio, origin))
      || await json(request, 200, pending(want, idx), CACHE.pending);
  }
  if (arg === "today") {
    // /today's body depends on the client (appFallback): no shared cache may mix them up.
    res.headers.set("Vary", "User-Agent");
    logToday(request, env, res);
  }
  return res;
}

// --- Temporary stopgap for Gurbani Soul iOS 1.7.7 (added 2026-12-03; remove once 1.7.7 is gone) ---
//
// Before today's Hukamnama is published (00:00 IST until the service publishes, ~05:50 IST) the
// public answer is `pending`. iOS 1.7.7 does not read `pending.latest`, so a fresh install had
// nothing to read for ~6 hours a day. For THE APP ONLY, /today then answers with the latest
// published day's own record, unchanged and under its own `amritsar_date` (never relabelled as
// today), plus `fallback_for: <today>`. 1.7.7 stores it under that date and shows it dated; the
// app still proves its lines against its own corpus before showing one. Every other client
// keeps the documented contract byte for byte. Nothing is served while the service is paused.

/** URLSession's default User-Agent for the Gurbani Soul app ("<name>/<build> CFNetwork/… Darwin/…").
 * Confirmed in production 2026-12-03: the App Store 1.7.7 build sends
 * "Gurbani%20Soul/1 CFNetwork/3896.200.61 Darwin/27.2.0" (pinned in test/core.test.mjs). */
export const APP_UA = /^(Gurbani%20Soul|SGGS)\/\d+ CFNetwork\/\S+ Darwin\/\S+/;

export function isApp(request) {
  return APP_UA.test(request.headers.get("User-Agent") || "");
}

async function appFallback(request, env, today, idx, audio, origin) {
  if (!isApp(request) || idx.paused === true) return null;
  const latest = idx.latest;
  if (typeof latest !== "string" || parseDay(latest) === null || latest >= today) return null;
  let rec;
  try {
    rec = await readDay(env.BUCKET, latest);
  } catch {
    return null;      // a bad file is never shown; the client gets the ordinary pending answer
  }
  if (rec === null) return null;
  const res = await json(request, 200, { ...withAudio(rec, audio, origin), fallback_for: today }, "private, no-store");
  res.headers.set("X-Hukamnama-Fallback", "latest");
  return res;
}

/** With LOG_TODAY_UA=1: one log line per /today read (client name and the branch taken; no IP). */
function logToday(request, env, res) {
  if (env.LOG_TODAY_UA !== "1") return;
  console.log(JSON.stringify({
    route: "today",
    ua: (request.headers.get("User-Agent") || "").slice(0, 120),
    fallback: res.headers.get("X-Hukamnama-Fallback") || "none",
    status: res.status,
  }));
}

async function list(request, env, today, query) {
  const raw = query.get("limit") ?? String(DEFAULT_LIMIT);
  if (!/^\d{1,2}$/.test(raw) || Number(raw) < 1 || Number(raw) > MAX_LIMIT) {
    return fail(request, 400, "invalid_request", `limit must be 1..${MAX_LIMIT}`);
  }
  const withLines = query.get("include") === "lines";
  const idx = await readIndex(env.BUCKET);
  // Never list a day ahead of the Amritsar date, whatever the files say.
  const days = idx.days.map((d) => d.amritsar_date).filter((d) => parseDay(d) !== null && d <= today)
    .slice(0, Number(raw));
  const [audio, ...records] = await Promise.all([readAudio(env.BUCKET), ...days.map((d) => readDay(env.BUCKET, d))]);
  const { origin } = new URL(request.url);
  const items = records.filter((r) => r !== null).map((r) => withAudio(withLines ? r : summary(r), audio, origin));
  return json(request, 200, { items }, CACHE.list);
}

async function index(request, env, today) {
  const idx = await readIndex(env.BUCKET);
  // Never a day ahead of the Amritsar date, whatever the file says.
  const days = idx.days.filter((d) => d && parseDay(d.amritsar_date) !== null && d.amritsar_date <= today
    && d.amritsar_date >= EARLIEST);
  return json(request, 200, {
    scripture_sha256: idx.scripture_sha256 ?? null,
    latest: days.length ? days[0].amritsar_date : null,
    days,
  }, CACHE.list);
}

async function status(request, env, today) {
  const idx = await readIndex(env.BUCKET);
  const rec = await readDay(env.BUCKET, today);
  return json(request, 200, {
    ok: true,
    amritsar_date: today,
    status_today: rec ? "published" : "pending",
    published_at: rec ? rec.published_at : null,
    latest: idx.latest,
    scripture_sha256: idx.scripture_sha256,
    // true while the owner has paused the service: nothing is served until it is resumed
    paused: idx.paused === true,
  }, CACHE.pending);
}

/** Device registration and /health belong to the service; everything else unknown is a 404. */
function isOriginPath(path) {
  return path === "/health" || path.startsWith("/v1/devices/");
}

async function toOrigin(request, env) {
  const headers = new Headers(request.headers);
  // The service trusts the client address only on requests that carry this secret, so a caller
  // cannot forge it; a value sent by the client is always replaced.
  headers.delete("X-Origin-Auth");
  // The address the service limits by. Only this Worker may say it: whatever the caller sent is
  // replaced by the address Cloudflare saw, and the service believes it only with the secret.
  headers.delete("X-Client-IP");
  if (env.ORIGIN_SECRET) {
    headers.set("X-Origin-Auth", env.ORIGIN_SECRET);
    const ip = request.headers.get("CF-Connecting-IP");
    if (ip) headers.set("X-Client-IP", ip);
  }
  let target = request.url;
  if (env.ORIGIN_URL !== undefined && env.ORIGIN_URL !== "") {
    const origin = originOf(env.ORIGIN_URL);
    if (origin === null) {
      // A misconfigured origin is a setup error: say so, and never send the request somewhere else.
      return fail(request, 503, "unavailable", "temporarily unavailable", { "Retry-After": "30" });
    }
    const url = new URL(request.url);
    target = origin + url.pathname + url.search;
  }
  const body = request.method === "GET" || request.method === "HEAD" ? undefined : await request.arrayBuffer();
  return (env.ORIGIN_FETCH || fetch)(new Request(target, { method: request.method, headers, body, redirect: "manual" }));
}

/** "https://host[:port]" when the value is exactly an https origin (no path, query or credentials), else null. */
export function originOf(value) {
  let u;
  try {
    u = new URL(String(value));
  } catch {
    return null;
  }
  if (u.protocol !== "https:" || u.username || u.password || u.search || u.hash || (u.pathname !== "/" && u.pathname !== "")) {
    return null;
  }
  return u.origin;
}

export async function handle(request, env, now = new Date()) {
  const url = new URL(request.url);
  const path = url.pathname;
  if (isOriginPath(path)) return toOrigin(request, env);

  // The bare host has no resource of its own: send readers to the documentation, permanently, so a
  // browser, a directory link or a search engine lands on the Developers page instead of a 404.
  if (path === "/" && (request.method === "GET" || request.method === "HEAD")) {
    return new Response(null, {
      status: 301,
      headers: { ...SECURITY, Location: DOCS_URL, "Cache-Control": "public, max-age=86400" },
    });
  }

  const isRead = path === "/v1/hukamnama" || path.startsWith("/v1/hukamnama/") || path === "/v1/status";
  if (!isRead) return fail(request, 404, "not_found", "not found");
  const isAudio = path.startsWith(AUDIO_ROUTE);
  if (request.method === "OPTIONS") {
    return new Response(null, { status: 204, headers: { ...(isAudio ? AUDIO_CORS : CORS), ...SECURITY, "Cache-Control": "public, max-age=86400" } });
  }
  if (request.method !== "GET" && request.method !== "HEAD") {
    return fail(request, 405, "method_not_allowed", "method not allowed", { Allow: "GET, HEAD, OPTIONS" });
  }
  try {
    // Its own budget: a player's many small ranges must not use up a reader's, nor the reverse.
    if (await limited(request, isAudio ? env.AUDIO_RATE_LIMITER : env.RATE_LIMITER)) {
      return fail(request, 429, "rate_limited", "slow down", { "Retry-After": "60" });
    }
    const today = amritsarDate(now);
    if (isAudio) return await audioFile(request, env, today, path.slice(AUDIO_ROUTE.length));
    if (path === "/v1/status") return await status(request, env, today);
    if (path === "/v1/hukamnama") return await list(request, env, today, url.searchParams);
    if (path === "/v1/hukamnama/index") return await index(request, env, today);
    return await day(request, env, today, path.slice("/v1/hukamnama/".length));
  } catch (e) {
    // A file that is not what it should be, or storage that cannot be read: say so, serve nothing.
    return fail(request, 503, "unavailable", "temporarily unavailable", { "Retry-After": "30" });
  }
}
