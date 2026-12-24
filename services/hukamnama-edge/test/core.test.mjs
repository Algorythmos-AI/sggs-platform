import assert from "node:assert/strict";
import { test } from "node:test";

import { APP_UA, amritsarDate, handle, parseDay } from "../src/core.js";

const SHA = "6197".padEnd(64, "a");
const FP = "0eff".padEnd(64, "b");

function record(day, ang = 680) {
  return {
    amritsar_date: day, status: "published", ang, first_line_id: 29497, last_line_id: 29498, comp_id: 2699,
    opening_line_id: 29498, opening_gurmukhi: "ਜਤਨ ਕਰੈ ਮਾਨੁਖ ਡਹਕਾਵੈ ਓਹੁ ਅੰਤਰਜਾਮੀ ਜਾਨੈ ॥", opening_translit: "jatan karai",
    line_count: 2, range_sha256: SHA, scripture_sha256: FP, citation: `Sri Guru Granth Sahib Ji · Ang ${ang}`,
    published_at: `${day}T00:25:03+00:00`, credit: "credit", url: `https://gurbanisoul.com/en/hukamnama/${day}`,
    lines: [
      { id: 29497, ang, gurmukhi: "ਧਨਾਸਰੀ ਮਹਲਾ ੫ ॥", translit: "dhanaasaree mahalaa", is_heading: true, is_rahao: false, author: "Guru Arjan Dev Ji (M5)", en: "Dhanaasaree, Fifth Mehl:" },
      { id: 29498, ang, gurmukhi: "ਜਤਨ ਕਰੈ ਮਾਨੁਖ ਡਹਕਾਵੈ ਓਹੁ ਅੰਤਰਜਾਮੀ ਜਾਨੈ ॥", translit: "jatan karai", is_heading: false, is_rahao: false, author: "Guru Arjan Dev Ji (M5)" },
    ],
    translation: { lang: "en", translator: "Dr. Sant Singh Khalsa", source: "ssk-shabados" },
  };
}

function bucket(days, extra = {}) {
  const files = { ...extra };
  for (const d of days) files[`v1/hukamnama/${d}.json`] = JSON.stringify(record(d));
  if (!("v1/hukamnama/index.json" in files)) {
    const sorted = [...days].sort().reverse();
    files["v1/hukamnama/index.json"] = JSON.stringify({
      scripture_sha256: FP, latest: sorted[0] ?? null, days: sorted.map((d) => ({ amritsar_date: d, ang: 680 })),
    });
  }
  const reads = [];
  return {
    reads,
    async get(key) {
      reads.push(key);
      return key in files && files[key] !== null ? { text: async () => files[key] } : null;
    },
  };
}

const at = (iso) => new Date(iso);
const AFTER = at("2026-11-11T02:00:00Z");          // 07:30 IST on 11 Nov
const BEFORE = at("2026-11-10T20:00:00Z");         // 01:30 IST on 11 Nov: before publication

async function get(path, env, now = AFTER, init = {}) {
  const res = await handle(new Request(`https://api.gurbanisoul.com${path}`, init), env, now);
  const text = await res.text();
  return { res, body: text ? JSON.parse(text) : null };
}

test("the Amritsar date turns over at 18:30 UTC", () => {
  assert.equal(amritsarDate(at("2026-11-10T18:29:59Z")), "2026-11-10");
  assert.equal(amritsarDate(at("2026-11-10T18:30:00Z")), "2026-11-11");
  assert.equal(amritsarDate(at("2026-12-31T18:30:00Z")), "2027-01-01");
});

test("only real dates in strict form parse", () => {
  assert.notEqual(parseDay("2026-11-11"), null);
  for (const bad of ["2026-02-30", "2026-13-01", "2026-1-1", "20261111", "today", "2026-11-11T00", ""]) {
    assert.equal(parseDay(bad), null, bad);
  }
});

test("today serves today's file, published", async () => {
  const { res, body } = await get("/v1/hukamnama/today", { BUCKET: bucket(["2026-11-10", "2026-11-11"]) });
  assert.equal(res.status, 200);
  assert.equal(body.amritsar_date, "2026-11-11");
  assert.equal(body.status, "published");
  assert.equal(body.lines.length, 2);
  assert.equal(res.headers.get("Cache-Control"), "public, max-age=60");
  assert.equal(res.headers.get("Access-Control-Allow-Origin"), "*");
  assert.equal(res.headers.get("X-Content-Type-Options"), "nosniff");
});

test("before publication today is pending and never yesterday's Hukamnama", async () => {
  const { res, body } = await get("/v1/hukamnama/today", { BUCKET: bucket(["2026-11-09", "2026-11-10"]) }, BEFORE);
  assert.equal(res.status, 200);
  assert.deepEqual(body, {
    amritsar_date: "2026-11-11", status: "pending", scripture_sha256: FP,
    expected_by: "2026-11-11T00:00:00+00:00", latest: "2026-11-10",
  });
  assert.equal(res.headers.get("Cache-Control"), "public, max-age=30");
});

