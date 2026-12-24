// sample.mjs — what the Worker answers, for the OpenAPI generator (tools/gen_hukamnama_openapi.py).
//
//   node scripts/sample.mjs <snapshot-dir> < requests.json > responses.json
//
// <snapshot-dir> holds the files the Hukamnama service writes (v1/hukamnama/<date>.json and
// index.json). requests.json is [{ "path": "/v1/hukamnama/today", "now": "2026-11-11T02:00:00Z",
// "method": "GET", "headers": {…} }] ("method" and "headers" optional). Each request goes through the real handler (src/core.js `handle`) with a
// bucket that reads those files, so the generated spec describes what is served, not what
// someone remembers. Every answer with an ETag is asked for again with `If-None-Match` set to it
// (`revalidated`). No network, no dependencies.
import { readFile } from "node:fs/promises";
import path from "node:path";

import { handle } from "../src/core.js";

const root = path.resolve(process.argv[2] ?? "");
const bucket = {
  async get(key, opts) {
    const file = path.resolve(root, key);
    if (!file.startsWith(root + path.sep)) return null;
    try {
      const bytes = await readFile(file);
      const { offset, length } = opts?.range ?? { offset: 0, length: bytes.length };
      return { size: bytes.length, body: bytes.subarray(offset, offset + length), text: async () => bytes.toString("utf8") };
    } catch (e) {
      if (e.code === "ENOENT") return null;
      throw e;
    }
  },
};

let input = "";
for await (const chunk of process.stdin) input += chunk;
const out = [];
for (const r of JSON.parse(input)) {
  const res = await handle(new Request("https://api.gurbanisoul.com" + r.path, { method: r.method ?? "GET", headers: r.headers ?? {} }),
    { BUCKET: bucket }, new Date(r.now));
  const text = await res.text();
  // Ask again with the ETag just served: a 200 must then answer 304 with no body (the spec says so).
  let revalidated = null;
  if (res.headers.has("ETag")) {
    const again = await handle(new Request("https://api.gurbanisoul.com" + r.path,
      { method: r.method ?? "GET", headers: { ...(r.headers ?? {}), "If-None-Match": res.headers.get("ETag") } }),
      { BUCKET: bucket }, new Date(r.now));
    revalidated = { status: again.status, empty: (await again.text()) === "" };
  }
  out.push({
    path: r.path,
    status: res.status,
    cache: res.headers.get("Cache-Control"),
    etag: res.headers.has("ETag"),
    cors: res.headers.get("Access-Control-Allow-Origin"),
    retry_after: res.headers.get("Retry-After"),
    type: res.headers.get("Content-Type"),
    length: res.headers.get("Content-Length"),
    content_range: res.headers.get("Content-Range"),
    revalidated,
    body: text && (res.headers.get("Content-Type") ?? "").startsWith("application/json") ? JSON.parse(text) : null,
  });
}
process.stdout.write(JSON.stringify(out));
