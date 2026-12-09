// robots.txt keeps crawlers off the /api pass-through (endpoint paths printed by the API reference
// were crawled into 400s, Search Console "Blocked due to other 4xx", 2026-12) without hiding any
// documentation page. The matcher follows Google's rules: '*' is any run, '$' anchors the end, the
// longest matching pattern wins, and Allow wins a tie.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync, statSync } from 'node:fs';
import { join, relative } from 'node:path';

const root = new URL('../..', import.meta.url).pathname;
const rules = readFileSync(join(root, 'public/robots.txt'), 'utf8')
  .split('\n')
  .map((l) => l.replace(/#.*/, '').trim())
  .map((l) => /^(Allow|Disallow):\s*(\S*)$/i.exec(l))
  .filter(Boolean)
  .map(([, kind, pattern]) => ({ allow: kind.toLowerCase() === 'allow', pattern }));

function toRegex(pattern) {
  const anchored = pattern.endsWith('$');
  const body = (anchored ? pattern.slice(0, -1) : pattern)
    .split('*')
    .map((s) => s.replace(/[.+?^${}()|[\]\\]/g, '\\$&'))
    .join('.*');
  return new RegExp('^' + body + (anchored ? '$' : ''));
}

export function allowed(path) {
  let best = null;
  for (const r of rules) {
    if (!r.pattern || !toRegex(r.pattern).test(path)) continue;
    if (!best || r.pattern.length > best.pattern.length || (r.pattern.length === best.pattern.length && r.allow)) best = r;
  }
  return best ? best.allow : true;
}

test('the endpoint paths Search Console reported are kept from crawlers', () => {
  for (const p of ['/api/ang/{n}', '/api/bani/{key}', '/api/shabad/{comp_id}', '/api/forms',
    '/api/analytics/pair', '/api/analytics/theme', '/api/ang/1', '/api/v1/hukamnama/today']) {
    assert.equal(allowed(p), false, p);
  }
});

test('every documentation page stays crawlable, those under /api/ included', () => {
  // the wiki renders the repository's docs/ tree (README.md is a folder's index page)
  const docs = join(root, '../docs');
  const pages = [];
  const walk = (dir) => {
    for (const name of readdirSync(dir)) {
      const full = join(dir, name);
      if (statSync(full).isDirectory()) walk(full);
      else if (/\.mdx?$/.test(name)) {
        const slug = relative(docs, full).replace(/\.mdx?$/, '').replace(/(^|\/)(index|README)$/i, '').toLowerCase();
        pages.push('/' + (slug ? slug + '/' : ''));
      }
    }
  };
  walk(docs);
  assert.ok(pages.some((p) => p.startsWith('/api/')), 'expected pages under /api/');
  // generated reference pages and the site's own files
  pages.push('/api/', '/api/reference/', '/api/reference/operations/ang_n/',
    '/api/hukamnama/reference/operations/today/', '/md/api/quickstart.md', '/llms.txt', '/sitemap-index.xml', '/');
  for (const p of pages) assert.equal(allowed(p), true, p);
});
