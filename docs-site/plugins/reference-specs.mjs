// The spec each generated API reference renders from. starlight-openapi builds every request
// snippet from the spec's first server, and a relative server ("/") comes out as
// https://example.com. contract/openapi.json keeps "/" on purpose: the try-it widget
// (remark-api-try) reads it and calls this site's own /api pass-through, which the CSP requires.
// So the reference renders from a copy whose relative servers point at the production origin;
// the contract itself is never changed.
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import path from 'node:path';
import { SITE_DIR, REPO_ROOT } from './paths.mjs';

/** Where the Knowledge Base API is served in production (the quickstart's host). */
export const PRODUCTION_ORIGIN = 'https://gurbanisoul.com';

const isAbsolute = (url) => /^[a-z][a-z\d+.-]*:\/\//i.test(url) || String(url).startsWith('//');

/** The spec with every relative server resolved against the production origin. */
export function withProductionServers(spec, origin = PRODUCTION_ORIGIN) {
  const servers = spec.servers ?? [];
  if (servers.every((s) => isAbsolute(s.url ?? ''))) return spec;
  return {
    ...spec,
    servers: servers.map((s) => (isAbsolute(s.url ?? '') ? s : {
      ...s,
      url: new URL(s.url || '/', origin).toString().replace(/\/$/, ''),
      description: 'Production',
    })),
  };
}

/** The schema path to hand starlight-openapi for one API_REFERENCES entry (relative to the site). */
export function referenceSchema(ref) {
  const spec = JSON.parse(readFileSync(path.join(REPO_ROOT, ref.spec), 'utf8'));
  const rendered = withProductionServers(spec);
  if (rendered === spec) return `../${ref.spec}`;
  const out = path.join(SITE_DIR, '.astro', 'openapi', `${ref.base.replaceAll('/', '-')}.json`);
  mkdirSync(path.dirname(out), { recursive: true });
  writeFileSync(out, JSON.stringify(rendered, null, 1) + '\n');
  return path.relative(SITE_DIR, out);
}