test("a file that names another day is never served", async () => {
  const wrong = { "v1/hukamnama/2026-11-11.json": JSON.stringify(record("2026-11-10")) };
  const { res, body } = await get("/v1/hukamnama/today", { BUCKET: bucket([], wrong) });
  assert.equal(res.status, 503);
  assert.equal(body.code, "unavailable");
  assert.equal(res.headers.get("Cache-Control"), "no-store");
  assert.equal(res.headers.get("Retry-After"), "30");
});

test("a file that is not a published record, or not JSON, is never served", async () => {
  const held = { ...record("2026-11-11"), status: "held" };
  const noLines = { ...record("2026-11-11"), lines: [] };
  for (const body of [JSON.stringify(held), JSON.stringify(noLines), "<html>"]) {
    const { res } = await get("/v1/hukamnama/today", { BUCKET: bucket([], { "v1/hukamnama/2026-11-11.json": body }) });
    assert.equal(res.status, 503);
  }
});

test("storage that cannot be read is a 503, not a crash", async () => {
  const env = { BUCKET: { get: async () => { throw new Error("r2 down"); } } };
  const { res, body } = await get("/v1/hukamnama/today", env);
  assert.equal(res.status, 503);
  assert.equal(typeof body.error, "string");
});

test("a past day is cached for a day; a day with no file is pending", async () => {
  const env = { BUCKET: bucket(["2026-11-08", "2026-11-11"]) };
  const past = await get("/v1/hukamnama/2026-11-08", env);
  assert.equal(past.body.status, "published");
  assert.equal(past.res.headers.get("Cache-Control"), "public, max-age=3600, s-maxage=86400");
  const gap = await get("/v1/hukamnama/2026-11-09", env);
  assert.equal(gap.res.status, 200);
  assert.equal(gap.body.status, "pending");
  assert.equal(gap.res.headers.get("Cache-Control"), "public, max-age=30");
});

test("dates: malformed is 400, before the archive or in the future is 404", async () => {
  const env = { BUCKET: bucket(["2026-11-11"]) };
  for (const [path, status, error] of [
    ["/v1/hukamnama/2026-02-30", 400, "date must be YYYY-MM-DD"],
    ["/v1/hukamnama/11-11-2026", 400, "date must be YYYY-MM-DD"],
    ["/v1/hukamnama/2026-10-31", 404, "no Hukamnama is archived before 2026-11-01"],
    ["/v1/hukamnama/2028-01-01", 404, "not yet"],
    ["/v1/hukamnama/2026-11-12", 404, "not yet"],
  ]) {
    const { res, body } = await get(path, env);
    assert.equal(res.status, status, path);
    assert.equal(body.error, error, path);
    assert.equal(typeof body.code, "string");
    assert.equal(typeof body.request_id, "string");
    assert.equal(res.headers.get("Cache-Control"), "no-store");
  }
});

test("the archive is permanent: a day years back is still served", async () => {
  const { res, body } = await get("/v1/hukamnama/2026-11-08", { BUCKET: bucket(["2026-11-08"]) }, at("2031-03-01T02:00:00Z"));
  assert.equal(res.status, 200);
  assert.equal(body.amritsar_date, "2026-11-08");
});

test("a future day is refused even when a file for it exists", async () => {
  const { res } = await get("/v1/hukamnama/2026-11-12", { BUCKET: bucket(["2026-11-12"]) });
  assert.equal(res.status, 404);
});

test("the list is newest first, without lines unless asked, and never ahead of today", async () => {
  const env = { BUCKET: bucket(["2026-11-09", "2026-11-10", "2026-11-11", "2026-11-12"]) };
  const { body } = await get("/v1/hukamnama?limit=2", env);
  assert.deepEqual(body.items.map((x) => x.amritsar_date), ["2026-11-11", "2026-11-10"]);
  assert.ok(!("lines" in body.items[0]) && !("translation" in body.items[0]));
  const full = await get("/v1/hukamnama?limit=1&include=lines", env);
  assert.equal(full.body.items[0].lines.length, 2);
  const def = await get("/v1/hukamnama", env);
  assert.equal(def.body.items.length, 3);
});

test("the index lists every published day, newest first, and never one ahead of today", async () => {
  const env = { BUCKET: bucket(["2026-11-09", "2026-11-10", "2026-11-11", "2026-11-12"]) };
  const { res, body } = await get("/v1/hukamnama/index", env);
  assert.equal(res.status, 200);
  assert.deepEqual(body.days.map((x) => x.amritsar_date), ["2026-11-11", "2026-11-10", "2026-11-09"]);
  assert.equal(body.latest, "2026-11-11");
  assert.equal(body.scripture_sha256, FP);
  assert.equal(res.headers.get("Access-Control-Allow-Origin"), "*");
  assert.ok(!env.BUCKET.reads.some((k) => k !== "v1/hukamnama/index.json"));     // one read, no day file
  const empty = await get("/v1/hukamnama/index", { BUCKET: bucket([]) });
  assert.deepEqual(empty.body, { scripture_sha256: FP, latest: null, days: [] });
  const none = await get("/v1/hukamnama/index", { BUCKET: bucket([], { "v1/hukamnama/index.json": null }) });
  assert.deepEqual(none.body, { scripture_sha256: null, latest: null, days: [] });
  const bad = await get("/v1/hukamnama/index", { BUCKET: bucket([], { "v1/hukamnama/index.json": "{}" }) });
  assert.equal(bad.res.status, 503);
});

