import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { originOf } from "../src/core.js";

// wrangler.toml, read just far enough: which [table] or [[table]] each `key = value` line is under.
const text = readFileSync(new URL("../wrangler.toml", import.meta.url), "utf8");
const tables = [];
let at = { table: "", values: {} };
tables.push(at);
for (const raw of text.split("\n")) {
  const line = raw.trim();
  if (line === "" || line.startsWith("#")) continue;
  const head = /^\[\[?([\w.]+)\]\]?$/.exec(line);
  if (head) {
    at = { table: head[1], values: {} };
    tables.push(at);
    continue;
  }
  const kv = /^(\w+)\s*=\s*(.+)$/.exec(line);
  assert.ok(kv, `wrangler.toml line not understood by this test: ${line}`);
  at.values[kv[1]] = kv[2].replace(/^"(.*)"$/, "$1");
}
const all = (name) => tables.filter((t) => t.table === name).map((t) => t.values);
const one = (name) => all(name)[0] ?? {};

test("staging has every variable, rate limit and bucket production has", () => {
  assert.deepEqual(Object.keys(one("env.staging.vars")).sort(), Object.keys(one("vars")).sort());
  const limits = (name) => all(name).map((l) => [l.name, l.simple]).sort();
  assert.ok(limits("ratelimits").length > 0);
  assert.deepEqual(limits("env.staging.ratelimits"), limits("ratelimits"));
  const buckets = (name) => all(name).map((b) => b.binding).sort();
  assert.ok(buckets("r2_buckets").length > 0);
  assert.deepEqual(buckets("env.staging.r2_buckets"), buckets("r2_buckets"));
});

test("a kind of binding added for production must be added for staging", () => {
  const kinds = new Set(tables.map((t) => t.table).filter((t) => t !== "" && !t.startsWith("env")));
  for (const k of kinds) assert.ok(all(`env.staging.${k}`).length > 0, `[env.staging.${k}] is missing`);
});

test("staging shares nothing with production", () => {
  const origin = one("env.staging.vars").ORIGIN_URL;
  assert.equal(originOf(origin), origin);
  assert.notEqual(origin, one("vars").ORIGIN_URL);
  assert.notEqual(one("env.staging").name, one("").name);
  const ids = [...all("ratelimits"), ...all("env.staging.ratelimits")].map((l) => l.namespace_id);
  assert.equal(new Set(ids).size, ids.length, "a shared namespace would count both environments together");
  const names = [...all("r2_buckets"), ...all("env.staging.r2_buckets")].map((b) => b.bucket_name);
  assert.equal(new Set(names).size, names.length);
});

test("no deploy from this file can take over a hostname", () => {
  assert.doesNotMatch(text, /^\s*(routes?|custom_domain)\s*=|^\s*\[\[?[\w.]*routes?\]\]?/m);
});
