import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { withProductionServers, referenceSchema, PRODUCTION_ORIGIN } from '../reference-specs.mjs';
import { API_REFERENCES, SITE_DIR, REPO_ROOT } from '../paths.mjs';
import path from 'node:path';

test('a relative server becomes the production origin; nothing else in the spec changes', () => {
  const spec = { openapi: '3.1.0', servers: [{ url: '/', description: 'Same origin' }], paths: { '/api/ang/{n}': {} } };
  const out = withProductionServers(spec);
  assert.deepEqual(out.servers, [{ url: 'https://gurbanisoul.com', description: 'Production' }]);
  assert.deepEqual(out.paths, spec.paths);
  assert.equal(spec.servers[0].url, '/', 'the input is not mutated');
});

test('an absolute server is kept as it is', () => {
  const spec = { servers: [{ url: 'https://api.gurbanisoul.com', description: 'The public API.' }] };
  assert.equal(withProductionServers(spec), spec);
});

test('every reference renders with an absolute server; the contract keeps its own', () => {
  for (const ref of API_REFERENCES) {
    const schema = referenceSchema(ref);
    const rendered = JSON.parse(readFileSync(path.join(SITE_DIR, schema), 'utf8'));
    for (const s of rendered.servers) assert.match(s.url, /^https:\/\//, `${ref.base}: ${s.url}`);
    const contract = JSON.parse(readFileSync(path.join(REPO_ROOT, ref.spec), 'utf8'));
    assert.deepEqual(rendered.paths, contract.paths, `${ref.base}: paths unchanged`);
  }
  const kb = JSON.parse(readFileSync(path.join(REPO_ROOT, 'contract/openapi.json'), 'utf8'));
  assert.equal(kb.servers[0].url, '/', 'the try-it widget still reads the relative server');
  assert.equal(PRODUCTION_ORIGIN, 'https://gurbanisoul.com');
});