test("limit must be 1..30", async () => {
  const env = { BUCKET: bucket(["2026-11-11"]) };
  for (const q of ["0", "31", "-1", "abc", "1.5", "999", ""]) {
    const { res, body } = await get(`/v1/hukamnama?limit=${q}`, env);
    assert.equal(res.status, 400, q);
    assert.equal(body.error, "limit must be 1..30");
  }
});

test("an empty bucket answers: pending today, an empty list", async () => {
  const empty = { BUCKET: { get: async () => null } };
  const today = await get("/v1/hukamnama/today", empty);
  assert.equal(today.body.status, "pending");
  assert.equal(today.body.latest, null);
  assert.deepEqual((await get("/v1/hukamnama", empty)).body, { items: [] });
});

test("status reports today and the latest published date", async () => {
  const { body } = await get("/v1/status", { BUCKET: bucket(["2026-11-10"]) });
  assert.deepEqual(body, {
    ok: true, amritsar_date: "2026-11-11", status_today: "pending", published_at: null,
    latest: "2026-11-10", scripture_sha256: FP, paused: false,
  });
});

test("a paused service: the index says so, status reports it, and every day reads as pending", async () => {
  // what the service writes while paused: no day files, an empty index marked paused
  const env = { BUCKET: bucket([], { "v1/hukamnama/index.json": JSON.stringify({ scripture_sha256: FP, latest: null, days: [], paused: true }) }) };
  const status = await get("/v1/status", env);
  assert.equal(status.body.paused, true);
  assert.equal(status.body.status_today, "pending");
  const today = await get("/v1/hukamnama/today", env);
  assert.deepEqual([today.body.status, today.body.latest], ["pending", null]);
  assert.deepEqual((await get("/v1/hukamnama", env)).body, { items: [] });
  assert.deepEqual((await get("/v1/hukamnama/index", env)).body.days, []);
});

test("the service is told the caller's address only by this Worker, and only with the secret", async () => {
  const seen = [];
  const origin = async (req) => { seen.push(req); return new Response("{}"); };
  const put = (env, headers) => handle(new Request("https://api.gurbanisoul.com/v1/devices/" + "ab".repeat(32), {
    method: "PUT", body: "{}", headers,
  }), env, AFTER);
  await put({ BUCKET: bucket([]), ORIGIN_SECRET: "s3", ORIGIN_FETCH: origin }, { "CF-Connecting-IP": "203.0.113.7", "X-Client-IP": "10.0.0.1" });
  assert.equal(seen[0].headers.get("X-Client-IP"), "203.0.113.7");      // what Cloudflare saw, not what was sent
  await put({ BUCKET: bucket([]), ORIGIN_SECRET: "s3", ORIGIN_FETCH: origin }, { "X-Client-IP": "10.0.0.1" });
  assert.equal(seen[1].headers.get("X-Client-IP"), null);               // nothing seen: nothing claimed
  await put({ BUCKET: bucket([]), ORIGIN_FETCH: origin }, { "CF-Connecting-IP": "203.0.113.7", "X-Client-IP": "10.0.0.1" });
  assert.equal(seen[2].headers.get("X-Client-IP"), null);               // no secret: the service would not believe it
});

test("ETag: a matching If-None-Match is a 304 with no body", async () => {
  const env = { BUCKET: bucket(["2026-11-11"]) };
  const first = await get("/v1/hukamnama/today", env);
  const etag = first.res.headers.get("ETag");
  assert.match(etag, /^"[0-9a-f]{32}"$/);
  const again = await handle(new Request("https://api.gurbanisoul.com/v1/hukamnama/today",
    { headers: { "If-None-Match": etag } }), env, AFTER);
  assert.equal(again.status, 304);
  assert.equal(await again.text(), "");
  const other = await get("/v1/hukamnama/today", env, AFTER, { headers: { "If-None-Match": '"nope"' } });
  assert.equal(other.res.status, 200);
});

test("HEAD has headers and no body; OPTIONS is a CORS preflight", async () => {
  const env = { BUCKET: bucket(["2026-11-11"]) };
  const head = await handle(new Request("https://api.gurbanisoul.com/v1/hukamnama/today", { method: "HEAD" }), env, AFTER);
  assert.equal(head.status, 200);
  assert.equal(await head.text(), "");
  assert.ok(head.headers.get("ETag"));
  const pre = await handle(new Request("https://api.gurbanisoul.com/v1/hukamnama/today", { method: "OPTIONS" }), env, AFTER);
  assert.equal(pre.status, 204);
  assert.equal(pre.headers.get("Access-Control-Allow-Methods"), "GET, HEAD, OPTIONS");
});

test("writes to the read API are refused", async () => {
  const env = { BUCKET: bucket(["2026-11-11"]) };
  for (const method of ["POST", "PUT", "DELETE", "PATCH"]) {
    const res = await handle(new Request("https://api.gurbanisoul.com/v1/hukamnama/today", { method }), env, AFTER);
    assert.equal(res.status, 405, method);
    assert.equal(res.headers.get("Allow"), "GET, HEAD, OPTIONS");
  }
});

