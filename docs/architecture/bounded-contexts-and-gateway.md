---
title: "Bounded contexts and the gateway"
description: "How one codebase runs as five contexts, how a process is sliced with SGGS_MODULES, and how the /api routing is generated from the route table and proven on every staging deploy."
covers: "webapp/serve.py#CONTEXT_TABLES, webapp/serve.py#parse_modules, webapp/serve.py#split_mode, webapp/serve.py#readiness, webapp/serve.py#ROUTES, webapp/serve.py#api, webapp/sggs/reader.py#TABLES, webapp/sggs/search.py#TABLES, webapp/sggs/verification.py#TABLES, webapp/sggs/insights.py#TABLES, webapp/sggs/knowledge.py#TABLES, gateway/routes.json, tools/gen_gateway.py, tools/build_api_functions.py, tools/slice_db.py, scripts/ci/verify_functions.py"
sidebar:
  order: 5
verified:
  commit: c5806fdd
  date: "2026-11-22"
---
# Bounded contexts and the gateway

The API is one stdlib module tree, `webapp/sggs/`, factored into five **bounded contexts**. Any
of them can run alone as a service from the same image, and the routing that sends each `/api`
prefix to the right place is generated from the code, never written by hand
([ADR-0010](../adr/0010-services-behind-a-generated-gateway.md),
[ADR-0011](../adr/0011-api-as-functions-in-the-web-project.md)).

![Poster 09 — five bounded contexts, module slicing, and the gateway generated from the code](../diagrams/posters/09-bounded-contexts-and-gateway.svg)

## The contexts and their routes

| Context | Routes (`/api/…`) | Module |
|---|---|---|
| reader | `meta`, `ang`, `shabad`, `health`, `random`, `lines`, `banis`, `bani` | `sggs/reader.py` |
| search | `search`, `word` | `sggs/search.py` |
| verify | `verify` | `sggs/verification.py` |
| insights | `themes/network`, `analytics/*`, `related`, `line_concepts`, `neighbors` | `sggs/insights.py` |
| knowledge | `timing/clock`, `timing/raag`, `timing/divergence`, `forms` | `sggs/knowledge.py` |

No two contexts share a path prefix, so any route can be sent to exactly one service. Each module
declares the tables it reads (`TABLES`); `CONTEXT_TABLES` in `serve.py` collects them and is the
source for the per-service database slices (`make slices`).

## Running one context

```bash
SGGS_MODULES=search SGGS_DB=build/slices/search.sqlite python3 webapp/serve.py
```

`SGGS_MODULES` is `all` by default (the monolith) or a comma list; an unknown name is an error, a
route outside the enabled set is a 404, and startup refuses a database missing any declared table
(`/readyz` reports `ready`, `contexts`, `missing_tables`, `version`, `commit`).

## Routing, generated

`gateway/routes.json` says per environment where `/api` goes. Staging lists all five contexts, so
each has its own Vercel function (`api/svc/<context>`) and `all` catches the rest. Production's
`services` list is empty, so production (every release so far; v1.7.4 went live on 2026-11-22)
answers every path with `all`. The five contexts go live there together in a later release by listing them again
(services-production step 3; held back from 1.4.0 by owner decision 2026-10-11). Setting
`api_platform: render` proxies `/api` back to the Render single API — the rollback. `tools/gen_gateway.py`
combines it with `serve.ROUTES` and writes the rewrites in `frontend/vercel.json`: every prefix of
a routed context and its `/api/v1` twin to its function, everything else to `all` — staging's rules
first, host-conditioned, then production's, host-less. An environment that names `hukamnama_api`
(staging, and production since 1.7.0) also gets eight Hukamnama routes sent to `all`: the
day page, a dated day and a month archive (`/{lang}/hukamnama`, `/{lang}/hukamnama/YYYY-MM-DD`,
`/{lang}/hukamnama/YYYY-MM`), the two feeds, the Hukamnama sitemap, the embed and the home
page's card data (`/hukamnama-card.json`). They are the
only pages a function renders ([the website](website.md)), and `all` is told that environment's
`hukamnama_api` origin. At deploy time `tools/build_api_functions.py` generates the functions themselves;
nothing generated is committed.

## What CI proves

- `gen_gateway.py --check`, run by `webapp/tests/test_gateway.py` in the web tests: the committed
  rewrites equal what the code generates, and the Hukamnama rules match exactly the paths the
  renderers serve.
- `build_api_functions.py --verify-output`: each function bundles only its entry, the API code and
  its own database slice; `all` also holds the Hukamnama page shell of every language, and no
  other function does.
- `X-Service` probes on every staging deploy (`gen_gateway.py --probes staging`): each routed
  context answers its own routes; `/api/nope` falls through to `all`.
- The whole golden contract (<!--fact:contract_records-->311<!--/fact--> records: the seven suites `tools/contract_http.py` replays) replays through the gateway on the staging site.

Reversal is one line: remove a context from `gateway/routes.json` and `all` answers it again on the
next deploy. Production changes only when the move is released through the normal pipeline, and
that release owes the performance gate —
`tools/perf_baseline.py --compare docs/perf/baseline-2026-09.json` from the same vantage, p95
within +10 % per context — besides the data canary
([runbook](../process/runbooks/services-production.md)).
