---
title: "Security and privacy"
description: "The defences at each layer — browser headers, a read-only API with bounded input, an immutable database, the Hukamnama service, CI — what is and is not collected about readers, and the known gaps."
covers: "webapp/serve.py#H, webapp/serve.py#BoundedThreadingHTTPServer, webapp/sggs/core.py#db, webapp/sggs/core.py#_int_str, frontend/vercel.json, frontend/src/pages/[lang]/privacy.astro, .github/workflows/security.yml, services/hukamnama/hukamnama/api.py, services/hukamnama/hukamnama/devices.py, services/hukamnama/hukamnama/approve.py, services/hukamnama-edge/wrangler.toml"
sidebar:
  order: 8
verified:
  commit: 861a8c79
  date: "2026-11-22"
---
# Security and privacy

The system has an unusually small attack surface, by design. It has no accounts and no logins,
and the scripture API takes no request bodies and makes no writes: it answers `GET` requests from
a database it opens read-only. The one part that accepts writes is the Hukamnama service, which
stores a device token for the optional Hukamnama notification ([below](#the-hukamnama-service)). What it must protect is **the integrity of the text** and **the privacy of the
people reading it**. This page lists the defences at each layer, what is collected, and the gaps
that are known and open. To report a vulnerability, follow [SECURITY.md](../../SECURITY.md)
(email, not a public issue).

```mermaid
flowchart TB
    accTitle: Defences at each layer between a reader and the database
    accDescr: In the browser, the site sends a content security policy, frame denial, no referrer, HSTS and a restrictive permissions policy, and escapes all API text. The request reaches the API on the same origin over HTTPS, so there is no CORS. The API accepts only GET, bounds every parameter, cleans full-text queries, parameterises all SQL and returns a generic body for any internal error. SQLite is opened read-only, immutable and query-only, and each context can read only the tables it declares. Beside the request path, CI scans for secrets, audits dependencies and deploys only after the required checks pass.
    b[Browser: CSP, HSTS,<br/>frame denial,<br/>no referrer, escaping]
    b -->|HTTPS, same origin| api[API: GET only,<br/>bounded input,<br/>clean full-text query,<br/>parameterised SQL]
    api --> db[(SQLite: read-only,<br/>immutable, query-only,<br/>declared tables)]
    ci[CI: secret scan,<br/>npm audit, deploys<br/>gated by commit] -.-> api
    class ci side
    classDef side stroke-dasharray: 4 3
```

## The API

The same handler serves every host (`serve.py`, and each Vercel function subclasses it).

| Defence | How | Where |
|---|---|---|
| Read-only by construction | only `do_GET` and `do_HEAD` exist, so there are no request bodies | `serve.py` |
| A database that cannot be written | `mode=ro&immutable=1` and `PRAGMA query_only=ON`; the image makes the file `0444` | `sggs/core.py`, `webapp/Dockerfile` |
| Least privilege per context | each context declares its `TABLES`; a test runs every route under an SQLite authorizer that refuses anything else, and a function will not load if its slice lacks a declared table | `webapp/tests/test_declared_tables.py`, `tools/build_api_functions.py` |
| Bounded input | every integer through `_int()` (at most 12 characters, clamped to a range); search `q` at most 300 characters, `limit` at most 200; a verify claim at most 600 characters; id lists at most 300 | `sggs/core.py`, `sggs/search.py`, `sggs/verification.py` |
| No injection | every value bound with `?`; the only built SQL strings are constant columns and `?` lists; full-text input loses `"` and `*` and each token is quoted; FTS columns come from an allowlist | `sggs/search.py`, [invariants](../engineering/invariants.md) |
| No path traversal | static paths are resolved with `realpath` and must stay under the static root; `%`-encoded input is never decoded | `serve.py` `_resolve_static` |
| No leaks on error | a bad parameter is a 400 with a message the code wrote; anything unexpected is a 500 with the fixed body `{"error": "internal server error"}` and the traceback only in the log | `serve.py` |
| Slow clients | 15-second socket timeout; at most 48 worker threads and a backlog of 128 | `serve.py` |
| Response headers | `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, HSTS, `X-Request-Id`, `X-Service` on every response; one exception, the Hukamnama embed (`/embed/hukamnama`), omits `X-Frame-Options` and sends its own strict CSP | `serve.py` `_sec_headers` |

## The Hukamnama service

The [Hukamnama service](hukamnama.md) (`services/hukamnama/`) is a separate process with its own
state, and its HTTP surface is different from the scripture API's:

| Defence | How | Where |
|---|---|---|
| A small write surface | the reader-facing writes are `PUT` and `DELETE /v1/devices/<token>`; any other `POST` is a 405. The one other write is the owner's one-tap approve (`POST /owner/approve`, `approve.py`): it exists only when `HUKAMNAMA_APPROVE_SECRET` is set (otherwise 404), is rate-limited, accepts only an HMAC-signed request for the exact range the `held_veto` alert carried, re-proves it against the corpus, and only for a day still held automatically within 2 days; its `GET` changes nothing. A registration body is at most 1,024 bytes and is parsed into a fixed shape (APNs environment, mode, schedule, corpus fingerprint, the token it replaces); nothing else is accepted | `api.py`, `devices.py` |
| Nothing about a reader beyond the token | no account, name, time zone, locale or IP address is stored; there is no access log; a token unused for 180 days is pruned; when a device goes, its token leaves the send records too ([how](hukamnama.md#push)), and the APNs client never logs the URL that carries it | `devices.py`, `api.py`, `push.py`, `store.py` |
| Rate limits | reads 120 a minute per client address (a backstop behind the edge), device writes 20 a minute per address; the counters are in memory for one minute. The edge Worker limits public reads to 120 a minute per address too, and requests for the day's recording to 240, counted apart | `api.py`, `devices.py`, `services/hukamnama-edge/wrangler.toml` |
| Reached only through the edge | with `HUKAMNAMA_ORIGIN_REQUIRED=on`, `/v1` answers only requests that carry the edge's `X-Origin-Auth` secret (compared in constant time) and refuses others with 403; `/health` stays open. With a secret set, the client address is taken from the edge's `X-Client-IP` only, so a caller cannot choose its own rate-limit bucket | `api.py` |
| No leaks on error | an unexpected error is a 500 with a fixed body | `api.py` |

Which of these settings production runs with is in [the service runbook](../process/runbooks/hukamnama-service.md).

## The browser

Both sites send their headers from `vercel.json`:

- **Content Security Policy.** `default-src 'self'`, `frame-ancestors 'none'`, `object-src
  'none'`, `base-uri 'self'`. The website allows `'unsafe-inline'` for scripts and styles
  (inline theme and handler code) and one outside origin, the newsletter provider, for
  `connect-src` and `form-action`. The wiki allows inline scripts only by **SHA-256 hash**,
  checked in CI by `npm run check:csp`.
- **The one framable page.** `/embed/hukamnama` exists to be shown inside other sites, so the
  website's header rule excludes that path (`/((?!embed/hukamnama).*)`) and a second rule gives it
  its own set: no `X-Frame-Options`, and `default-src 'none'; style-src 'unsafe-inline'; font-src
  'self'; frame-ancestors *; base-uri 'none'; form-action 'none'`. The document has no script,
  form, button or image and takes nothing from its query string, so there is nothing in it to
  click-jack. A test proves every other path keeps the frame ban, and after each deploy
  `verify_functions.py` reads the live headers of `/`, a Hukamnama page and the embed.
- **Transport and isolation.** HSTS for two years with `includeSubDomains; preload`,
  `Cross-Origin-Opener-Policy: same-origin`, and a `Permissions-Policy` that turns off camera,
  microphone and payment (the website keeps geolocation for its own origin, for the raag clock's
  solar mode).
- **Escaping.** All scripture and API text is escaped by `esc()` before it reaches the page
  ([the website](website.md)).
- **Tests.** `frontend/e2e/csp.spec.ts` loads every route under the enforced policy and expects
  zero violations; the wiki's e2e server sends its production headers to every test.

## CI and the supply chain

- **Deploys only through CI.** Production and staging deploy only from their workflows, after the
  required checks pass on the exact commit, and are verified by the commit the running API
  reports ([ADR-0005](../adr/0005-ci-gated-deploys.md)). The platforms' own Git deployments are
  off.
- **Secrets** live in the `production` and `staging` GitHub Environments (and
  `production-approval` for an optional reviewer). Values are never typed into chat, logs or
  files; one that is pasted anywhere is treated as leaked and rotated
  ([delivery](../engineering/delivery.md)).
- **Least-privilege workflows.** Every workflow declares `permissions:`; most are
  `contents: read`, with `issues: write` only where a workflow files an issue, and
  `contents: write` only for tagging a release.
- **Scans** (`security.yml`): gitleaks on every change (the required `secrets` check), and over
  the whole git history every Monday (known non-secrets listed by fingerprint in `.gitleaksignore`;
  a failing scheduled scan opens an issue);
  the required `deps` check, `npm audit --audit-level=high` for the website and the wiki (dated exceptions only for advisories with no fix, in `scripts/ci/npm-audit-exceptions.json`); bandit, semgrep and actionlint.
  Dependabot proposes npm, Actions and Docker updates weekly.
- **The dataset is fetched only by pin.** `fetch_dataset.py` downloads the exact object named in
  `dataset.lock.json` and checks its SHA-256 and size; `build_api_functions.py --verify-output`
  refuses a build that would publish the database or the API source as static files.

## Privacy

What is and is not collected, as the public [privacy policy](../../frontend/src/pages/[lang]/privacy.astro)
states it (every statement there is checked against the code). The policy is served at
`/en/privacy`, `/pa/privacy` and `/fr/privacy`; English governs, and `/privacy`, the URL in App
Store Connect, redirects permanently to `/en/privacy`:

- **The app** collects nothing about the reader: no accounts, no analytics or third-party SDKs, and
  no network connections except the daily Hukamnama (a token-free read of the day's record) and its
  optional notification, which is off by default. Since 1.7.7 its App Store label lists one item,
  Device ID (the notification token; App Functionality, not linked, not tracking). Location for the
  raag clock is rounded to about 1 km and stays on the device.
- **The Hukamnama notification**, when a reader turns it on, registers with Apple's push service
  and sends the Hukamnama service three things: the device token, when to notify, and which
  edition of the text the app holds. Turning it off deletes the token; an unused token is deleted
  after 180 days. Turning it on and off both pass through Cloudflare (the edge Worker, whose
  code hands them on and stores none of it; the logs Cloudflare and Render keep themselves are an
  account setting, not visible from this repository), and the state backup, where it is on, is kept in Cloudflare R2, tokens
  included. The policy names Render, Cloudflare and Apple for this, and states it in its own item (`#hukamnama-notification`).
- **The Knowledge Base pages** load no analytics and set no cookies. Preferences, reading
  positions, pins and a rounded location (about 1 km) stay in the browser's storage. The raag
  clock asks for location only when the reader presses "Use my location" in solar mode, and
  "Forget location" removes it.
- **The Gurbani Soul pages** on `gurbanisoul.com` use Vercel Web Analytics: cookieless totals of
  page, referrer, country, browser, OS and device type, with a visitor hash discarded daily.
  The same loader counts a few named clicks (elements marked `data-ev`: the home page's
  Hukamnama card and API band, the contribute links and tiers, and the return from a completed
  contribution) with at most one fixed word of data (`source` or `kind`); the policy names them.
  A language chosen in the language switcher is kept in the browser's local storage as `gs_lang`
  (never a cookie, never sent anywhere) and read only by the bare root, to open that language
  again; the policy names it among the browser's stored settings.
- **The API log** is one JSON line per request with the method, the path, the status, the
  duration and the request id. It never records the query string, the IP address or the user
  agent; a test fails if a query string appears
  ([ADR-0009](../adr/0009-production-verification.md)). Hosting providers keep their own standard
  logs.
- **Contributions**, when the Contribute page is on (`CONTRIBUTE_MODE` in `frontend/src/contribute.ts`),
  leave the site for a checkout page run by Stripe; no Stripe code loads before the click, and
  the site never sees card details. The policy's Contributions section appears only in that mode
  ([Contribute and Stripe](../website/contribute.md)).
- **The wiki's "open in ChatGPT / Claude" links** pass only the page's address to that service;
  the wiki records nothing.
- **The newsletter**, when enabled, sends only an email address to Buttondown, with double
  opt-in ([newsletter runbook](../process/runbooks/newsletter.md)).

## Known gaps

These are open and tracked here so nobody mistakes them for guarantees:

- **Static analysis blocks only in part.** The `static-analysis` check, required on `main`, fails
  on actionlint and on a high-severity bandit finding. Lower bandit findings are only reported, and
  semgrep runs with `continue-on-error`. The secret scan (`secrets`) and `npm audit`
  (`deps`) are required checks.
- **Not every Action is pinned to a SHA.** The deploy and docs workflows are; `web-ci`,
  `security`, `e2e` and several others use version tags. (gitleaks itself is a pinned release
  whose SHA-256 is checked before it runs.)
- **The website's CSP allows inline script** (`'unsafe-inline'`), unlike the wiki's hash-based
  policy.
- **No application rate limiting on the scripture API.** It relies on its bounded input and the
  platform's own protection. (The Hukamnama service and its edge Worker do limit, above.)
- **The API container runs as the image's default user** (no `USER` line in the Dockerfile).
  Production runs as Vercel functions; the container is the Render standby.
- **`frontend/e2e/headers.spec.ts` never runs in CI.** It needs `SMOKE_BASE_URL`, which no
  workflow sets, so nothing checks the website's deployed headers.
- **No written threat model** for the web and API.

New risks go into the [risk register](../risk-register.md).