test("unknown paths are 404 and never reach the service", async () => {
  let called = 0;
  const env = { BUCKET: bucket([]), ORIGIN_FETCH: async () => { called += 1; return new Response("x"); } };
  for (const path of ["/v1", "/v1/hukamnamas", "/admin", "/v1/webpush/abc", "/healthz", "/index.html"]) {
    assert.equal((await get(path, env)).res.status, 404, path);
  }
  assert.equal(called, 0);
});

test("the bare host redirects permanently to the Developers page; other methods on it stay 404", async () => {
  let called = 0;
  const env = { BUCKET: bucket([]), ORIGIN_FETCH: async () => { called += 1; return new Response("x"); } };
  for (const method of ["GET", "HEAD"]) {
    const res = await handle(new Request("https://api.gurbanisoul.com/", { method }), env, AFTER);
    assert.equal(res.status, 301, method);
    assert.equal(res.headers.get("Location"), "https://gurbanisoul.com/en/developers");
    assert.equal(res.headers.get("Cache-Control"), "public, max-age=86400");
    assert.equal(res.headers.get("X-Content-Type-Options"), "nosniff");
  }
  // a query string on the root does not change where it goes, and is not carried along
  const q = await handle(new Request("https://api.gurbanisoul.com/?utm=x"), env, AFTER);
  assert.equal(q.status, 301);
  assert.equal(q.headers.get("Location"), "https://gurbanisoul.com/en/developers");
  for (const method of ["POST", "PUT", "DELETE"]) {
    const res = await handle(new Request("https://api.gurbanisoul.com/", { method }), env, AFTER);
    assert.equal(res.status, 404, method);
  }
  assert.equal(called, 0);
});

test("device registration and /health pass to the service with the origin secret, no CORS added", async () => {
  const seen = [];
  const env = {
    BUCKET: bucket([]), ORIGIN_SECRET: "s3",
    ORIGIN_FETCH: async (req) => { seen.push(req); return new Response('{"ok":true}', { status: 200 }); },
  };
  const put = await handle(new Request("https://api.gurbanisoul.com/v1/devices/" + "ab".repeat(32), {
    method: "PUT", body: '{"env":"production","mode":"asap"}', headers: { "X-Origin-Auth": "forged" },
  }), env, AFTER);
  assert.equal(put.status, 200);
  assert.equal(put.headers.get("Access-Control-Allow-Origin"), null);
  assert.equal(seen[0].method, "PUT");
  assert.equal(seen[0].headers.get("X-Origin-Auth"), "s3");
  assert.equal(await seen[0].text(), '{"env":"production","mode":"asap"}');
  await handle(new Request("https://api.gurbanisoul.com/health"), env, AFTER);
  assert.equal(new URL(seen[1].url).pathname, "/health");
  assert.equal(env.BUCKET.reads.length, 0);
});

test("with ORIGIN_URL, device registration and /health go to the service's own origin", async () => {
  const seen = [];
  const env = {
    BUCKET: bucket([]), ORIGIN_SECRET: "s3", ORIGIN_URL: "https://sggs-hukamnama-prod.onrender.com",
    ORIGIN_FETCH: async (req) => { seen.push(req); return new Response('{"ok":true}', { status: 200 }); },
  };
  const token = "ab".repeat(32);
  const put = await handle(new Request(`https://api.gurbanisoul.com/v1/devices/${token}`, {
    method: "PUT", body: '{"env":"production","mode":"asap"}', headers: { "CF-Connecting-IP": "203.0.113.7" },
  }), env, AFTER);
  assert.equal(put.status, 200);
  assert.equal(seen[0].url, `https://sggs-hukamnama-prod.onrender.com/v1/devices/${token}`);
  assert.equal(seen[0].method, "PUT");
  assert.equal(await seen[0].text(), '{"env":"production","mode":"asap"}');
  assert.equal(seen[0].headers.get("X-Origin-Auth"), "s3");
  assert.equal(seen[0].headers.get("X-Client-IP"), "203.0.113.7");
  assert.equal(seen[0].redirect, "manual");
  await handle(new Request("https://api.gurbanisoul.com/health?x=1"), env, AFTER);
  assert.equal(seen[1].url, "https://sggs-hukamnama-prod.onrender.com/health?x=1");
  assert.equal(seen[1].method, "GET");
  await handle(new Request(`https://api.gurbanisoul.com/v1/devices/${token}`, { method: "DELETE" }), env, AFTER);
  assert.equal(seen[2].method, "DELETE");
  // a trailing slash on the setting is the same origin
  await handle(new Request("https://api.gurbanisoul.com/health"), { ...env, ORIGIN_URL: "https://sggs-hukamnama-prod.onrender.com/" }, AFTER);
  assert.equal(seen[3].url, "https://sggs-hukamnama-prod.onrender.com/health");
  // reads never go to the service, whatever is configured
  await get("/v1/hukamnama/today", env);
  assert.equal(seen.length, 4);
});

