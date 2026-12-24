---
title: "Runbook: Hukamnama service"
description: "The Hukamnama service on Render: the staging soak with sending off, its one-time setup, the morning dead-man check, the fetch archive, and what to do when a morning goes wrong."
sidebar:
  order: 6
verified:
  commit: 14c89ad9
  date: "2026-11-12"
---
# Runbook: Hukamnama service

The Hukamnama service (`services/hukamnama/`) locates the daily Hukamnama from Sri Harmandir
Sahib inside the pinned corpus. Before any notification is sent it runs a **14-day soak on
staging with sending off**: it polls SGPC every morning, decides, and keeps every page it saw. The
soak measures the real publish minute and the hs.sgpc.net ↔ sgpc.net lag, and checks that at
least 13 of 14 mornings resolve automatically and correctly against a manual check. Sending is
now on for staging: its `/health` reported `push.sending: true` on 2026-11-12, and a push reached a
TestFlight device on 2026-11-11. Staging reaches TestFlight builds only ([Push](#push-apns)).

The owner's daily decisions (a held day, approve, hold, resend, corrections) are in
[the Hukamnama each morning](hukamnama.md); how the service works is
[the Hukamnama service](../../architecture/hukamnama.md).

## The service on Render

| Setting | Value |
|---|---|
| Name | `sggs-hukamnama-staging` |
| Type, runtime | Web service, Docker |
| Repository, branch | `Algorythmos-AI/sggs-platform`, `integration` |
| Dockerfile, context | `services/hukamnama/Dockerfile`, repository root (`.`) |
| Region | Singapore (closest to Amritsar and to the owner) |
| Plan | **Starter** (always on; a free instance sleeps and would miss the morning) |
| Disk | 1 GB mounted at `/var/data` (state SQLite + fetch archive) |
| Health check path | `/health` |
| Auto-deploy | **Off**. Deploys come only from `hukamnama-deploy.yml`. |
| Environment | The image sets `HUKAMNAMA_DB`, `HUKAMNAMA_STATE`, `HUKAMNAMA_ARCHIVE`. For the R2 backup, set the four values in [State backup](#state-backup-litestream-to-r2); without them the service runs unbacked. |

A service with a disk runs **one instance** and restarts on deploy (a few seconds of downtime).
The freeze in `hukamnama-deploy.yml` keeps deploys out of 23:00–04:30 UTC (04:30–10:00 IST).

Cost: Starter plus the 1 GB disk, about US$7–8 a month.

## One-time setup (owner)

1. `render login` (browser), then `render workspace set` to the Algorythmos workspace.
2. Create the service with the settings above (dashboard, or the CLI command in the PR that
   added this runbook).
3. Copy the service's **Deploy Hook** (Settings → Deploy Hook) into the GitHub environment
   `staging` as `RENDER_DEPLOY_HOOK_HUKAMNAMA_STAGING`. Never paste it into chat or a file.
4. Set the repository variable to the service URL:
   `gh variable set HUKAMNAMA_STAGING_URL --repo Algorythmos-AI/sggs-platform --body https://sggs-hukamnama-staging.onrender.com`
5. Dispatch `hukamnama-deploy` (Actions → hukamnama-deploy → Run) outside the freeze. It
   finishes when `/health.commit` equals the deployed SHA.
6. `api-staging.gurbanisoul.com` is a custom domain on the service (Render → Custom Domains) with a
   Cloudflare CNAME to `sggs-hukamnama-staging.onrender.com`, **DNS only** (grey cloud) so Render
   issues and renews the certificate. TestFlight builds read the Hukamnama from that name. Done
   2026-11-10.
7. Turn on the state backup (next section).

## State backup: Litestream to R2

The decision and audit state (`/var/data/hukamnama-state.sqlite`) is replicated continuously to
the R2 bucket `sggs-hukamnama-staging` (account *Company-Domains*, Asia-Pacific) by
[Litestream](https://litestream.io), pinned in the Dockerfile by version and sha256. The
scripture DB is not backed up (it comes from the dataset pin), and neither is the fetch archive.

`entrypoint.sh` runs the service under `litestream replicate` (`litestream.yml`) when R2
credentials are present, and plainly when they are not. Credentials without the other two values
stop the service at start, so a typo cannot leave it running unbacked.

Render → service → Environment (values typed there only; never in chat, a file or a PR):

| Variable | Value |
|---|---|
| `LITESTREAM_ACCESS_KEY_ID` | Access Key ID of the R2 Account API token `hukamnama-staging-litestream` (Object Read & Write, this bucket only) |
| `LITESTREAM_SECRET_ACCESS_KEY` | its Secret Access Key |
| `HUKAMNAMA_R2_ENDPOINT` | the token page's S3 endpoint, `https://<account id>.r2.cloudflarestorage.com` |
| `HUKAMNAMA_R2_BUCKET` | `sggs-hukamnama-staging` |

Use **Save only**, then deploy with `hukamnama-deploy` outside the freeze. After the deploy, the
service log shows Litestream's `replicating to` line, and objects appear under
`hukamnama-state/` in the bucket within a minute.

**Restore.** A missing state file is restored from R2 before the service starts
(`restore-if-db-not-exists`); an existing file is never overwritten. To restore by hand into a
scratch path and compare: `render ssh <service-id>` →
`litestream restore -config /etc/litestream.yml -integrity-check quick -o /tmp/restored.sqlite /var/data/hukamnama-state.sqlite`.
A rotated or revoked token stops replication but not the service; the log shows the error.

**Device tokens in the backup.** The state includes the push tokens. The service removes a device's
token at once ([Push](../../architecture/hukamnama.md#push)), but the backup keeps earlier copies of
the state until Litestream's retention removes them (`litestream.yml` sets none, so its default
applies). Restoring an older copy can bring a removed token back in its `devices` row: restore the
newest copy, and only when the disk is lost.

## Public snapshot: the bucket the edge Worker reads

Production has it since 16 November 2026; staging does not yet (its bucket did not exist on
24 December 2026; [Staging behind the edge](#staging-behind-the-edge) sets it up). The service can write each published day as a file to an
R2 bucket, which the edge Worker (`services/hukamnama-edge`) serves as the public API. To turn it on
for one service, the owner:

1. Creates the bucket (`hukamnama-public-staging` for staging, `hukamnama-public` for production;
   the names in the Worker's `wrangler.toml`).
2. Creates an R2 API token scoped to **that bucket only**, Object Read & Write. It is a different
   token from the backup's.
3. Adds three values to the service's environment on Render: `HUKAMNAMA_PUBLIC_BUCKET`,
   `HUKAMNAMA_PUBLIC_ACCESS_KEY_ID`, `HUKAMNAMA_PUBLIC_SECRET_ACCESS_KEY`
   (`HUKAMNAMA_R2_ENDPOINT` is already there for the backup). Use the token's S3 Access Key ID and
   Secret, as for Litestream.

With the bucket name set and a key missing, the service refuses to start and names what is
missing. After the next deploy the first poll writes every published day; `public snapshot: wrote N`
in the log confirms it. A failed write is logged (`public snapshot sync failed`) and tried again
after the next poll; it never stops polling or sending. `HUKAMNAMA_MEANING=on` adds the English
translation layer to the files, and removing it takes the layer out on the next poll.

## The recording

Off everywhere as of 24 December 2026; read [ADR-0016](../../adr/0016-hukamnama-audio.md) before turning
it on. Staging first, then production, each in this order:

1. Deploy the edge Worker from `services/hukamnama-edge` (it ignores a missing audio index).
2. Set `HUKAMNAMA_AUDIO=on` in the service's environment on Render. It needs the public bucket above
   and refuses to start without it.
3. `python3 -m hukamnama audio status` lists what is kept. The log says `audio <date>: stored`. The
   archive fills in newest first, about one day a minute.
4. Check the two answers a player depends on, against that environment's Worker (for staging, set
   `API` to the address `wrangler deploy` printed): `206` with `content-range: bytes 0-1/<size>`, then
   `200` with the whole size in `content-length`.

   ```bash
   API=https://api.gurbanisoul.com
   URL=$(curl -s "$API/v1/hukamnama?limit=1" | python3 -c 'import json,sys; print(json.load(sys.stdin)["items"][0]["audio"]["url"])')
   curl -s -D - -o /dev/null -r 0-1 "$URL"
   curl -sI "$URL"
   ```

Only the Worker adds the `audio` block. The service's own `/v1/hukamnama/…`, which TestFlight builds on
staging read directly, never carries it.

To take recordings away:

| Want | Do |
|---|---|
| One day gone | `python3 -m hukamnama audio hide <date> --by <name> --reason "<why>"` deletes its files; `audio show` allows it again |
| All of it off | `HUKAMNAMA_AUDIO=off` on Render. After the restart no answer names a recording and none is served |
| Every copy deleted | Off first, then `python3 -m hukamnama audio delete-all --by <name> --reason "<why>"` |

A player may keep a file it already has for up to a day.

## Staging behind the edge

**Not done yet.** Today `api-staging.gurbanisoul.com` points straight at the service, so test builds
never see a recording. These steps, all the owner's, put the staging Worker in front of it, as in
production. Test builds and the staging website keep the same address. Do it outside 05:00–14:00 IST:
between steps 7 and 8 the address answers nothing for a few minutes, and the service deploys refuse
to run in their morning freeze.

Nothing a reader uses changes before step 7, and production is not touched at any step.

1. Create the bucket, and check that the list now shows it:

   ```bash
   cd services/hukamnama-edge && npx wrangler r2 bucket create hukamnama-public-staging
   ```

2. Cloudflare → R2 → API tokens: create a token for **that bucket only**, Object Read & Write.
3. Deploy the staging Worker from an up-to-date `integration` checkout. It prints its own
   `workers.dev` address: that is `EDGE` below. Never leave out `--env staging`, which would deploy to
   production.

   ```bash
   cd services/hukamnama-edge && npx wrangler deploy --env staging
   ```

4. Render → `sggs-hukamnama-staging` → Environment: add `HUKAMNAMA_ORIGIN_SECRET` with **Generate**
   and copy the value, but do not save yet. Give the Worker the same value at the prompt:

   ```bash
   cd services/hukamnama-edge && npx wrangler secret put ORIGIN_SECRET --env staging
   ```

5. In the same Render form add `HUKAMNAMA_PUBLIC_BUCKET` = `hukamnama-public-staging`,
   `HUKAMNAMA_PUBLIC_ACCESS_KEY_ID` and `HUKAMNAMA_PUBLIC_SECRET_ACCESS_KEY` (the token of step 2).
   Leave `HUKAMNAMA_ORIGIN_REQUIRED` unset: the staging checks in CI read the service directly.
   Choose **Save only**, then dispatch `hukamnama-deploy`. The log says `public snapshot: wrote N`
   after the first poll.
6. Compare the Worker with the service **before** moving the address. Both lines must be the same, and
   the last must be `True`:

   ```bash
   EDGE=https://<the address step 3 printed>
   for h in https://sggs-hukamnama-staging.onrender.com "$EDGE"; do
     curl -s "$h/v1/hukamnama/index" | python3 -c 'import json,sys; d=json.load(sys.stdin)["days"]; print(len(d), d[0]["amritsar_date"], d[0]["range_sha256"])'
   done
   curl -s "$EDGE/health" | python3 -c 'import json,sys; print(json.load(sys.stdin)["ok"])'
   ```

7. Cloudflare → `gurbanisoul.com` → DNS: note the `api-staging` CNAME as it is, then delete it. A
   Custom Domain cannot be added while it exists. Leave the custom domain in Render: undoing needs it.
8. Cloudflare → Workers → `hukamnama-edge-staging` → Settings → Domains & Routes → add the Custom
   Domain `api-staging.gurbanisoul.com`.
9. When `https://api-staging.gurbanisoul.com/v1/status` answers 200 (the service alone answers 404
   there), check that `/health` answers there too. Then, on a phone with a TestFlight build, turn the
   Hukamnama notification off and on again: `/health` must count one device fewer, then one more. That
   proves the device route through the Worker.
10. Turn on the recording: [The recording](#the-recording), from its step 2.

**To undo**, from any step after 7: remove the Custom Domain from the Worker, then add the CNAME back
(`api-staging` → `sggs-hukamnama-staging.onrender.com`, **DNS only**). The service never stopped
answering behind it. The recording alone goes off with `HUKAMNAMA_AUDIO=off`.

Afterwards, change the three places in this page that describe staging as unprotected: step 6 of the
one-time setup, the table below, and the note that staging never carries `audio`.

## Behind the edge: whose address a request is limited by

The device routes and every read are rate-limited per client address (writes 20 a minute, reads
120 a minute, each with its own budget; a connection idle for 15 seconds is dropped). Which address
that is depends on two settings:

| Setting | Effect |
|---|---|
| neither (staging today) | the first `X-Forwarded-For` entry, as Render's proxy sets it |
| `HUKAMNAMA_ORIGIN_SECRET` | only a request carrying the same value in `X-Origin-Auth` may name its address (`X-Client-IP`, set by the edge Worker from what Cloudflare saw); any other request is limited by its socket's own address, so a caller cannot pick a bucket by sending a header |
| `HUKAMNAMA_ORIGIN_REQUIRED=on` as well | `/v1/*` answers `403` to anything that did not come through the edge; `/health` stays open for Render and the dead-man check |

Set the same secret on the Worker (`npx wrangler secret put ORIGIN_SECRET`) and on Render, the
Worker first. Turn `HUKAMNAMA_ORIGIN_REQUIRED` on only when every caller goes through the edge:
the iOS app and the website's page function call this host directly on staging today. Required
without a secret refuses everyone.

## Every morning (automatic)

- The poller runs every minute 05:00–09:00 IST, then every 10 minutes until 14:00 IST.
- The two services watch each other (`HUKAMNAMA_PEER_URL`, `peer.py`): every 5 minutes from
  05:15 to 14:15 IST each reads the other's `/health`, and after 3 failed checks in a row it sends
  a `peer_down` phone alert, once a day. This is the timely dead-man check.
- `hukamnama-deadman.yml` is the backstop, for staging and production: it checks `/health` at
  05:37, 07:17 and 14:23 IST *as scheduled*. GitHub's cron ran it 6-9 h late every day in
  November 2026, so do not rely on its times. On a problem it opens one issue per Amritsar date
  and service (later runs comment on it). It never restarts anything.
- Each distinct page fetched is kept at `/var/data/archive/<amritsar date>/` (gzip) with an
  `index.ndjson` of every fetch. Day folders older than 60 days are pruned.

## The morning check (automatic)

`hukamnama-morning.yml` runs at 07:15 and 10:00 IST. From outside it reads what a visitor reads
(the page in English, Punjabi and French, the JSON feed's newest entry, the embed), hashes the
Gurmukhi lines each one shows and compares that with the `range_sha256` the API published for the
date shown. Once the API has published today's Hukamnama, every surface must show today's. A
mismatch opens one issue per Amritsar date, and later runs comment on it.

It is silent until its variables are set (repository variables):

| Environment | Variables |
|---|---|
| staging | `HUKAMNAMA_STAGING_SITE_URL` (the staging site's origin); the API is `HUKAMNAMA_STAGING_URL` |
| production | `HUKAMNAMA_PROD_SITE_URL` and `HUKAMNAMA_PROD_API_URL` |

Run it by hand: `python3 scripts/ci/hukamnama_morning.py <site origin> <api origin>`.

## Production deploys (owner, by hand)

Production never deploys on a push. After a release, dispatch `hukamnama-deploy-production` with
the release tag:

```bash
gh workflow run hukamnama-deploy-production.yml --repo Algorythmos-AI/sggs-platform --ref main -f tag=v1.7.0
```

Write the real tag in place of `v1.7.0` (`gh release list` shows the latest). `--ref main` is
required: the `production` environment only accepts runs from `main`, so a run dispatched from
`integration` is rejected before its first step. That also means the workflow can be used only
once a release has carried it to `main`.

It refuses a tag that is not `vX.Y.Z` on `main`, runs the service's tests on the tag, and then,
before asking Render for anything, proves every day the running service has published against the
database the tag pins. If a dataset bump moved or changed a published day's lines the run stops
with the day named: correct or re-approve that day on the running service first. For the very
first deploy, when there is no service to read, add `-f first_deploy=true`.

Setup, once: the Render service with auto-deploy off, its deploy hook as the secret
`RENDER_DEPLOY_HOOK_HUKAMNAMA_PROD` in the `production` environment, and the repository variable
`HUKAMNAMA_PROD_URL`. If the service refuses direct calls (`HUKAMNAMA_ORIGIN_REQUIRED=on`), also
set `HUKAMNAMA_PROD_READ_URL` to the public API origin, where its published days can be read.

The staging deploy runs the same proof on every push.

## Looking at the soak

```bash
curl -s https://sggs-hukamnama-staging.onrender.com/health | python3 -m json.tool
curl -s https://sggs-hukamnama-staging.onrender.com/v1/hukamnama?limit=14 | python3 -m json.tool
render ssh <service-id>              # then: ls /var/data/archive; python -m hukamnama show 2026-11-10
```

Copy a day's archive off the box for the replay tests with
`render ssh <service-id> -- tar -C /var/data/archive -czf - 2026-11-10 > hk-2026-11-10.tgz`.

## Phone alerts (ntfy)

A held day only reaches readers once you approve it, so every new alert is posted to your phone
the moment the service raises it, through [ntfy](https://ntfy.sh) (free app, no account). A hold, a
closed window with nothing published, a stopped push or a failed dead-man check is **urgent**
(sounds through the lock screen and Focus, if you allow it); a late or changed page is **high**.
Each alert says what happened, what readers see, and the command to run; tapping it opens this
runbook. It carries the date, Ang and reason only, never a device token or reader data.

Setup, once per environment:

1. Make a topic name that nobody can guess (it is the secret: whoever knows it can read the
   alerts): `python3 -c "import secrets; print('hk-' + secrets.token_urlsafe(18))"`.
2. In the ntfy iPhone app: **+** → that topic on `ntfy.sh` → subscribe. In iOS Settings → ntfy,
   allow notifications; to let urgent alerts through Sleep, add ntfy to the Focus's allowed apps.
3. Render → the service → Environment: `HUKAMNAMA_ALERT_NTFY_URL = https://ntfy.sh/<topic>` and
   `HUKAMNAMA_ENV = staging` (or `production`). A malformed value stops the service from starting,
   as a half-configured backup does.
4. GitHub → Settings → Secrets → Actions: the same URL as `HUKAMNAMA_ALERT_NTFY_URL`, for the
   dead-man check (it alerts when the service itself is down and cannot post).
5. Test: `printf 'test alert' | HUKAMNAMA_ALERT_NTFY_URL=https://ntfy.sh/<topic> HUKAMNAMA_ENV=staging
   PYTHONPATH=services/hukamnama python3 -m hukamnama.alerts 2026-11-16 deadman` — your phone
   should ring within seconds.

Unset, the service runs as before, without phone alerts; the dead-man issue stays the record.

## One-tap approve from the alert (held_veto)

A `held_veto` day is one where hs.sgpc.net's page already equals an exact run of corpus lines and
only sgpc.net's home-page marquee disagreed (13, 20 and 21 Nov 2026 were held because of how
sgpc.net spelled the weekday). With `HUKAMNAMA_APPROVE_SECRET` set on the service, its phone alert
names that run (lines, Ang, line count) and carries two buttons:

- **Approve**: an ntfy `http` action that POSTs the signed request to `<service>/owner/approve`.
- **Review**: opens the same request as a page showing the corpus opening line and one
  "Approve and publish" button (use it where the ntfy app does not run `http` actions).

At the tap the service re-proves everything: the HMAC signature (over the day, the range, its
`range_sha256` and the corpus fingerprint), that the day is still held by `auto`, that the range
is the one stored with the hold, and that the range rebuilt from the corpus has the same
`range_sha256`. Only then does it publish, audited as `owner (phone alert)`, and the push follows.
A `held_no_match` day never gets a button, and nor does a day the owner already decided, a day
older than 2 days, or a range from before a dataset bump. Use the shell for those.

Setup (owner, once per service): Render → Environment → add `HUKAMNAMA_APPROVE_SECRET` with a long
random value (for example the output of `openssl rand -hex 32`, pasted straight into the dashboard,
never into a chat or a file). Choose **Save only**, then deploy. The buttons call the service's own
Render URL (`RENDER_EXTERNAL_URL`), not the edge.

## When a morning goes wrong

| Symptom | Action |
|---|---|
| Issue: the poller is stale / unreachable | Render dashboard → service → Logs and Events. Restart the service; state is on the disk. |
| Issue: nothing by 07:00 IST | Open hs.sgpc.net. If SGPC is late, nothing to do. If it is up, look at `/health` alerts. |
| `published_variant` | The day **is** published (`decided_by = auto-variant`): SGPC's page differed from one corpus run only in one or two vowel signs, so the corpus run was served (never SGPC's spelling). The alert names each word (source vs corpus, with the line id) and the range; `python -m hukamnama show <date>` prints the same `reason`. Read the range against the Granth. If it is right, nothing to do. If not: `correct <date> --first-line … --last-line … --by <you> --reason "…"` (and `resend` if phones should be told). The dead-man check treats it as info and opens no issue. Example: 2026-12-06, Ang 722, SGPC wrote `ਐਸੇ` for the corpus's `ਐਸੈ` (lines 31072-31092). |
| `held_no_match` / `held_veto` | Check the day by hand against the corpus, then `python -m hukamnama approve …` or `hold …` over `render ssh` (both are audited). A `held_no_match` alert names the nearest corpus run and the differing words when one run is that close (≤3 words). Confirm the difference is the source's, not ours (the corpus is PDF-proven; compare ShabadOS too), then approve that range, adding the heading line before it if the page printed one: `approve <date> --first-line <first> --last-line <last> --by <you> --reason "SGPC page variant: <word>"`. Since C1 a one-or-two vowel-sign difference with one unambiguous run publishes by itself (`published_variant`, above); a `held_no_match` now means more than that: a consonant, tippi/bindi/addak or independent-vowel change, three or more words, a missing or extra line, a second run that close, or a page that ends mid-composition. |
| `hs_layout_changed` / `hs_parse_failing` | SGPC changed its page. Save the archive for that day, fix the parser in a PR, add the page as a fixture. A "not Unicode Gurmukhi" error names the Latin letter(s) and their place; SGPC's own archive record for a day (`POST https://hs.sgpc.net/hssearchhukmanamaTestCalender.php` with `selected_date=YYYY-MM-DD`) shows the text when the service archive is out of reach. |
| A published day is the wrong shabad | `python -m hukamnama correct <date> --first-line <first> --last-line <last> --by <you> --reason "…"`. The day keeps its first publication time and gains `corrected_at`; the public files, the feeds (as an updated entry) and the pages follow within one poll interval (up to ten minutes when idle). When the CDN purge is configured (`HUKAMNAMA_VERCEL_PURGE_TOKEN`, `HUKAMNAMA_VERCEL_PROJECT`, `HUKAMNAMA_VERCEL_TEAM` on the service), the same sync deletes the `hukamnama` cache tag from Vercel's CDN, so the pages, feeds, embed and sitemap re-render from the corrected answer; without it a past day's page can stay cached for up to a day. A failed purge raises `cdn_purge_failed` and never stops publishing. The API host needs no purge: Cloudflare does not cache the Worker's answers. It sends no push: run `resend` as well if the phones should be told. Only a published day can be corrected; use `approve` for a held one. |
| Something is badly wrong and nothing should be shown | `python -m hukamnama pause --by <you> --reason "…"`. Within one poll interval every day reads as pending, the public files are removed and nothing is sent; `/health` and `/v1/status` say `paused`. The poller keeps deciding days, so `python -m hukamnama resume --by <you> --reason "…"` restores everything. Both are audited. |
| Service refuses to start: published days no longer prove | A dataset bump changed the corpus. At start the service proves every published day in the new corpus (same line ids, same `range_sha256`) and, when all prove, re-pins them and carries on (audited as `repin`). It refuses only when a day does not prove, and names it. Fix each named day with `correct` (or `hold`), then `python -m hukamnama repin` to confirm, and restart. The deploy workflows run the same proof before deploying, so this should be caught there first. Never delete the state file to get past it. |

## Push (APNs)

Sending is off unless the service has `HUKAMNAMA_SEND=on`. To turn it on (owner, once per service):

1. **APNs Auth Key:** Apple Developer → Certificates, Identifiers & Profiles → Keys → **+**,
   name it `Gurbani Soul push`, tick **Apple Push Notifications service (APNs)**, choose
   **Sandbox & Production**, and download the `.p8` once. It is not the App Store Connect API key.
2. **Render → service → Environment → Secret Files:** add `apns.p8` with the file's contents
   (paste it into the dashboard; never into chat, a ticket or the repository).
3. **Environment variables:** `HUKAMNAMA_APNS_KEY_FILE=/etc/secrets/apns.p8`,
   `HUKAMNAMA_APNS_KEY_ID=<the key's 10-character ID>`, `HUKAMNAMA_APNS_TEAM_ID=<team id>`, then
   `HUKAMNAMA_SEND=on`. **Save only**, then dispatch `hukamnama-deploy` outside the freeze.
4. Check `/health`: `push.sending` is `true`. If the key is missing or unusable the service
   refuses to start (Render keeps the previous instance running and shows the error in Logs).

Which phones a service reaches is decided by the app build: TestFlight builds register with
**staging** (`api-staging.gurbanisoul.com`), App Store builds with **production**
(`api.gurbanisoul.com`). So staging only ever pushes to TestFlight testers.

Every morning after publishing, `/health.push.today` shows the send states. Alerts:
`push_breaker` (more than 5% of the first results were 4xx; the run stopped and nothing was
deleted: check the key, topic and environment, then `resend`, which clears the breaker and is
audited), `push_auth_failed` (403: the key was revoked or the IDs are wrong; the day pauses for
20 minutes and resumes by itself, the queued devices are not lost), `push_payload_too_large`
(also a 20-minute pause), `device_flood` (the new-device cap was
hit). To push a corrected day again: `python -m hukamnama resend <date> --by <you> --reason "…"`.

## The iOS 1.7.7 stopgap on the edge (2026-12-03)

iOS 1.7.7 showed "Not yet published" with nothing to read from 00:00 IST until the day was
published (Australian mornings, UK evenings), because it ignores `pending.latest`. The edge Worker
now answers the app's own `/today` requests in that window with the latest published day, under
its own date (`services/hukamnama-edge/README.md`). It needs nothing on the service.

- Deploy it like any Worker change (by hand, `npx wrangler deploy` or the dashboard editor);
  keep a copy of the live bundle first, so a rollback is one paste.
- To confirm the app's `User-Agent`, set the plain variable `LOG_TODAY_UA=1`, relaunch the app,
  read the Worker's live logs, then remove the variable.
- Deployed 2026-12-03 (Worker version `ad1e59d5`; the pre-stopgap version is `54627d41`, the
  `wrangler rollback` target). Confirmed the same day with an App Store 1.7.7 install: it sent
  `Gurbani%20Soul/1 CFNetwork/3896.200.61 Darwin/27.2.0` and took the fallback. That agent is pinned
  in `test/core.test.mjs`. A developer-built app talks to staging, which is not behind the Worker,
  so only a store or TestFlight-appstore install can confirm this.
- Remove the stopgap (and `APP_UA`) once iOS 1.7.7 is no longer in use.

## Not yet

The R2 copy of the fetch archive.