test("an ORIGIN_URL that is not exactly an https origin is refused, and nothing is sent", async () => {
  let called = 0;
  for (const bad of ["http://sggs-hukamnama-prod.onrender.com", "https://example.com/path", "https://example.com/?a=1",
    "https://user:pw@example.com", "not a url", "javascript:alert(1)"]) {
    const env = { BUCKET: bucket([]), ORIGIN_URL: bad, ORIGIN_FETCH: async () => { called += 1; return new Response("x"); } };
    const res = await handle(new Request("https://api.gurbanisoul.com/health"), env, AFTER);
    assert.equal(res.status, 503, bad);
    assert.equal((await res.json()).code, "unavailable", bad);
  }
  assert.equal(called, 0);
});

test("a forged origin secret is dropped when none is configured", async () => {
  const seen = [];
  const env = { BUCKET: bucket([]), ORIGIN_FETCH: async (req) => { seen.push(req); return new Response("{}"); } };
  await handle(new Request("https://api.gurbanisoul.com/health", { headers: { "X-Origin-Auth": "forged" } }), env, AFTER);
  assert.equal(seen[0].headers.get("X-Origin-Auth"), null);
});

test("the rate limiter, when bound, answers 429 by client address", async () => {
  const keys = [];
  const env = { BUCKET: bucket(["2026-11-11"]), RATE_LIMITER: { limit: async ({ key }) => { keys.push(key); return { success: false }; } } };
  const { res, body } = await get("/v1/hukamnama/today", env, AFTER, { headers: { "CF-Connecting-IP": "203.0.113.7" } });
  assert.equal(res.status, 429);
  assert.equal(body.code, "rate_limited");
  assert.equal(res.headers.get("Retry-After"), "60");
  assert.deepEqual(keys, ["203.0.113.7"]);
  assert.equal(env.BUCKET.reads.length, 0);
});

test("unknown query strings change nothing", async () => {
  const env = { BUCKET: bucket(["2026-11-11"]) };
  const a = await get("/v1/hukamnama/today", env);
  const b = await get("/v1/hukamnama/today?cachebust=123&x=y", env);
  assert.deepEqual(a.body, b.body);
});

test("the response is the file's record, byte for byte in its Gurmukhi", async () => {
  const { body } = await get("/v1/hukamnama/2026-11-11", { BUCKET: bucket(["2026-11-11"]) });
  assert.deepEqual(body, record("2026-11-11"));
});

// --- iOS 1.7.7 stopgap: /today answers the app with the latest published day before publication ---

const APP = { headers: { "User-Agent": "Gurbani%20Soul/1 CFNetwork/3860.100.1 Darwin/25.1.0" } };
const APP_EXE = { headers: { "User-Agent": "SGGS/1 CFNetwork/3860.100.1 Darwin/25.1.0" } };
// Captured from production on 2026-12-03: the App Store build of Gurbani Soul 1.7.7 (1) on iOS 27.2,
// logged by the Worker's temporary LOG_TODAY_UA line, which took the fallback branch.
const APP_STORE_1_7_7 = { headers: { "User-Agent": "Gurbani%20Soul/1 CFNetwork/3896.200.61 Darwin/27.2.0" } };

test("the real App Store 1.7.7 agent gets the fallback", async () => {
  assert.ok(APP_UA.test(APP_STORE_1_7_7.headers["User-Agent"]));
  const { res, body } = await get("/v1/hukamnama/today", { BUCKET: bucket(["2026-11-09", "2026-11-10"]) }, BEFORE, APP_STORE_1_7_7);
  assert.equal(res.status, 200);
  assert.equal(body.amritsar_date, "2026-11-10");
  assert.equal(body.fallback_for, "2026-11-11");
  assert.equal(res.headers.get("X-Hukamnama-Fallback"), "latest");
});

test("the app pattern matches the app's URLSession agents and nothing broader", () => {
  for (const ua of [APP.headers["User-Agent"], APP_EXE.headers["User-Agent"], "Gurbani%20Soul/12 CFNetwork/1.0 Darwin/24.0.0"]) {
    assert.ok(APP_UA.test(ua), ua);
  }
  for (const ua of ["", "curl/8.7.1", "Mozilla/5.0 (iPhone)", "Python-urllib/3.14", "MyApp/1 CFNetwork/3860 Darwin/25",
    "Gurbani%20Soul/1.7.7", "x Gurbani%20Soul/1 CFNetwork/1 Darwin/1", "SGGS/abc CFNetwork/1 Darwin/1"]) {
    assert.ok(!APP_UA.test(ua), ua);
  }
});

test("before publication the app gets the latest published day, under its own date", async () => {
  for (const init of [APP, APP_EXE]) {
    const { res, body } = await get("/v1/hukamnama/today", { BUCKET: bucket(["2026-11-09", "2026-11-10"]) }, BEFORE, init);
    assert.equal(res.status, 200);
    assert.equal(body.amritsar_date, "2026-11-10");          // its own date: never relabelled as today
    assert.equal(body.status, "published");
    assert.equal(body.fallback_for, "2026-11-11");
    assert.deepEqual({ ...body, fallback_for: undefined }, { ...record("2026-11-10"), fallback_for: undefined });
    assert.equal(res.headers.get("X-Hukamnama-Fallback"), "latest");
    assert.equal(res.headers.get("Cache-Control"), "private, no-store");
    assert.equal(res.headers.get("Vary"), "User-Agent");
  }
});

test("every other client keeps the exact pending answer before publication", async () => {
  for (const ua of [undefined, "curl/8.7.1", "Mozilla/5.0", "Python-urllib/3.14", "MyApp/1 CFNetwork/3860 Darwin/25"]) {
    const init = ua ? { headers: { "User-Agent": ua } } : {};
    const { res, body } = await get("/v1/hukamnama/today", { BUCKET: bucket(["2026-11-09", "2026-11-10"]) }, BEFORE, init);
    assert.deepEqual(body, {
      amritsar_date: "2026-11-11", status: "pending", scripture_sha256: FP,
      expected_by: "2026-11-11T00:00:00+00:00", latest: "2026-11-10",
    }, String(ua));
    assert.equal(res.headers.get("X-Hukamnama-Fallback"), null);
    assert.equal(res.headers.get("Cache-Control"), "public, max-age=30");
    assert.equal(res.headers.get("Vary"), "User-Agent");
  }
});

test("once today is published the app gets today's record, with no fallback marker", async () => {
  const { res, body } = await get("/v1/hukamnama/today", { BUCKET: bucket(["2026-11-10", "2026-11-11"]) }, AFTER, APP);
  assert.equal(body.amritsar_date, "2026-11-11");
  assert.equal(body.fallback_for, undefined);
  assert.equal(res.headers.get("X-Hukamnama-Fallback"), null);
  assert.equal(res.headers.get("Cache-Control"), "public, max-age=60");
  assert.equal(res.headers.get("Vary"), "User-Agent");
});

test("the app still gets pending when there is nothing safe to fall back to", async () => {
  const idx = (o) => ({ "v1/hukamnama/index.json": JSON.stringify({ scripture_sha256: FP, days: [], ...o }) });
  const cases = {
    "empty bucket": bucket([]),
    "latest null": bucket([], idx({ latest: null })),
    "paused": bucket(["2026-11-10"], idx({ latest: "2026-11-10", paused: true })),
    "latest file missing": bucket([], idx({ latest: "2026-11-10" })),
    "latest file names another day": bucket([], { ...idx({ latest: "2026-11-10" }), "v1/hukamnama/2026-11-10.json": JSON.stringify(record("2026-11-09")) }),
    "latest file not JSON": bucket([], { ...idx({ latest: "2026-11-10" }), "v1/hukamnama/2026-11-10.json": "{" }),
    "latest malformed": bucket([], idx({ latest: "2026-11-1" })),
    "latest is today": bucket([], idx({ latest: "2026-11-11" })),
    "latest in the future": bucket(["2026-11-12"], idx({ latest: "2026-11-12" })),
  };
  for (const [name, b] of Object.entries(cases)) {
    const { res, body } = await get("/v1/hukamnama/today", { BUCKET: b }, BEFORE, APP);
    assert.equal(res.status, 200, name);
    assert.equal(body.status, "pending", name);
    assert.equal(body.amritsar_date, "2026-11-11", name);
    assert.equal(res.headers.get("X-Hukamnama-Fallback"), null, name);
  }
});

test("dated reads, the list, the index and status are the same for the app", async () => {
  const b = () => ({ BUCKET: bucket(["2026-11-09", "2026-11-10"]) });
  for (const path of ["/v1/hukamnama/2026-11-11", "/v1/hukamnama/2026-11-08", "/v1/hukamnama?limit=1", "/v1/hukamnama/index", "/v1/status"]) {
    const app = await get(path, b(), BEFORE, APP);
    const pub = await get(path, b(), BEFORE);
    assert.deepEqual(app.body, pub.body, path);
    assert.equal(app.res.headers.get("X-Hukamnama-Fallback"), null, path);
    assert.equal(app.res.headers.get("Vary"), null, path);
  }
});

test("LOG_TODAY_UA logs the client name and branch for /today only, never an address", async () => {
  const lines = [];
  const orig = console.log;
  console.log = (s) => lines.push(s);
  try {
    const env = { BUCKET: bucket(["2026-11-10"]), LOG_TODAY_UA: "1" };
    await get("/v1/hukamnama/today", env, BEFORE, { headers: { ...APP.headers, "CF-Connecting-IP": "203.0.113.9" } });
    await get("/v1/hukamnama/today", env, BEFORE, { headers: { "User-Agent": "curl/8.7.1" } });
    await get("/v1/hukamnama/2026-11-10", env, BEFORE, APP);
    await get("/v1/hukamnama/today", { BUCKET: bucket(["2026-11-10"]) }, BEFORE, APP);     // switch off: silent
  } finally {
    console.log = orig;
  }
  assert.equal(lines.length, 2);
  assert.deepEqual(JSON.parse(lines[0]), { route: "today", ua: APP.headers["User-Agent"], fallback: "latest", status: 200 });
  assert.deepEqual(JSON.parse(lines[1]), { route: "today", ua: "curl/8.7.1", fallback: "none", status: 200 });
  assert.ok(!lines.join("").includes("203.0.113.9"));
});

test("a matching If-None-Match on the app's fallback is a 304 that keeps its headers", async () => {
  const env = { BUCKET: bucket(["2026-11-10"]) };
  const first = await get("/v1/hukamnama/today", env, BEFORE, APP);
  const again = await handle(new Request("https://api.gurbanisoul.com/v1/hukamnama/today",
    { headers: { ...APP.headers, "If-None-Match": first.res.headers.get("ETag") } }), env, BEFORE);
  assert.equal(again.status, 304);
  assert.equal(again.headers.get("X-Hukamnama-Fallback"), "latest");
  assert.equal(again.headers.get("Vary"), "User-Agent");
});

// --- recordings -------------------------------------------------------------------------------

const MP3 = new Uint8Array(1000).map((_, i) => i % 251);
const MP3_SHA = "ab12".padEnd(64, "c");
const OLD_SHA = "cd34".padEnd(64, "d");
const FILE = `2026-11-10-${MP3_SHA.slice(0, 16)}.mp3`;
const OLD_FILE = `2026-11-10-${OLD_SHA.slice(0, 16)}.mp3`;
const ROUTE = `/v1/hukamnama/audio/${FILE}`;
const AUDIO_KEY = "v1/hukamnama-audio/index.json";

function audioIndex(over = {}, entry = {}) {
  return JSON.stringify({
    enabled: true,
    days: { "2026-11-10": { file: FILE, bytes: MP3.length, seconds: 296, sha256: MP3_SHA,
      source_url: "https://hs.sgpc.net/hukamnamaaudio/SGPCNET101126.mp3",
      previous: [{ file: OLD_FILE, bytes: MP3.length, sha256: OLD_SHA }], ...entry } },
    ...over,
  });
}

function audioBucket(idx = audioIndex(), days = ["2026-11-09", "2026-11-10", "2026-11-11"], size = MP3.length) {
  const b = bucket(days, idx === null ? {} : { [AUDIO_KEY]: idx });
  const text = b.get;
  b.get = async (key, opts) => {
    if (!key.endsWith(".mp3")) return text(key);
    b.reads.push(key);
    if (![FILE, OLD_FILE].some((f) => key === `v1/hukamnama-audio/${f}`)) return null;
    const { offset, length } = opts?.range ?? { offset: 0, length: MP3.length };
    return { size, body: MP3.slice(offset, offset + length) };
  };
  return b;
}

async function play(headers = {}, env = { BUCKET: audioBucket() }, init = {}, path = ROUTE) {
  const res = await handle(new Request(`https://api.gurbanisoul.com${path}`, { headers, ...init }), env, AFTER);
  return { res, bytes: new Uint8Array(await res.arrayBuffer()) };
}

test("a day with a recording says where it is, and nothing else about the day changes", async () => {
  const plain = (await get("/v1/hukamnama/2026-11-10", { BUCKET: audioBucket(null) })).body;
  const { body } = await get("/v1/hukamnama/2026-11-10", { BUCKET: audioBucket() });
  const { audio, ...rest } = body;
  assert.deepEqual(rest, plain);
  assert.deepEqual(audio, {
    url: `https://api.gurbanisoul.com${ROUTE}`, content_type: "audio/mpeg", duration_seconds: 296, bytes: 1000,
    sha256: MP3_SHA, credit: "Recording: SGPC, Sri Amritsar",
    source_url: "https://hs.sgpc.net/hukamnamaaudio/SGPCNET101126.mp3",
  });
  assert.equal("audio" in (await get("/v1/hukamnama/2026-11-09", { BUCKET: audioBucket() })).body, false);
});

test("the list carries each day's recording, with and without lines, for one more read", async () => {
  for (const q of ["", "&include=lines"]) {
    const b = audioBucket();
    const { body } = await get(`/v1/hukamnama?limit=3${q}`, { BUCKET: b });
    assert.deepEqual(body.items.map((i) => Boolean(i.audio)), [false, true, false]);
    assert.equal(b.reads.length, 5);      // the index, three days, the audio index
  }
});

test("no fault in the audio index costs a reader the text", async () => {
  const wrong = [
    null, "not json", "null", "[]", "{}", JSON.stringify({ enabled: true }), JSON.stringify({ enabled: true, days: [] }),
    audioIndex({ enabled: false }), audioIndex({ enabled: "true" }),
    audioIndex({}, { file: FILE.replace("2026-11-10", "2026-11-09") }),      // another day's file
    audioIndex({}, { file: "../v1/hukamnama/index.json" }), audioIndex({}, { sha256: OLD_SHA }),
    audioIndex({}, { bytes: "1000" }), audioIndex({}, { seconds: 0 }), audioIndex({}, { file: null }),
  ];
  for (const idx of wrong) {
    const { res, body } = await get("/v1/hukamnama/2026-11-10", { BUCKET: audioBucket(idx) });
    assert.equal(res.status, 200, String(idx));
    assert.equal(body.lines.length, 2);
    assert.equal("audio" in body, false, String(idx));
  }
  const b = audioBucket();
  const read = b.get;
  b.get = async (key, o) => { if (key === AUDIO_KEY) throw new Error("storage"); return read(key, o); };
  assert.equal((await get("/v1/hukamnama/2026-11-10", { BUCKET: b })).res.status, 200);
});

test("the whole recording, and the ranges a player asks for", async () => {
  const all = await play();
  assert.equal(all.res.status, 200);
  assert.deepEqual(all.bytes, MP3);
  assert.equal(all.res.headers.get("Content-Type"), "audio/mpeg");
  assert.equal(all.res.headers.get("Accept-Ranges"), "bytes");
  assert.equal(all.res.headers.get("Content-Length"), "1000");
  assert.equal(all.res.headers.get("ETag"), `"${MP3_SHA}"`);
  assert.equal(all.res.headers.get("Cache-Control"), "public, max-age=86400");
  assert.equal(all.res.headers.get("Access-Control-Allow-Origin"), "*");
  for (const [range, from, to] of [["bytes=0-1", 0, 1], ["bytes=0-", 0, 999], ["bytes=400-499", 400, 499],
    ["bytes=990-5000", 990, 999], ["bytes=-10", 990, 999], ["bytes=-5000", 0, 999], ["bytes=999-", 999, 999]]) {
    const { res, bytes } = await play({ Range: range });
    assert.equal(res.status, 206, range);
    assert.equal(res.headers.get("Content-Range"), `bytes ${from}-${to}/1000`);
    assert.equal(res.headers.get("Content-Length"), String(to - from + 1));
    assert.deepEqual(bytes, MP3.slice(from, to + 1), range);
  }
  for (const range of ["bytes=1000-", "bytes=5000-6000", "bytes=-0"]) {
    const { res } = await play({ Range: range });
    assert.equal(res.status, 416, range);
    assert.equal(res.headers.get("Content-Range"), "bytes */1000");
  }
  for (const range of ["bytes=5-2", "bytes=0-1,4-5", "items=0-1", "bytes=-", "nonsense"]) {
    assert.equal((await play({ Range: range })).res.status, 200, range);      // ignored, as RFC 9110 allows
  }
});

test("If-Range, If-None-Match, HEAD and OPTIONS on a recording", async () => {
  const etag = `"${MP3_SHA}"`;
  assert.equal((await play({ Range: "bytes=0-1", "If-Range": etag })).res.status, 206);
  assert.equal((await play({ Range: "bytes=0-1", "If-Range": '"other"' })).res.status, 200);
  const same = await play({ "If-None-Match": etag });
  assert.equal(same.res.status, 304);
  assert.equal(same.bytes.length, 0);
  const b = audioBucket();
  const head = await play({}, { BUCKET: b }, { method: "HEAD" });
  assert.equal(head.res.status, 200);
  assert.equal(head.res.headers.get("Content-Length"), "1000");
  assert.equal(head.bytes.length, 0);
  assert.deepEqual(b.reads, [AUDIO_KEY]);                                      // the file itself is not opened
  const pre = await play({}, { BUCKET: b }, { method: "OPTIONS" });
  assert.equal(pre.res.status, 204);
  assert.match(pre.res.headers.get("Access-Control-Allow-Headers"), /Range/);
  assert.equal((await play({}, { BUCKET: b }, { method: "POST" })).res.status, 405);
});

test("only a file the index names is served: off, withdrawn, unknown and future are 404", async () => {
  for (const [idx, path] of [
    [audioIndex({ enabled: false }), ROUTE], [audioIndex({ days: {} }), ROUTE], [null, ROUTE],
    [audioIndex(), `/v1/hukamnama/audio/2026-11-10-${"0".repeat(16)}.mp3`],
    [audioIndex(), "/v1/hukamnama/audio/"], [audioIndex(), "/v1/hukamnama/audio/index.json"],
    [audioIndex(), "/v1/hukamnama/audio/2026-11-10"], [audioIndex(), `/v1/hukamnama/audio/x/${FILE}`],
    [audioIndex({ days: { "2026-11-12": { file: FILE.replace("11-10", "11-12"), bytes: 1000, seconds: 9, sha256: MP3_SHA } } }),
      ROUTE.replace("11-10", "11-12")],
  ]) {
    const b = audioBucket(idx);
    const { res } = await play({}, { BUCKET: b }, {}, path);
    assert.equal(res.status, 404, `${path} ${idx}`);
    assert.equal(res.headers.get("Cache-Control"), "no-store");
    assert.equal(b.reads.some((k) => k.endsWith(".mp3")), false);
  }
});

test("a replaced recording still plays for whoever is listening to it", async () => {
  const { res } = await play({}, undefined, {}, `/v1/hukamnama/audio/${OLD_FILE}`);
  assert.equal(res.status, 200);
  assert.equal(res.headers.get("ETag"), `"${OLD_SHA}"`);
});

test("a stored file that is not what the index says is an error, not a recording", async () => {
  assert.equal((await play({}, { BUCKET: audioBucket(audioIndex(), undefined, 999) })).res.status, 503);
});

test("recordings have their own rate limit, and work with none bound", async () => {
  const no = { limit: async () => ({ success: false }) };
  const yes = { limit: async () => ({ success: true }) };
  assert.equal((await play({}, { BUCKET: audioBucket(), RATE_LIMITER: no, AUDIO_RATE_LIMITER: yes })).res.status, 200);
  const slow = await play({}, { BUCKET: audioBucket(), RATE_LIMITER: yes, AUDIO_RATE_LIMITER: no });
  assert.equal(slow.res.status, 429);
  assert.equal((await play({}, { BUCKET: audioBucket(), RATE_LIMITER: no })).res.status, 200);
});
