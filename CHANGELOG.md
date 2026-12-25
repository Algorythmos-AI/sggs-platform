# Changelog — SGGS Knowledge Base

The format below (newest first) follows [Keep a Changelog](https://keepachangelog.com);
entries prior to v1.1.0 are the project's original prose style and are preserved verbatim.

## [1.7.14] — 2026-12-25

The release that stops the Hukamnama service holding a correct day, and removes a phone's token everywhere when its reader turns the notification off. No scripture, corpus or dataset change. The website release does not deploy the Hukamnama service: its fixes go live when `hukamnama-deploy-production` is dispatched with this tag.

### Fixed
- **Two false holds** (#531): 13 December (Ang 634) and 16 December (Ang 608) were held although the shabad was right, because of how sgpc.net's marquee printed its last words and two vowel signs. Both mornings are now replayed as tests. What is published is still only the corpus text, and no other difference is tolerated. A hold now names the word that really differs, and nothing is raised falsely while hs.sgpc.net is down.
- **A device's token is removed everywhere when it goes** (#528): turning the notification off, a rotated token, Apple's "gone" answer and the 180-day clean-up used to leave it on finished send records and in one library's log line. Tokens left by older versions are cleared at the next start. A phone that registers again after Apple's answer is kept.
- **Quote checking** (#536): a line printed on more than one Ang now matches on any of them; a correct Ang could be reported as a mismatch.
- **Checks that could not fail** (#536): the pull-request watcher passed when it could not read the checks, and the Python security scan looked in a folder that does not exist.
- **Two false alarms** (#537): the scripture check no longer reports a difference when Render's bot protection answers instead of the standby (the public site must still be proven on every run), and three proven non-secrets are listed for the weekly secret scan.

### Security
- **Six advisories** (#530): `domutils`, `es-toolkit` and `parse5` updated in the website and docs builds.

### Added
- **The day's recording, switched off in production** (#532, #533): the Hukamnama service can keep SGPC's recording of each published day and the edge Worker can serve it as an optional `audio` block. It is on in staging only; production answers are unchanged until the owner turns it on (ADR-0016).

### Docs
- **Wiki** (#534, #538): staging behind its Worker; six pages re-read against the code, including production sending pushes and the Hukamnama being in the App Store app since 1.7.7.

## [1.7.13] — 2026-12-09

The release that ships two crawler fixes and a docs fix to production. No scripture, corpus or dataset change, and no change to any endpoint or the API contract.

### Fixed
- **The bare `api.gurbanisoul.com`** (#514): `GET`/`HEAD /` now answers `301` to the Developers page instead of a JSON 404 (Search Console's one "Not found"). Every other unknown path stays 404. Already live since 2026-12-09: the edge Worker is deployed by hand, not by this pipeline (version `e7359f03`).
- **Docs crawl errors** (#515): Googlebot pulled endpoint paths such as `/api/ang/{n}` from the try-it widget on docs `/api/` and got 400s from the API pass-through (six "Blocked due to other 4xx" entries). The docs `robots.txt` now keeps crawlers off `/api/` endpoints and still allows every documentation page, all of which end in `/`.
- **API reference snippets** (#516) call `https://gurbanisoul.com/api/...` instead of `https://example.com/...`. The reference renders from a copy of the spec with the production server; `contract/openapi.json` keeps its relative server, which the try-it widget needs.

## [1.7.12] — 2026-12-09

The release that tells every Hukamnama reader the API is free, and gives search engines a sitemap of the API pages. No scripture, corpus or dataset change, and no change to any endpoint.

### Added
- **`/sitemap-api.xml`** (#511): the free-API pages (the Developers page in en/pa/fr and the Learn article on the hash), a subset of `/sitemap.xml`, so Search Console can report on them by themselves. It lists pages, never API endpoints; `robots.txt` names it on the Hukamnama launch switch. A repository gate keeps it a subset with exactly these pages.

### Changed
- **Every Hukamnama page** (#511), whether today's, a past day or a month, ends with "A free Hukamnama API · No key · No account · Read the API docs →", linking the Developers page. The line sits outside the shabad and reuses the reviewed home-page strings.
- **Developers page title** (#511): "A free Hukamnama API · Gurbani Soul" (pa/fr signed off by the owner 2026-12-09). The sitemap builder is shared, and `/sitemap.xml` is byte-identical apart from the Developers page date.

## [1.7.11] — 2026-12-09

The release that lets API directories describe the Hukamnama API from what we publish ourselves. No scripture, corpus or dataset change, and no change to any endpoint.

### Added
- **`/apis.json`** (#507): an APIs.json 0.23 index of the public Hukamnama API (spec, docs, quick start, reference, changelog, terms, privacy, support). Every link is an https gurbanisoul.com page; a repository test keeps origin hosts, owner routes and personal names out of it.

### Changed
- **Hukamnama OpenAPI description** (#507): names a contact (support@gurbanisoul.com and the developers page), links the terms of use as the licence (no SPDX identifier is claimed), adds a summary and the docs link, and documents `304 Not Modified` on every route. The generator now proves each ETag'd answer revalidates to an empty 304. Contract version stays 1.0.0.
- **Developers docs** (#505): the Python snippets send a User-Agent, and the API host no longer blocks Python's default client (a host-scoped Cloudflare rule; known issue C2 closed).
- **Wiki:** weekly refresh and sibling docs pins (#501, #504, #506).

## [1.7.10] — 2026-12-07

The release that lets the Hukamnama service publish a day on its own when SGPC's page differs from the Granth by a vowel sign. No scripture, corpus or dataset change.

### Changed
- **Hukamnama: one-matra source variants publish from the corpus** (#498): a day that hs.sgpc.net prints with one or two vowel-sign differences (6 Dec 2026: ਐਸੇ for ਐਸੈ) used to wait for the owner's manual approval. It now publishes when the page has the same word count, at most 2 words differ (1 under 40 words, none under 20), each only in a vowel sign, exactly one shabad comes that close in the Ang window, and the usual composition-end and heading rules hold. Only the verbatim corpus lines are served; the day is recorded as `auto-variant` with every differing word in its reason, and the owner gets a `published_variant` alert. The sgpc.net check still runs. Push and the public `/v1` API are unchanged.
- **Wiki:** sibling docs pins bumped (#494, #497).

### Data

## [1.7.9] — 2026-12-06

The release that puts today's Hukamnama and the free Hukamnama API on the home page's first screen, improves search basics, and adds gentle contribution asks. No scripture, corpus or dataset change.

### Added
- **Today's Hukamnama in the home page's hero** (#491): a card with a Darbar Sahib photo, linking to the day and to the API page. It fills itself from the new same-origin `/hukamnama-card.json` with the day's date, Ang and opening line, read from the server's corpus after the whole range hashes to the published `range_sha256`. Before the morning's publication it shows the latest day under its own date. If the day can't be proven, the card stays a plain link. The old section-7b strip is gone.
- **"A free Hukamnama API" band** on the home page: a `curl` line (text only, never fetched) and links to the API docs and the embed.
- **OpenAPI description** at `/openapi/hukamnama.json` (the contract file byte for byte), linked from the developers page (which adds a Python example) and `llms.txt`.
- **Named click events** (cookieless Vercel Web Analytics, only on gurbanisoul.com): the hero Hukamnama card, the API band, the contribute links and tiers, and the return from a completed contribution. The privacy policy (dated 6 December 2026) names them.

### Changed
- **Search basics:** home and Hukamnama titles and descriptions name today's Hukamnama, Sri Darbar Sahib and the free API (en/pa/fr, approved by the owner 2026-12-06). `Organization.sameAs` carries the App Store URL. Sitemap `lastmod` bumped for home, developers, contribute and privacy.
- **Contributions:** a quiet line after the reading on the Hukamnama pages (not the embed) and on the developers page; the home band now follows "Private by design"; `/contribute` lists monthly before one-time. Links and amounts are unchanged.
- **Nav:** a small gold "today" dot on the Hukamnama link; the menu sheet lists Developers.
- **Privacy:** the policy now names the Hukamnama and Developers pages among those that count page views.
- **CI:** the i18n coverage check skips code marked `translate="no"`; `kb-lighthouse` also reports `/en`. Scheduled wiki jobs report their failures (#486, #487).
- **Wiki** (#489, #490): weekly refresh and sibling docs pins.

## [1.7.8] — 2026-12-04

The release behind iOS 1.7.8: the Gurbani Soul app is never left on an empty Hukamnama sheet, and a day whose source page uses a legacy font still publishes. No scripture, corpus or dataset change.

### Fixed
- **No empty Hukamnama sheet in the app before today's is out** (#481, #483): between Amritsar midnight and the day's publication, `/v1/hukamnama/today` now answers the iOS app (matched by its exact App Store User-Agent) with the latest published day, under its own date, plus `fallback_for`, `X-Hukamnama-Fallback: latest` and `Cache-Control: private, no-store`. Every `/today` answer carries `Vary: User-Agent`. Public clients get the same pending answer as before; a paused service never serves a fallback. Already live on the edge Worker since 2026-12-03; this release records it.
- **Legacy-font source pages** (#482): the locator reads a stray legacy-font sihari on hs.sgpc.net, so a day like 29 November publishes instead of staying pending. 29 November is now published.

### Changed
- **Wiki** (#473, #474): sibling docs pins bumped.
- **Dependencies**: the wiki's DOMPurify moves to 3.5.1 (GHSA-hrxw-jjj6-2g2j), and the picomatch audit exception is gone, since the advisory no longer matches.

## [1.7.7] — 2026-11-25

The release that brings the daily Hukamnama from Sri Harmandir Sahib to every Gurbani Soul reader on the App Store: iOS 1.7.7 turns the feature on in App Store builds (G3 copy review signed by the owner 2026-11-25), and they register with this release's production Hukamnama service. No scripture, corpus or dataset change.

### Removed
- **Gurpurab banner** (#468): the one-day greeting from 1.7.6 is gone, with its inline head script, its strings (en/pa/fr), its Ang 1408 quote entry and its test. It had switched itself off on 25 November 10:00 UTC. The Privacy wording about a closed seasonal greeting stays, since browsers that closed it still hold `gp557_dismissed`.

### Changed
- **Privacy, home page and Learn** (en/pa/fr, approved by the owner 2026-11-25): the app's App Store privacy label is now **Device ID** (the Hukamnama notification's token, collected only when a reader turns it on; App Functionality, not linked, not tracking), not "Data Not Collected". The privacy policy (dated 25 November 2026), the home page's privacy chapter and proof strip, and the "Offline and private by design" article say so, and say that the Hukamnama card, page and widget read the day's record with no token or identifier. Nothing you read, search for or save is ever sent.
- **Uptime** checks `/privacy` for the Hukamnama disclosure instead of "Data Not Collected"; the store-pages smoke test checks for Device ID.
- **Wiki** (#466, #467): sibling docs pins bumped.

## [1.7.6] — 2026-11-24

A one-day greeting for Guru Nanak Dev Ji's 557th Parkash Gurpurab on gurbanisoul.com. No scripture, corpus or dataset change.

### Added
- **Gurpurab banner** (#463): on 24 November 2026, every marketing page (en/pa/fr) opens with the Fateh, "Guru Nanak Dev Ji's 557th Parkash Gurpurab", one line on the day, and ਜੋਤਿ ਰੂਪਿ ਹਰਿ ਆਪਿ ਗੁਰੂ ਨਾਨਕੁ ਕਹਾਯਉ ॥ (Sri Guru Granth Sahib Ji · Ang 1408, read from the database), with a link to Ang 1408 and a close button. It shows only on the reader's own 24 November, inside a hard UTC window that ends 25 November 10:00 UTC, so it switches itself off without a redeploy. The Punjabi and French strings were approved by the owner. It is removed in the next release.

### Changed
- **Privacy** (#463): the local-storage list names one more item, whether you closed a seasonal greeting.
- **Wiki** (#458, #462): sibling docs pins bumped; docs-coupling is now a required check on integration (#459).

## [1.7.5] — 2026-11-22

The daily Hukamnama gets faster recovery when a day is held: a held day can be approved from the alert on the owner's phone, a day approved just after midnight still reaches readers' phones, and a stopped service is noticed within minutes. No scripture, corpus or dataset change.

### Added
- **Approve from the alert** (#448): when the sgpc.net cross-check alone holds a day, the alert offers Approve and Review buttons. Approving publishes exactly the range the exact resolver found, re-proved against the corpus at the tap and signed for that day and range. Off until `HUKAMNAMA_APPROVE_SECRET` is set on the service.
- **The services watch each other** (#450): with `HUKAMNAMA_PEER_URL` set, staging and production check each other's health every five minutes during the morning window and raise one urgent alert if the other is down. The scheduled dead-man check also watches production now, with cron times moved off the busiest minutes; GitHub had been starting it 6–9 hours late.
- **Knowledge Base tool pages** (#452): a wiki page for every Knowledge Base tool, and one for the API image.

### Fixed
- **A late approval still notifies** (#449): a day approved after its Amritsar midnight, and before 05:00 IST, is still pushed to phones, labelled with its own date, as long as the new day is not yet published.

## [1.7.4] — 2026-11-22

A fix for the daily Hukamnama: a day is no longer held because sgpc.net spells the weekday differently. No scripture, corpus or dataset change.

### Fixed
- **Hukamnama held when sgpc.net spells the weekday differently** (#446, issue #445): on Saturday 21 November sgpc.net wrote ਸ਼ਨਿਚਰਵਾਰ without the addak, the weekday stayed in the verse the service compares, and the day was held. The weekday is now found by its place, not its spelling: it is the date line's first word, after the verse's closing danda and before the first comma. It is removed only when it is a single word ending in ਵਾਰ. No Gurbani word can be removed this way, and the comparison is as strict as before. 21 November was approved by hand.

### Changed
- **Wiki** (#442): sibling docs pins bumped.

## [1.7.3] — 2026-11-20

A fix for the daily Hukamnama: Fridays and Saturdays are no longer held by mistake. No scripture, corpus or dataset change.

### Fixed
- **Hukamnama held on Fridays and Saturdays** (#439): the service checks SGPC's Hukamnama page against the verse sgpc.net shows on its home page, whose date line starts with the weekday. The weekday was cut off with a pattern that spelled ਸ਼ as ਸ + nukta, while sgpc.net writes the single character U+0A36, so Friday (ਸ਼ੁੱਕਰਵਾਰ) and Saturday (ਸ਼ਨਿੱਚਰਵਾਰ) stayed in the text and the check failed. The text is now normalised before the cut. 13 and 20 November were held this way.

## [1.7.2] — 2026-11-20

The Hukamnama gains a month archive, a share button and pages that explain how each day is found and checked. A Vaar day whose SGPC page prints its salok and pauri labels inside the verses is now resolved instead of held. No scripture, corpus or dataset change.

### Added
- **Hukamnama month archive** (#434): `/{lang}/hukamnama/YYYY-MM` lists the month's published days, newest first, each linked by its date and cited by its Ang, and is in the Hukamnama sitemap. Day pages say when the same shabad was also the Hukamnama on earlier dates, and gain a share button (WhatsApp and the device's share sheet) that sends the whole shabad, its citation and the link. The Punjabi and French strings were approved by the owner.
- **How the Hukamnama is found and checked** (#433): the Learn article now separates the Hukamnama from Sri Harmandir Sahib from the app's Hukam of the day, with a methodology page and a public corrections log.
- **Hukamnama in the Knowledge Base** (#431): a Hukamnama link in the Knowledge Base's Read row and footer.
- **CDN purge after a correction** (#432): when a published day is corrected, the service clears the site's cached pages, feeds, embed and sitemap, then once more after the function caches expire, so the corrected text appears at once. A failed purge raises an alert and never stops publishing.

### Fixed
- **Vaar days that print their labels** (#430, issue #429): on 19 November (Ang 849, Bilaval ki Vaar Mahala 4) SGPC printed the salok and pauri labels inside the verse block, and no run of corpus lines could start on a label, so the day was held. A run may now open on a printed label, while the whole page must still equal the corpus word for word. A `held_veto` alert now names the differing word.
- **Browser install in CI** (#435): a timed-out attempt no longer leaves an `apt-get` holding the package lock, which had failed every retry on several pull requests.

### Changed
- **Wiki** (#428): sibling docs pins bumped.

## [1.7.1] — 2026-11-18

The Hukamnama is now linked from every page of gurbanisoul.com, and its developer API from the home page. The dependency audit is clean again. No scripture, corpus or dataset change.

### Added
- **Hukamnama links** (#423): a "Hukamnama" item in the top bar (desktop and phone menu) and the footer, and a home-page card, "Today's Hukamnama · Sri Harmandir Sahib", with a second link, "For developers · Hukamnama API", in English, Punjabi and French. The Punjabi and French strings were approved by the owner.
- **IndexNow key file** (#421) at the site root, so search engines can be told when a new day is published.

### Changed
- **Navigation spacing**: link padding and gaps in the top bar are slightly narrower so the six French items fit at every tested width (320–1920px).
- **Wiki** (#424): sibling docs pins bumped.

### Fixed
- **Dependency audit** (#425): Astro 7.4.12, fast-xml-parser 5.12.1 and satori 0.33.5 clear the new advisories; the `deps` gate now reads dated exceptions, with one for picomatch (no patched release; build tooling only) that expires 2026-12-18.

## [1.7.0] — 2026-11-17

The daily Hukamnama from Sri Harmandir Sahib goes live on gurbanisoul.com and as a free public API at `api.gurbanisoul.com`. Every line is read from our own corpus and proved against the published hash before it is shown. The English meaning layer stays off. Version 1.6.6 was prepared but not released; its changes are part of this release. No scripture, corpus or dataset change.

### Added
- **Hukamnama · Sri Harmandir Sahib, live** (launch switch, this release): `/{lang}/hukamnama` and its dated pages in English, Punjabi and French; the Atom and JSON feeds; `/sitemap-hukamnama.xml`; and `/embed/hukamnama` are now served in production from the public API. The Developers page is listed and indexable and is linked from the footer; `robots.txt` names the Hukamnama sitemap and `llms.txt` gains its Hukamnama section.

### Changed
- **The public API's production edge** (#413, #414): `api.gurbanisoul.com` passes `/health` and device registration on to the service through a configured origin; reads are rate-limited at the edge; the service refuses direct calls that did not come through it. The Worker's configuration in the repository now matches what runs.

### Fixed
- **A Hukamnama keeps its whole printed heading** (#416): a shabad that opens its composition is served from the first line of that composition's heading run in the corpus (raag title, ghar, the invocation, a salok label), whatever the source titles it. 17 November (Ang 604) was served without its two-line heading and was corrected on the running service.

## [1.6.5] — 2026-11-16

Everything for the daily Hukamnama from Sri Harmandir Sahib on the web and as a public API is in place and switched off: nothing new is routed, linked or indexed in production until the launch switch is set. The privacy policy now describes the optional Hukamnama notification. No scripture, corpus or dataset change.

### Added
- **Hukamnama pages, built but not routed in production** (#386, #387, #388, #390, #404): `/{lang}/hukamnama` and its dated pages in English, Punjabi and French, filled by the API function from a built shell. Every line is read from the server's own corpus and proved against the published hash before it is shown; a day is never shown under another day's date. Previous and next days, breadcrumbs, a correction notice and a link to report a text error.
- **Feeds, a sitemap and an embed, on the same switch** (#389, #390, #391): Atom and JSON feeds, `/sitemap-hukamnama.xml`, and `/embed/hukamnama`, the one page other sites may frame.
- **A public Hukamnama API, not yet deployed** (#383, #384, #385, #394): each published day is written as a file and served by an edge Worker, so public reads never reach the process that polls SGPC and sends the push. Its OpenAPI spec is generated from what the two programs really answer, with a guide and a second reference on the wiki.
- **The Developers page, hidden until launch** (#393): `/{lang}/developers` explains the API, how to check the text, how to show and credit it, and the terms. It is `noindex`, absent from the sitemap and linked from nowhere until launch.
- **Launch kit** (#403): `robots.txt` and a new `llms.txt` (a plain map of the site with the rules for quoting Gurbani) gain their Hukamnama parts on the launch switch; a search-engine ping after the morning check; the launch runbook.
- **The Hukamnama service on a staging soak** (#376, #378, #381, #401, #409): deployed to Render with its state backed up, device registration and the APNs sender for the app's optional notification, the shabad's Rahao couplet in the record and the push, and alerts to the owner's phone.
- **Owner tools and watchdogs for the service** (#397, #398, #402): `correct`, `pause` and `resume`; a production deploy job run from a release tag; a proof before every deploy that each published day still matches the corpus; a morning check that the pages show what the API published.
- **Decision records** (#399): ADR-0014 (the public API is published once and served from the edge) and ADR-0015 (the English meaning layer may be shown with the daily Hukamnama behind one switch, which is off).

### Changed
- **Privacy policy** (#400): it said the app makes no network connections and that no device token is created or sent anywhere. It now names the one exception, the optional Hukamnama notification, and says what that sends, what is stored and when it is deleted. In all three languages.
- **The service behind an edge** (#397): only a request carrying the edge's secret may name its client address; reads have their own rate budget; a stalled connection is dropped.
- **After a dataset bump** (#402): the service proves its published days in the new corpus and carries on when they are byte-identical, instead of refusing to start.

### Fixed
- **A shabad that ends inside a longer composition now resolves** (#408): the service held 14 November because Bhagat Kabir's shabad on Ang 692 shares a heading with others in the corpus.
- **The daily push** (#382): the current day only, with no cancelled or lost pushes.
- **A no-match hold names the nearest corpus run** (#380), so a held morning can be checked by hand.
- **The wiki updates itself again** (#396): flaky installs, a skipped generator loop and missing health on deploy.

### Data
- None. The dataset pin is unchanged.

## [1.6.4] — 2026-11-09

The engineering wiki is brought up to date with 1.6.3 and now keeps itself in step with the code. Web, wiki and tooling only; no scripture, corpus or dataset change.

### Added
- **The wiki fills its facts from the code** (#369): route and context counts, the app and dataset versions, line and Ang totals and the contract's size are written by `tools/gen_facts.py` between markers, checked on every pull request and moved by the release bump.
- **A generated environment-variable reference** (#369): every variable the code reads, with a description; a new variable without one fails the check.
- **A docs-impact check** (#370): each pull request gets one comment naming the wiki pages whose code changed without the page. Report-only for now; enforcement is a single switch (`COUPLING_ENFORCE`), to be turned on after two weeks.
- **A docs-health page** (#370): how fresh the wiki is, how far the pinned sibling pages lag, and how often code changes carry their docs.
- **A weekly refresh pull request** (#368) replaces the reminder issue: regenerated pages and the list of pages to re-read, on one bot branch. Sibling pages refresh daily and once more after every release.
- **A scripture guard for automated changes** (#368): a pull request from a bot or automated branch that adds or removes a Gurmukhi character fails; for everyone else the guard only reports.
- **New wiki pages** (#366): Contribute and Stripe, and how the site's three languages are wired.
- **A Hukamnama service, not yet deployed** (#367): `services/hukamnama` locates the Darbar Sahib Hukamnama in the pinned corpus and serves it by line range, every character from the corpus. It is not part of this release's API or website deployments.

### Changed
- **Eleven wiki pages rewritten for 1.6.3** (#366): the website's locale routes, iOS release status, known issues, the API changelog to 1.6.3, English alignment and spans, CI gates, Insights figures and the app's features since 1.4.7.
- **Freshness warnings** (#370): one summary line instead of a warning per page; a page that cites no code is stale after 60 days rather than 300 commits.

### Fixed
- **Latest changes on the wiki's home page** (#365) showed an empty dash for every release since 1.4.1; it now shows each release's summary. The home page said the API has 26 routes; it has 29, and hand-typed route counts are now checked.

## [1.6.3] — 2026-11-06

The Punjabi site reads as written in Punjabi, and the top bar is larger and the same in every language. The scripture is unchanged.

### Changed
- **Punjabi copy, after a native-speaker review** (#356): ਸਟੀਕ (which in Sikh publishing means *with commentary*) becomes ਸ਼ੁੱਧ; the Gurus take respectful plural verbs; the Granth is read Ang by Ang, never by "pages"; mistranslations fixed (ਸਥਿਰ for *static*, ਤਤਕਰਾ for a page's contents, ਵਿਜਿਟ → ਵਿਜੇਟ); the English-only note says exactly what is English (the app's menus and buttons). The owner re-signed `reviews/pa.json` (G-PA, and G4 for Privacy).
- **Punjabi typography** (#356): one Gurmukhi interface face on every element, no stranded last words, more room for vowel signs in headings, larger small labels, and pahar windows told as spoken time ("ਸਵੇਰੇ ੬ ਤੋਂ ੯ ਵਜੇ"). Scripture keeps Sant Lipi.
- **The marketing navbar** (#357): one capsule in every language, 18px links and 44px targets, Gurmukhi one step larger so it reads the same size as the Latin, a clear active state, and one breakpoint for all languages (the full row from 1440px, the menu below). A new e2e spec checks every page in en/pa/fr from 320 to 1920px for overflow and equal bar size.

## [1.6.2] — 2026-11-06

gurbanisoul.com now speaks French. The marketing pages are live at `/fr/…`, signed off on the rendered pages, and a browser that asks for French first is sent there from `gurbanisoul.com/`. English stays the default. The scripture is unchanged.

### Added
- **The French site** (#352, #353): home, Features, The watch, Learn, Support, Privacy and Contribute at `/fr/…`, with Français in the language switcher. The signed review record `reviews/fr.json` (G-FR, and G4 for Privacy and Contribute) pins the exact catalogue. The app, the Knowledge Base, checkout and support replies stay in English, and the pages say so where it matters.

### Changed
- French pages name the app's controls as the app shows them, in English (Reader, Verify, Lineage, Fixed, Solar…), so a reader can find them on screen. Headings and ordinary words stay French; the glossary records the rule (#353).
- French copy, after an independent review of all 545 keys: « l’Écriture » (which reads as the Bible in French) is replaced; Siri phrases are marked as English; the Privacy and Contribute wording matches the English promises exactly (#352).
- On phones, French paragraphs may hyphenate long words; headings, navigation, buttons and citations never do (#352).

### Fixed
- The heading serif carries the French narrow no-break space (U+202F), U+2009, Ÿ, ı and the ordinals ʳ ᵉ, which until now fell back to another font (#352).

## [1.6.1] — 2026-11-05

gurbanisoul.com now speaks Punjabi. The marketing pages are live at `/pa/…` in Gurmukhi, signed off on the rendered pages, and a browser that asks for Punjabi first is sent there from `gurbanisoul.com/`. English stays the default; French is still off. The scripture is unchanged.

### Added
- **The Punjabi site** (#349): home, Features, The watch, Learn, Support, Privacy and Contribute at `/pa/…`, with the language switcher (ਪੰਜਾਬੀ · English) in the nav, the mobile menu and the footer. Signed review record `reviews/pa.json` (G-PA, and G4 for Privacy and Contribute) pins the exact catalog. The app, the Knowledge Base, checkout and support replies stay in English, and the pages say so where it matters.
- **Gurmukhi numerals and wordmark on Punjabi pages** (#349): counts, dates, times, amounts, chapter numbers and the year are written ੧੨੩ (Indian grouping, ੧੬,੪੩,੩੮੫); the wordmark is ਗੁਰਬਾਣੀ ਸੋਲ. Ang citations stay in Western digits in every language (ਅੰਗ 1430), to match the printed index, the app and every link.

### Changed
- `verify_prod.py` expects the 1.6.0 redirects: `/privacy` and `/support` reach their `/en` page in one permanent hop, `/` in one temporary hop (#348).
- Repo gates for a multilingual site: a link may leave its language only when its `hreflang` names the target; title and description limits count shown characters, so Gurmukhi combining marks do not count against them (#349).

### Fixed
- The Raag Clock page's button to the English-only article on the 31 raags now says it is in English and carries `hreflang="en"` (#349).

## [1.6.0] — 2026-11-05

gurbanisoul.com is ready to speak more than one language. Every marketing page now lives under its language (`/en/…`), with the old addresses redirecting there for good; French and Punjabi translations are complete drafts waiting for fluent reviewers, and are not switched on. English readers see the same pages. Dataset 1.4.0 shows English that covers several printed lines once, under the group. The scripture is unchanged.

### Added
- **Language-prefixed marketing site** (#334): home, Features, The watch, Learn, Support, Privacy and Contribute are served at `/en/…`. Every old URL (including `/privacy` and `/support`, as entered in App Store Connect) answers with a permanent redirect to its English page; the bare `gurbanisoul.com/` sends each visitor to a language from their browser. The Knowledge Base, `/ang/N`, `/rss.xml` and the sitemap keep their addresses.
- **One message catalog** (#335, #337–#340): every interface string on those pages comes from `frontend/src/i18n/messages/en.json` (ICU messages rendered at build time; no markup in messages; figures, dates and money formatted per language). A pseudo-locale build and a CI detector fail on any English typed into a page instead of the catalog.
- **hreflang and per-language structured data** (#341): each marketing page names its language versions, matching the sitemap; Learn articles exist only in the languages they are published in.
- **Translation workflow** (#342): `npm run i18n:status` (missing, stale, mismatched and unreviewed keys), signed review records per language, a gate that no translation contains a line of the Granth, and the wiki's translation guide, style guide and glossary.
- **French and Punjabi drafts** (#343, #345), complete but **not enabled**: each needs a fluent reviewer's sign-off and the legal review of Privacy and Contribute before its language is switched on. Preview builds (`npm run build:preview`) show them on real pages.
- **Language switcher** (#344), drawn only once a second language is enabled; the choice is kept in the browser's local storage (never a cookie) and named on the privacy page.

### Changed
- **Multi-line English (dataset 1.4.0, #333):** English that covers several printed lines shows once under the group, in the Reader, the composition sheet and search.
- The wiki: 15 stale pages re-verified and a dead external link removed (#336).

### Fixed
- The Support page's FAQPage structured data pointed at the redirecting `/support` and carried a literal `&amp;` in one answer.

### Data
- **Dataset 1.4.0** (sggs-data#20): the English layer aligned in source order with multi-line spans. The Gurmukhi is byte-identical.

## [1.5.2] — 2026-10-29

Shares look like Gurbani Soul everywhere, and gurbanisoul.com gets a calmer navigation and a more polished landing page. It ships on the website, the API and the iPhone app together. The dataset (1.3.0) and the scripture are unchanged.

### Added
- **Share cards (web).** A new card renderer shapes Gurmukhi properly (HarfBuzz + resvg, replacing satori), and every marketing and Knowledge Base page has its own 1200×630 card at `/og/v2/…`, with the full link-preview tag set (`og:image` size, type and alt; `twitter:image:alt`; descriptions short enough for WhatsApp and iMessage) (#326).
- **A share page for every Ang** at `/ang/N` (1,430 pages, `noindex`): each unfurls as its own card, which shows the Ang's opening line verbatim from the database with "Sri Guru Granth Sahib Ji · Ang N", and then opens the Reader at that verse. A build gate checks every card against the database (#327).
- **Share as image** in the verse sheet makes a 1080×1080 card in the browser; **Share this Ang** in the Reader options (#327).
- **docs.gurbanisoul.com** cards are drawn by the same renderer and share the layout (#328).

### Changed
- **Top navigation (gurbanisoul.com):** one aligned line with a single gold "Get the app" action. Contribute is an outlined button with a small heart, and Privacy moves to the menu sheet and the footer. On scroll the bar becomes a frosted capsule with a reading-progress line, and the phone menu is an accessible sheet (#325).
- **Landing page:** the hero is larger, with chips for the fine print, and the proof numerals count up. Sections reveal and drift gently, and every motion is off under Reduce Motion. The Gurmukhi verse never moves (#325).

### Changed (iOS, gurbani-soul-ios #115)
- **One share card** for verses and voices: the app mark, the verbatim verse in ink, the gold rule, and "Sri Guru Granth Sahib Ji · Ang N". The English layer is labelled "English translation".
- **Shared verses carry a link** to `gurbanisoul.com/ang/N`, so they unfurl as that Ang's card. The share sheet shows a header with the citation. The Reader gains Share this Ang, and "Share Gurbani Soul" sends gurbanisoul.com.

## [1.5.1] — 2026-10-28

The G3 scholarly review of dataset 1.3.0 is complete. Kanwaljit Singh ruled on every item; his reply was relayed from WhatsApp by the owner and recorded as relayed, with the owner's signature (sggs-data `validation/attribution-g3-review/SIGN-OFF.md`). It ships on the website, the API and the iPhone app together.

### Data
- **Dataset 1.3.0** (sggs-data #17, #19, pinned at `efbf74e`). The scripture is byte-identical to 1.2.0 (reconcile char-exact; no Gurmukhi line changed); only who a line is credited to and how lines are grouped moved, as ruled:
  - **Ang 1253:** the single line `ਛਾਡਿ ਮਨ ਹਰਿ ਬਿਮੁਖਨ ਕੋ ਸੰਗੁ ॥` is Bhagat Surdas Ji's, and a composition of its own (5384). The Voices page counts 36 voices with Bani in the Granth.
  - **Angs 1363–1384:** three sections, named as printed: `ਚਉਬੋਲੇ ਮਹਲਾ ੫`, `ਸਲੋਕ ਭਗਤ ਕਬੀਰ ਜੀਉ ਕੇ`, `ਸਲੋਕ ਸੇਖ ਫਰੀਦ ਕੇ`. The text, its order and the Angs are unchanged.
  - **Ang 695:** `ਸ੍ਰੀ ਸੈਣੁ ॥`, `ਪੀਪਾ ॥` and `ਧੰਨਾ ॥` each open their own shabad (5381–5383), apart from Bhagat Trilochan Ji's.
  - **Angs 524 and 323:** the Bhagats' shared headings carry no author.
  - Not yet: the scholar's direction on `ਸੁਧੁ` (Angs 323, 517, 524, 654) needs its own data change (#322).

### Changed
- **Index and Reader (web):** the closing sections come straight from the data; the display-layer split of `ਚਉਬੋਲੇ` is removed (#322).
- Lineage roster review notes for the G3 reviewer (#321).

## [1.5.0] — 2026-10-27

Explore becomes "The Granth Today" on the iPhone, the Vaars are read as printed, and the website catches up with the app. It ships on the website, the API and the iPhone app together. App Store 1.4.9 was not submitted: 1.5.0 carries everything in it.

### Data
- **Dataset 1.2.0** (sggs-data #16, pinned at `c36e317`): each Vaar is read from the print, which gives the printed titles, the 17 `ਡਖਣੇ` saloks of Maru Ki Vaar M5, no phantom salok at the Ramkali M3 `ਧੁਨੀ`, and no unit running on into the next bani (`vaar_units` 1,426 → 1,443). Only the Vaar and analytics tables changed; the lines and every search index are identical, so the scripture is byte-identical (#312).

### Changed
- **gurbanisoul.com matches the app.** Every page was audited against the app: the counts are generated from the database and the roster (36 voices, 54 themes, 22 Vaars), the Features page gains chapters for the Vaars, the Index, Themes and Voices, and the screenshots are the verified iOS 1.4.9 set (#314, #315).
- **"Waheguru"** is how the website names the theme everywhere. Every spelling of the Name (waheguru, vaheguru, vahiguru, wahiguru) finds the same lines, and no raag heading slips in. The theme's slug is unchanged in URLs, the API and saved data (#316).
- **Brand book §6:** the Explore hub replaces the flat-gold hero (#313).
- **The Raag Clock reads on one 12-hour scale (web):** the pahar ring sits on the clock face's own geometry (12 at the top, 30° per hour) and shows the half of the day the hour hand is in, AM or PM, with the watches clipped at noon and midnight. Each watch is labelled P1–P8, smaller than the face's numerals, so nothing on the ring reads as a clock hour; the separate ring pointer is gone (#318).
- **Privacy (iOS):** the Raag Clock's "Keep" answer to the travel notice is one yes/no flag next to the rounded coordinates; it clears when the place changes and with Forget location.

### Changed (iOS, gurbani-soul-ios #84–#97 and the 1.5.0 fixes)
- **Explore is "The Granth Today":** a dated masthead, a featured card and live previews (the Raag Clock, today's theme, the sky), on iPad all at once, with deep links and Audio Graphs.
- **One voice count:** 36 voices on every screen. Bhagat Surdas Ji is shown as under scholarly review, never dropped.
- **Raag Clock on one 12-hour scale:** the ring and the clock face share one geometry, so 6 AM sits beside the face's 6 and every watch boundary, sunrise and sunset sits where the hour hand points at that time; the ring shows the current AM or PM half and the hour hand is the one "now". The same scale is used in Explore's preview and the Raag now widgets, and a widget keeps its own entry's time zone if the phone moves (gurbani-soul-ios #101).
- **Raag Clock travel notice:** when the saved place is far from where the phone is, the clock says whose sky it shows; "Keep" silences it.
- **"Waheguru"** names the theme in the app as well; every spelling finds it.
- **Smaller fixes:** the Ang count is written once, from the data; section headings, widget headings and the voice tags in Lineage ("Guru · M5", "Bhagat") are in sentence case; Ang numbers are never written with a thousands separator.
- **Testing:** launch time is measured inside the app on the device; the flaky Nitnem UI tests are fixed at their causes; a manual workflow captures the website's screenshot set and checks it before it is published.

### Data

## [1.4.9] — 2026-10-25

The voices of the Granth, attributed from the evidence printed in it, and five new ways into the Granth on the iPhone. It ships on the website, the API and the iPhone app together.

### Data
- **Dataset 1.1.0** (sggs-data #13, pinned at `f818b3a`): 1,045 author tags corrected from the evidence printed in the Granth: a composition's own heading, or the pen-name in its closing verse. The voices whose Bani had been credited to others are now present: Bhagats Dhanna, Pipa, Sain, Sadhna and Parmanand, and Baba Sundar Ji. Only `author` changed; the scripture is byte-identical (`verify_attribution.py`, reconcile char-exact). Bhagat Surdas Ji's one line stays unattributed until the scholar decides it. Contested readings (Raagmala, Bhai Mardana) are recorded unchanged and flagged for review (#308).

### Added
- **Contributors roster v2** (`contributors.json`, one source for web and iOS), with all 36 voices (#305, #308):
  - honorific and Gurmukhi names, and pen-names proven verbatim in the corpus
  - notable Banis by composition
  - approximate places
  - life facts cited only from The Encyclopaedia of Sikhism and Sahib Singh's Darpan; where no source supports a date, it is shown as "Dates not established"
  - every biographical entry stays a draft until the scholar review (G3); `tools/check_contributors.py` refuses drafts on the App Store channel
- **API:** `/api/analytics/author` returns per-voice `facts`, `named_by` / `names`, and `dialogues` (#308).

### Changed
- **Insights and Lineage on the website** report only what the data supports: one canonical count per voice, Gurmukhi distinctive words labelled as Gurmukhi, and no claims beyond the cited sources (#305, #308).
- **Constellation copy** follows the G3 pre-review: theme descriptions are labelled "About this theme … an editorial note, not scripture", and "matched by a shared word, not by meaning" (#304).
- **Privacy policy:** it now names the two new things the app keeps on the device. Theme names (no personal data) are added to Spotlight, and "Your themes" is worked out on the phone from saved verses, can be turned off, and is never sent anywhere. The Vaar reader's position is kept in the app's own container.

### Changed (iOS, gurbani-soul-ios #57–#81)
- **Vaars v2:** a home of voices for the 22 Vaars, a weave of each Vaar's pauris and saloks as printed, a continuous reader with a pauris-only view and resume, `sggs://vaar/<n>` deep links and "Read a Vaar" in Siri.
- **Index 2.0:** the Index follows the saroop. It adds the Granth Ribbon, a page for every raag (with "In this hour"), compositions with their printed rhythm, Continue, Find in Index, and a Forms tab of the poetic forms the printed headings name.
- **Themes v2:** a living index with a theme of the day, a page for every theme, a verse list you can narrow with true totals, on-device "Your themes", themes in Spotlight and Siri.
- **Lineage v2 and Voices of the Granth:**
  - one count for each voice
  - a Voice page for every voice
  - the River timeline and the Voice of the day
  - Compare v2
  - `sggs://voice/<slug>` and "Open a voice"
  - the Insights dot field, Granth ribbon and Echoes
- **Explanations wait for the scholar:** every sentence that explains rather than shows the text is behind a scholar-review switch that is off in this release.

## [1.4.8] — 2026-10-23

Constellation v2: the Granth, seen by idea. It ships on the website, the API and the iPhone app together.

### Added
- **Constellation v2 on the website** (`/constellation`, #300):
  - Focus has a caption that adds up (total = alone + shared) and two rankings, Most shared and Most distinctive (PPMI).
  - Lenses: voice, raag, This hour, Refrains only, Brightest stars and Ang bin.
  - The Ang strip and the theme card (description, Gurmukhi words, reliable raag and voice concentration).
  - The pair view: verses grouped by shabad, with each theme's matched word marked.
  - The Sky: all 54 themes in one deterministic layout.
  - Deep links: `?theme=&with=&rank=`.
  - Every drawing has a list twin.
- **API:** the lens parameters on `/api/analytics/constellation` (which also gains solo, shared, companions and Ang bins), plus three new routes: `/api/analytics/sky`, `/api/analytics/pair` and `/api/analytics/theme`. That makes 29 routes, in the OpenAPI spec and the route table (#300).
- **Golden contract:** a `golden_constellation` suite of 31 vectors, replayed over HTTP and by the iOS app's `ConstellationParityTests`. That makes 305 records in total (#300).
- **Brand token `themeGroup.*`:** six theme-group colours in light, dark and both high-contrast legs. Each passes 4.5:1 on every surface, and none is red or brand gold. The contrast report, the brand book §3.7 and the docs-site swatches are updated (#299).
- **Docs:** a new page, `website/constellation`, covering the caption, the rankings, the encodings, the lenses, the Sky and their caveats (#301).

### Changed (iOS, gurbani-soul-ios #51–#53)
- **Constellation** is rebuilt to match the website. It has Focus, the two rankings, the lenses, the Ang strip, This hour, the theme card, the pair sheet and the Sky.
- **Deep links and Siri:** `sggs://constellation?theme=&with=` opens a constellation, and so does "Show the constellation in Gurbani Soul".
- **Share card:** a verse shared from a constellation names the pair it came from. The verse text is unchanged.
- **Themes:** the screen uses the six shared group colours.

### Fixed
- Dependency advisories in vite and dompurify: the lockfiles are updated by `npm audit fix` (#299).

## [1.4.7] — 2026-10-20

The iPhone app's reader and bani reader are reworked. The website and API are unchanged apart from the version (one-version-number policy).

### Changed (iOS, gurbani-soul-ios #47, #48)
- **Reader:** one set of page controls. The end-of-page buttons are gone and the bottom page bar turns the page; "Continues on Ang N" stays.
- **Reading options:** named text sizes with step dots and Reset, toggles with explanations, and Sehaj focus in its own card.
- **Sehaj focus:** only the Gurmukhi, with room to breathe. The page bar, the tab bar and the raag banner step aside, and an "Exit Sehaj" chip brings them back.
- **Bani reader:** a gutka layout for short-line banis (Jaap, Chaupai, Savaiye, Shabad Hazare P10, Aarti), with two half-lines per row, centred. Bold, centred chhand headings for the Sri Dasam Granth layer.
- **Display repair:** Jaap pauris 79 and 80 (ਜਤ੍ਰ ਤਤ੍ਰ) now draw without a dotted circle. The stored text is unchanged, and the repair is flagged for scholar review.

## [1.4.6] — 2026-10-18

### Changed
- **HELP heart in the top bar**: a solid red heart with "HELP" inside links to `/contribute` on every page, on desktop and phones (it was hidden on phones before). This is the one place brand red is allowed on the website, through a single `--contribute-heart` token. The brand book and the `BrandDisciplineInSource` gate record the exception (#293).
- **`/contribute`**: "Choose your own amount" (from A$0.50) now sits above the cards, and the one-time tiers are A$5, A$11, A$21 and A$51, with new A$5 Stripe links. Larger gifts go through the custom amount (#293).

## [1.4.5] — 2026-10-18

### Added
- **Brand token `ink.muted`** (`docs/brand/tokens.json`): an AA-contrast muted text colour for warm paper (#287). The contrast report is regenerated and has 0 failures. The iOS app adopts it in its accessibility pass.

### Changed
- **`/contribute`: "choose your own amount" now starts at A$0.50** (Stripe's AUD floor), down from A$5. New live and test Payment Links; the old A$5 link is retired after deploy (#289).
- **`/contribute` shows the company ABN**: "Algorythmos Pty Ltd (ABN 22 701 006 626)", in the answer that explains contributions are not tax-deductible (#288).

## [1.4.4] — 2026-10-18

### Added
- **`/contribute`**: optional support for Gurbani Soul through Stripe-hosted Payment Links. The amounts are one-time A$11/21/51/101, monthly A$5/11/21, or your own amount from A$5. Monthly contributions can be cancelled in the Stripe customer portal. Contributing unlocks nothing and is not tax-deductible (Algorythmos Pty Ltd is not a charity). The page loads no Stripe script. After payment, Stripe returns visitors to `/contribute#thank-you`, which shows the thank-you note.
- **`PUBLIC_CONTRIBUTE_MODE`** (`off` | `test` | `live`): a build-time switch. The build fails if any link doesn't match the mode, so a test link can't reach production. Production is `live`; staging (Preview) is `test`.
- **Privacy policy:** a Contributions section (Stripe processes the payment; we never see card details). It is shown only when contributions are on.

### Changed
- `/support` and the marketing footer link to `/contribute`.

## [1.4.3] — 2026-10-17

The subjoined ya is drawn as the printed Bir draws it, on the website and in the app. The iPhone
app also gains safety work: its CI now fails on any failing test, and deep links, saved verses,
Spotlight and the Nitnem files are hardened (gurbani-soul-ios #37, #38). No scripture, corpus or
dataset change.

**Gate note.** The scholar review (brand gate G3) of this display was still open at release. The
owner accepted it for this release on 2026-10-17; the review continues, and if the scholar asks for
a change it ships in the next release (the default is `let ON` in `saroop.ts` and the
`sggs_saroop` default in the app).

### Fixed
- **The subjoined ya now looks as it does in the printed Bir.** Words such as ਜਲੵਨ and ਧਰੵਉ (Ang 1400)
  were drawn with an inline half-ya that read like ਜਲਜਨ. The traditional saroop now draws each of the
  268 doubled ya in the corpus as the yakash sign `ੵ`, tucked under the letter as the Bir prints it,
  including the words where a sihari follows, which were left undrawn before. Display only: the stored
  text, search, the API and Copy are unchanged, a copied selection is mapped back to the stored
  characters, and a pinned verse carrying the display form is re-fetched. A test checks on every build
  that the corpus has no `ੵ` of its own and stores every subjoined ya as one doubled pair.

## [1.4.2] — 2026-10-16

The privacy policy now covers the wiki's assistant links. Web only — no scripture, corpus or
dataset change.

### Changed
- **The privacy policy says what the wiki's *Ask ChatGPT* and *Ask Claude* links share.** Under
  *This website*: the links open that service with the address of the page being read, the
  reader is then under that service's own policy, and the wiki records nothing. Page date
  16 October 2026.

## [1.4.1] — 2026-10-15

Gurbani Soul is live on the App Store; this release makes the site say so cleanly and finishes the
redesign's follow-ups. Web and API only — no scripture, corpus or dataset change.

### Fixed
- **The App Store buttons are readable in dark mode.** "Download on the App Store" and "Get the
  app" rendered gold on gold: the dark link colour exempted `.btn` but not `.pill`. The menu's
  button also gets its own dark ink. A new test plants the live buttons in both appearances and
  requires 4.5:1, because CI builds never render them otherwise.
- **A verse's themes load quietly.** The optional themes row in a verse's actions no longer shows
  an error toast when they cannot load (a reader-only server, a dropped connection).
- **Contributors no longer scrolls sideways on a 320px phone in wider system fonts.** The
  timeline cards and the sort/compare pill row now shrink and wrap.

### Added
- **Every Insights chart has a data table.** The resonance chord and the raag progression now
  carry the same keyboard- and screen-reader-friendly table the theme network had.
- **A verse's themes in its actions.** The sheet a verse's ⋯ opens now shows the corpus-verified
  themes of that line, each a link to every verse that carries it.

### Changed
- **The Knowledge Base footer points to the App Store once the app is live**: "Gurbani Soul for
  iPhone" links to the store page under the same launch switch as the rest of the site
  (`PUBLIC_APP_STORE_LIVE`); before it, the footer still links home.
- **Insights charts size themselves to the screen**: shorter on a phone, unchanged on a desktop.
- **On a phone the composition rises from the bottom edge as a sheet**, full width, instead of a
  card floating in the middle.
- **A new icon on the sites, matching the app's icon v2.** The favicon, the home-screen and PWA icons
  and the wiki's icons now show a bold ੴ above an open pothi, warm ink on gold, in place of the thin
  gold ੴ on black. They are built from the app icon's own outlines, so no Gurmukhi font is needed to
  draw the favicon any more. The brand book (§5) describes the icon and its rules. The icon goes back
  to the scholar review (gate G3) before a release carries it.

### Tests
- **The Knowledge Base stylesheet has a size budget**: 26 KB gzipped and 132 KB raw (24.5 KB and
  129 KB today), enforced by the required `python` check, so it can only grow by a reviewed change.
- **Reflow and keyboard checks on every Knowledge Base page**: text at 200% fits a tablet
  width, every page reflows at 320px, and the first 30 Tab stops each show a focus ring and
  are never hidden under a bar (WCAG 1.4.4, 1.4.10, 2.4.7, 2.4.11). The 320 and 375px checks
  also run in a deliberately wide font, so an overflow that only Linux fonts show fails on a Mac too.

### Tooling
- **The review screenshot script covers every colour theme.** `npm run shots -- --accents all`
  shoots all 13 themes (read from `docs/brand/web-themes.json`) in light and dark; `--tones both`
  adds the Paper and Warm reading tones; the hub joins the default routes.

### Data
- None. `dataset.lock.json` unchanged.

## [1.4.0] — 2026-10-14 — the Knowledge Base, redressed: thirteen themes, a new shell, and the app's Reader, Nitnem, Search and Raag Clock on the web

### Added
- **A page menu on every wiki page, and a wiki that prints.** Above each title, *Copy page* copies
  the page as Markdown in one click; beside it a panel copies the link, opens the Markdown, opens
  the page in ChatGPT or Claude with an instruction that holds the scripture rule (answer only from
  the page; quote Gurbani only as printed there, with its Ang), and prints. Links work without
  JavaScript, the menu records nothing, and `DOCS_PAGE_ACTIONS=0` removes it (ADR-0013). The title
  line says how long a page takes to read. Printed, a page is the article alone in the light
  palette: its address and a colophon, a running head and page numbers, external addresses listed
  once under "Links", a quotation never split from its Ang, a poster on one sheet with its steps
  listed. Sant Lipi's declared range now includes the dandas, so they no longer fall back to
  another font.
- **Every wiki page as a PDF.** *Download PDF* in the page menu serves a pre-built, tagged,
  bookmarked PDF of the page (`/pdf/<page>.pdf`), made inside the site build from the print
  stylesheet, at the page's published address so its links are real. A gate reads every PDF: one
  per page, an Ang citation on its quotation's sheet, no link to the build machine, and every run
  of Gurmukhi with a letter in it set in Sant Lipi.
- **The wiki reads like a help centre, in its own dress.** A larger title, a 17px body on a
  70-character measure, and under each title how long the page takes, when it changed, and the
  page in a sentence. The section above a title is a link. Notes are tinted callouts with a thick
  rule in the status colours; a quotation of scripture has no tint and no box, so the two cannot
  be confused. A procedure marked `<!-- sggs:steps -->` is set as numbered steps down a line. The
  current page and section are marked in ink with a gold bar instead of a filled block.
- **Section tabs on the wiki.** On a wide screen the header has a second row — Get started,
  Scripture, Platform, API, Operate — each opening that section's overview, with the section of
  the current page marked. On a phone the same five links are at the top of the menu drawer.
  A long page has a *Back to top* link under "On this page", and a wide table on a phone shades
  the edge that has more to show.
- **The wiki's layout is guarded by pictures.** The top of six kinds of page — wide and phone,
  light and dark — is compared with a committed baseline on every pull request, in a pinned
  container so fonts cannot differ. A difference fails the `docs` check and uploads what the build
  drew. The fallback fonts a PDF may embed are now installed by name on the build machines.
- **Gurmukhi on the wiki is marked as Punjabi.** Every run of Gurmukhi in a page's prose, tables
  and glossary cards is wrapped in `lang="pa"`, so a screen reader reads it as Punjabi instead of
  as English (WCAG 3.1.2). The text is only cut at the run's edges, never changed; code blocks and
  drawings are left as they are.
- **Every wiki page as Markdown.** `docs.gurbanisoul.com/md/<page>.md` serves each wiki page
  as portable Markdown (glossary terms as plain words, code excerpts filled in from the
  source, links absolute), with `/md-manifest.json` and `/llms.txt` listing them and a
  `rel="alternate"` link on every page. The export edits the original text in place and never
  re-writes it: every run of Gurmukhi is protected, an edit that would touch one fails the build,
  and each page's export is proven to carry every run unchanged
  (`docs-site/plugins/portable-md.mjs`). The first step of the page menu, print and PDF work.
- **The charts follow the theme, and a colour keeps its meaning.** Insights and the Constellation
  read their colours from the stylesheet when they draw; they now draw again when the appearance,
  the colour theme or the paper tone changes, without a reload and without asking the server again.
  Category colours are fixed tokens (`--viz-1` … `--viz-10`) in every theme: the Gurus were drawn
  in the accent, so under Indigo they were the Bhagats' blue, and the two voices of the author
  fingerprint could be the same colour. The contributor kinds on the Contributors page use the
  same fixed colours.
- **Jump anywhere.** ⌘K or Ctrl+K from any Knowledge Base page, "/" when not typing, or the search
  button in the top bar opens a box that knows the Angs by number, the 31 raags, the sections, the
  banis, the contributors, the themes and the pages. It matches the names the site already has
  (Gurmukhi or Roman) and hands anything else to the real search; with a place kept in the Reader,
  an empty box offers to continue there. Every result is a link, the arrows choose and Enter goes.
  The palette's script is loaded only the first time it is asked for.
- **Every verse is a door.** The button on a verse (⋯, where the pin was) opens its actions in one
  sheet, wherever a verse appears — Search, the Reader, a composition, the Verse trail: pin or
  unpin, open in the Reader, related verses, the whole composition, copy, share. The sheet shows the
  verse and its citation. What is pinned, copied or shared is the verbatim line from the API with
  "Sri Guru Granth Sahib Ji · Ang N", never the painted glyphs; a shared link lands on the verse.
  Pinning is now two taps, as it is two steps in the app.
- **Search on the web, in step with the app.** Results arrive as you type, after a short pause: one
  request for a burst of keystrokes, the last results staying (dimmed) until the new ones land, and
  a search still in flight never landing on a cleared page. An empty box shows what the chosen
  mode takes instead of a paragraph of instructions, and changes with the mode. The modes are real
  radio buttons, one row that scrolls inside itself on a phone; the box has a clear button and the
  phone keyboard's own Search key. A quotation is still checked only on Enter.
- **The Nitnem home on the web, in step with the app.** The time of day brings a set forward: Amrit
  Vela and the day the five morning banis, the evening Rehras Sahib, the night Kirtan Sohila (to
  3 AM). The clock only orders the list; every bani is always shown. The hero draws the day as an
  arc with now marked, a ring for each bani of the set, and one action ("Read Rehras Sahib", or
  "Continue" where this browser has a place). Hukam is a card under it. Banis are rows in one card
  per set, each a real button with a ring for how far the kept place is; on a wide screen the hero
  stays beside the list. The Nitnem reader has the Reader's bar and options panel.
- **The Reader's controls on the web, in step with the app.** The bar is three things: "Go to", the
  Ang itself (a button: tap it and type another) and reading options. A page bar sits at the foot,
  in the thumb's reach: "Ang N of 1430" over a hairline of the Granth, then the Ang before, Hukam
  and the Ang after, each a full-size target. It slides away while reading down and comes back on
  the way up. "Go to Ang" is a sheet: a large number that is selected ready to be replaced, the
  raag that Ang is in, a scrubber across the whole Granth with a tick where each raag begins,
  steppers, a raag menu, and a button that restates where it goes; nothing is fetched until Go, and
  going is a lookup, so a place being kept in a long reading does not move. Reading options (text
  size, transliteration, timing chip, Sehaj) are a small panel. On a phone a quick sideways swipe
  turns the Ang: one finger, clearly sideways, never from the screen's edge, with text selected,
  zoomed in, or with anything open over the page.
- **The Raag Clock on the web, in step with the app.** One face answers "what time is it here, and
  which raags belong to it": a 24-hour ring of the eight watches with the reader's own clock in its
  hollow — hour, minute and a sweeping second hand, numerals and the day — and a pointer on the
  ring for now. The watch it is now is the accent fill; each raag is a bead along its arc (ringed
  for a disputed variant), so no text is crowded into a wedge. In solar mode the ring is drawn with
  the sun's own watches, with sunrise and sunset marked on the seam; before, the ring always showed
  fixed hours. Under the face: the time in words, the eight watches as a list (the full path for a
  keyboard and a screen reader), and the seasonal raags. Times follow the reader's 12- or 24-hour
  clock, and the words change on the minute.
- **Solar mode asks for nothing by itself.** Choosing Solar no longer triggers the browser's
  location prompt: a place is asked for only by "Use my location", or typed in by hand, and
  "Forget location" removes it. It is rounded to two decimals (about 1 km, as in the app; it was
  three) before it is kept in this browser. The privacy page says so.
- **The Knowledge Base has a home: `/library`.** The current pahar with the raags the timing layer
  records for it ("traditional timing, sources differ"), a search box, the places this browser was
  last reading, a Hukam-style random draw, and a door into each of the nine tools. Search and the
  doors are plain HTML, so the page works before its script loads. "Home" in the Knowledge Base
  navigation goes there (the footer links to the Gurbani Soul app page), and an installed copy opens
  on it (`start_url`).
- **The Reader remembers the Ang you were reading.** `/reader` with no Ang resumes there. The place
  is saved only when a page is turned: opening an Ang from a search result, or jumping by number,
  is a lookup and leaves it alone (`sggs_last_ang`, named on the privacy page). The turn is carried
  from the control that made it (‹ ›, the arrow keys, the links at the foot of an Ang), so turning
  quickly keeps the last page even though the ones between were never drawn. A stored value that
  is not exactly an integer from 1 to 1430 is ignored on the home page and in the Reader alike
  (`validAng`), and the home page redraws the place and the pahar when it is come back to.
- **The Knowledge Base has thirteen colour themes, on warm paper.** The five accents of the app, with
  its exact values (Soul Gold, the default, Saffron, Gold, Indigo, Teal), four from Italy (Glicine,
  Siena, Toscana, Pietra Serena) and four from the south of France (Lavande, Bougainvillea, Azur,
  Laurier Rose). Each new theme pairs an accent with a decorative companion colour. The header is
  now cloth: a pale wash of the theme by day and a deep tone by night, with a two-line hem and a
  faint Phulkari motif; the title is set in Source Serif 4 and the ੴ mark is flat. Reading surfaces
  sit on paper, with a warmer tone available by day. The themes are data
  (`docs/brand/web-themes.json`): `scripts/brand/gen_web_themes.py` derives every tinted surface,
  solves the tint strength per theme, and refuses to write if any text pair is under 4.5:1. The
  stored choice (`sggs_accent`, `sggs_reader_tone`, the app's key names) is applied before first
  paint, follows you across tabs, and falls back to the default if unknown or if storage is
  blocked. A theme is chosen in the display sheet (below).
- **Colour contrast: every Knowledge Base page passes in the default theme, light and dark, and the
  base text pairs are proven for all thirteen.** The old palette used its accent as text at about
  3:1; `--accent` is now the accent's text colour and filled controls use `--accent-fill` with
  `--on-accent` text. Chips sit on a wash the accent text is proven readable on; search highlights
  keep the text ink; faded captions use a readable muted ink instead of opacity. The recorded
  contrast failures in `kb-shell.spec.ts` went from eleven page-and-theme entries to none (every
  page, default theme), and the generator proves every text colour on six surfaces per mode for
  every theme — and the neutral inks on a chip over each of them, because a chip is a translucent
  wash and pages stack them. The soft and faint inks are a shade deeper so that this holds without
  weakening any theme's tint. The accent's edge colour (`--accent-ui`) holds 3:1 on every tint, the
  cloth's motif included: it is the accent itself except for Saffron and Gold, which are deepened
  toward their text colour by day. `kb-contrast.spec.ts` then measures the pages themselves: every
  visible text node on every Knowledge Base state — and with a composition, a contributor, Saved and
  the display sheet open — in all thirteen themes, by day, on warm paper and by night, including
  text over a gradient, text under a faded ancestor and SVG text, which axe reports as "cannot
  tell". What it found is fixed: the Raag Clock dial's wedge text is ink, the Vaar ladder's pauri
  numbers are ink on a tint ringed in the author's colour, contributor-kind labels use the kind's
  colour deepened toward the ink, the landing flash on a verse is the accent wash, and no caption
  is dimmed with opacity.
- **Display, in one place.** "Aa" in the top bar opens a sheet on every Knowledge Base page (a
  panel under the bar on a wide screen, a sheet from the bottom edge on a phone): the thirteen
  colour themes in their three collections, each a fold of cloth in its two colours; the appearance
  (system, light, dark); the paper tone, by day; the Gurmukhi text size; and the traditional-saroop
  switch, which moved here from the bar. A choice applies at once to the page behind the sheet and
  is kept under the keys the privacy page already names; the sheet shows what is in force after a
  change made by the theme button, the Reader's size buttons or another tab. The theme button stays
  in the bar.
- **One overlay stack** (`scripts/overlay.ts`) under the composition panel, Saved and the display
  sheet: Escape closes the top one only, Tab stays inside it, and closing returns focus to what
  opened it. While anything is open the Reader's arrow keys and Sehaj's Escape stand down (an
  arrow pressed with focus inside the composition used to turn the Ang behind it; one Escape used
  to close Saved and leave Sehaj mode together). A composition opened again from inside itself
  ("Another ↻") keeps its first opener, and one that arrives after its panel was closed, or after
  another was asked for, is dropped instead of replacing the newer one.
- **The browser's own chrome has the right colour from the first frame.** The inline boot script
  sets `theme-color` to the header's colour for the stored theme and appearance; it used to start
  as the default's cream and change once the scripts had loaded.
- **Moving between Knowledge Base pages, the cloth stays and the paper changes.** The top bar and
  the phone tab bar are held while the page under them cross-fades (the browser's cross-document
  view transition: no client router, every page still loads as a page, and a browser without it
  simply navigates). Only with motion allowed; opacity only; a bar is not held while a panel is
  open over the page. Navigation links are fetched ahead, on hover on a wide screen and at the
  touch in the phone tab bar. A page brought back by Back or Forward takes up the appearance, text
  size and saved verses chosen since, and Saved follows a change made in another tab. A gate reads
  the built stylesheet, because a minifier that does not know `@view-transition` drops it silently.
- Two gates: every key the site keeps in the browser must be named on the privacy page
  (`StoredKeysAreDisclosed`), and a companion colour may never be used for text.
- **The wiki's front door.** The home page opens on the system-landscape poster, then *Ten minutes to
  your first search* (clone → `make doctor` → `make dataset` → `serve.py`, with the live search
  simulator limited to three results), the four learning paths as cards (`<!-- sggs:cards -->`, a
  build-time widget over a plain Markdown list) and the three newest releases (`sggs:releases
  limit="3"`).
- **The integrity chain, for engineers** (`docs/data/integrity-chain.md`): one line of scripture from
  the source PDF to a screen, and the gate that proves it at each of six stages — build, pin, serve,
  watch, bundle, launch — every claim cross-read against the code that enforces it.
- **The Brand section has an index** (`/brand/` was a 404) with the palette rendered from
  `docs/brand/tokens.json` at build (`<!-- sggs:swatches -->`): every role, light and dark, and its
  WCAG contrast computed from the file.
- **The wiki watches itself.** `docs-watch` (every six hours) proves `docs.gurbanisoul.com` serves the
  commit its last production deploy shipped and runs the new **live suite** (`docs-site/e2e-live`:
  every API-backed widget against the real API, a line read from `/api/ang/1` verifying exact, axe as
  deployed, no CSP errors) — the same suite runs after every staging deploy. `uptime` probes the
  wiki too. `docs-pins` (Mondays) opens a pull request when a sibling repository changes a file the
  wiki publishes (`tools/docs_pins.py`; with `DOCS_BOT_TOKEN`, else an issue); `docs-freshness`
  (Mondays) lists the pages whose cited code changed since their `verified` stamp
  (`tools/docs_check.py --freshness`). Every one keeps a single issue, closed when green.
- `make review-pack`: the G3 scholar-review pack as one PDF with a sign-off sheet; `make docs-live`,
  `make docs-freshness`, `make docs-pins`.
- **A phone safety net for the Knowledge Base, ahead of its redesign.** The `playwright` check now runs
  the whole suite on the phone project too (iPhone 13, WebKit) as a second step of the same job.
  `frontend/e2e/kb-shell.spec.ts` covers every Knowledge Base route and the 404 page: no sideways
  scroll at 375 px, unique ids, a viewport that still pinch-zooms, and axe in the light and the dark
  theme. What is red today is written down in the spec per page — the pages that scroll sideways
  (`test.fail`) and the axe rule ids each page violates — and both lists can only shrink. The
  overflow baseline is per platform, because the Knowledge Base sets its Latin text in the system
  font: it has a macOS baseline (the font an iPhone renders) and a Linux one per project, recorded
  from the first CI run, so the runners enforce it too.
  `npm run shots` (`frontend/scripts/shots.mjs`) takes a route × width × theme screenshot matrix for
  review. Report-only for now: `web-ci · frontend` compares the committed `webapp/static` with the
  build's text assets (`scripts/ci/check_static_fresh.py`), and `e2e · kb-lighthouse` runs mobile
  Lighthouse on three Knowledge Base pages.

### Changed
- **The Knowledge Base has a new shell.** Twelve pills become five places — Home, Read, Search,
  Explore, Saved — the same on every screen: a slim cloth top bar on a wide screen, a tab bar above
  the home indicator on a phone. A place with several pages (Read: Reader, Nitnem, Index; Explore:
  Themes, Constellation, Verse trail, Contributors, Insights, Raag Clock) lists them in a second
  row. On a 375px phone content now starts within 120px of the top (it was 449px), the footer is
  part of the page instead of fixed over it, and no Knowledge Base page scrolls sideways (the
  Reader toolbar and the Contributors controls wrap; both overflow baselines are empty). Every page
  has its own heading (in the bar on a phone). The pinned-verses button is the Saved place, with
  its count; its drawer is titled Saved and its second tab Connections. The home page carries the
  cloth down into a canopy with the title, and keeps room for the pahar line so nothing jumps.
  Sehaj hides the bars and now always shows an Exit button (a phone has no Esc key). The page
  allows for the notch and the home indicator (`viewport-fit=cover` with safe-area insets), and a
  page of scripture prints as paper: no bars, dark ink, whatever the theme.
  `frontend/e2e/kb-shell-layout.spec.ts` proves each of these on a phone and a wide screen.
- **The Knowledge Base stylesheet is twenty ordered partials** (`frontend/src/styles/kb/*.css`);
  `global.css` only lists them. A move, not a restyle: the built stylesheet is byte-identical (same
  hashed file, same sha256) and `webapp/static` is unchanged. A gate
  (`KbStylesheetIsOrderedPartials`) keeps every partial imported once, in order, with the phone
  control-size rule last.
- **The wiki names both routing states after #205.** Staging routes the five API contexts to their
  own functions; production answers every path with `all` until a later release, after the app is
  live, moves all five at once. The architecture overview,
  bounded contexts, environments, the API page, the roadmap, the release steps (which now carry the
  per-context performance gate), ADR-0011 (an amendment note) and posters 08 and 09 say so; found by
  the docs-freshness gate.
- **Held back from this release (owner decision 2026-10-11): production keeps the single API
  function.** `production.services` in `gateway/routes.json` is empty again, as on v1.3.10, so every
  `/api` path is still answered by `all`. The entry below describes the change as it was merged; it
  ships in a later release, after the app is live, by listing the five contexts again.
- **Production's API contexts each answer from their own function** (runbook services-production,
  step 3). `gateway/routes.json` lists all five contexts for production — reader, search, verify,
  insights, knowledge — so each is answered by its own Vercel function with its own database slice,
  and `all` keeps everything else. The deploy verifies every function at the commit with exactly its
  contexts and runs the golden contract through the new rules before promotion; one context rolls
  back by removing it from the list. Batched into one release because every release is also an App
  Store update (owner decision 2026-09-26). No change to responses: the golden contract pins them.
- **A verified stamp goes stale when the code it cites changes**, not after a fixed number of
  commits: merging a stack of pull requests moved thirteen pages past the old sixty-commit mark
  while nothing they describe had changed. Pages that cite no code still warn at 300 commits.
- **Mermaid diagrams follow the reader's scheme:** each is drawn from both legs of the palette (palette
  colours in `classDef`/`style` lines swap to their dark twins; a label that would lose contrast takes
  the better ink) and CSS shows the matching one. Geometry is rounded to two decimals, so the heaviest
  page is lighter than before (397 KB → 286 KB).
- **Edit links on pinned sibling pages go to the branch** (GitHub cannot edit at a commit), with a
  second link to the exact version the wiki pins.
- The generated API reference sits inside the API group, has an e2e test and passes axe (its
  "required" label and schema panels now use the brand's status red and the page background).
- Glossary hover-cards on the first use of key terms across onboarding, architecture, data, search,
  API and iOS; the phone header keeps "Sri Guru Granth Sahib Ji" whole instead of cutting the title
  mid-word; the brand book states that phase 2 shipped and that the Swift-to-JSON parity test is still
  to be written; stale onboarding links fixed.
- **The wiki's CSP allows inline scripts by sha256 only** (13 hashes; no `'unsafe-inline'`),
  checked by `docs-site/scripts/csp.mjs`; the e2e server sends the production headers, so every
  page's e2e and axe run under the real policy. ADR-0012 amended.
- **The `docs` job equals `make docs`:** types, `check:render`, `check:links` and `check:csp` join
  the build checks; it also runs every night on `integration`, opening one issue while red. The
  `main` ruleset requires `docs` to merge; the product's `deploy-production` does not wait on it
  (`wait_for_checks.py --exclude docs`), so a wiki failure never blocks a product release. `docs-links` also checks the sibling docs and pins its actions by
  SHA. `docs_check` gates the poster legend and the theme's brand colours against the tokens.
- `docs-site/scripts/visual-qa.mjs` proxies `/api` to production (`https://gurbanisoul.com`, was
  the Render rollback origin) and accepts a Vercel bypass for the staging alias.
- **The `docs` check takes about nine minutes, not eighteen.** Lighthouse was two-thirds of it (twenty
  pages, three runs each). A pull request or a push to `integration` now audits five representative
  pages (home, the heaviest page, a poster, a live widget, the largest table); the nightly run and
  every push to `main` still audit all twenty.

### Fixed
- **A wiki title no longer jumps as its font arrives.** Until Source Serif loaded, a title was
  drawn in Georgia, which is a fifth wider: a long title wrapped onto a second line and then
  snapped back, moving the page under it. The heading font is now fetched with the page and the
  fallback is one of nearly the same width; a test measures the shift on every build.
- **Gurmukhi on the wiki is drawn in Sant Lipi everywhere.** Page text was never marked as Punjabi,
  so the rule that gives Gurmukhi its font did not apply to it: in prose, tables, headings, code
  and diagrams it took whatever Gurmukhi font the reader's device had, or none. Sant Lipi now leads
  every font stack; its declared range covers only Gurmukhi and the dandas, so nothing else changes.
- **The search bar fits a 375px phone in every font.** Its `<input>` would not shrink below 20
  characters of the system font, which pushed the Search button off the page in wider fonts: 388px
  (Chromium) and 402px (WebKit) on the Linux runners, on Search and on the new home page.
  `.searchbar input { min-width:0 }`; the two recorded Linux overflows for Search are gone.
- **The closed Study Trail drawer no longer shades the page.** Its shadow was cast from off-screen
  and reached 80px back in — unseen on the old dark page, a grey band down the right edge of every
  Knowledge Base page on paper. The shadow now belongs to the open drawer only.
- The Raag Clock link beside the home page's raags has a full 44px touch target.
- **Found reviewing the themes, fixed before release.** The Constellation's centre label was dark
  text on the accent's text colour (3.8:1): it is a filled control now (`--accent-fill`, its edge,
  `--on-accent`). The header's two buttons used `color-mix()` of the ink for their wash, and the
  build's fallback for browsers without `color-mix()` (Safari before 16.2) was the ink itself — a
  solid square the colour of its own glyph: the wash is a literal now. The Study Trail's coverage
  bars and the skip link carry the edge every brand-gold fill must have. Three captions still
  dimmed by opacity (Themes, Contributors, the Reader's "EN ·" label) use the muted ink. A raag's
  Gurmukhi name in the divergence table no longer takes the theme colour on hover — the
  transliteration shows the link. The contributor "term" chip sits on the proven wash.
- **On the Knowledge Base, Gurmukhi is ink everywhere, and a test now proves it.** The pages
  coloured scripture: composition headings and the ੴ invocation were gold (the invocation with a
  glow and extra letter-spacing), refrain lines were orange on a tinted band, and the composition
  panel set gold inline. Headings and verses are now ink; the refrain is marked by a 3px rule in
  the margin, as in the app. Three more display faults went with them: the constellation tooltip cut
  a verse at 64 characters and set it in a system font (it shows the whole line in Sant Lipi); a
  Gurmukhi search highlight could end inside a word, parting a vowel sign from its consonant (whole
  words are marked); and Gurmukhi outside a `.gm` element — an author's name, a chip, a button —
  fell back to a system font (Sant Lipi now leads the interface font stack, scoped to the Gurmukhi
  block). `frontend/e2e/reverence.spec.ts` walks every rendered Gurmukhi text node on 18 views in
  light and dark, on desktop and phone: 23 distinct faults before, none after. A source gate
  (`ScriptureDisplayInSource`) forbids slicing a line or colouring Gurmukhi inline. No scripture
  text, corpus or API output changes; this is colour and typography only.
- **Nine shell faults on the Knowledge Base, each with a test that failed before the fix**
  (`frontend/e2e/kb-shell-bugs.spec.ts`, desktop and phone). The closed pinned-verses drawer was
  still in the Tab order and closing it dropped focus (it is `inert` until opened, and focus goes
  back to the button that opened it). Controls under 16px made iOS zoom the page on focus (the Ang
  field, the chart selectors, the Raag Clock search). The search box took focus on arrival, which
  raised the keyboard on a phone (desktop only now). The browser's own chrome and native controls
  followed the OS appearance rather than the page's (one `theme-color` meta that follows the page
  theme; `color-scheme` set per theme). The Raag Clock could show a stale pahar after Back or a tab
  switch (it repaints on `pageshow` and when the tab returns). The theme network swallowed the
  wheel and one-finger drags, trapping the page (a plain wheel and one finger scroll the page; pinch
  or Ctrl/⌘ + wheel zooms). Load errors asked the public whether `serve.py` was running. Theme
  links went to `/?q=…`, loading the marketing home before being forwarded (they go straight to
  `/search`). Knowledge Base pages had no favicon link, and no page had an `apple-touch-icon`.
- **The Reader no longer loses the page you are on, and Nitnem keeps your place.** Five faults,
  each reproduced by a test before the fix (`frontend/e2e/reader-nitnem.spec.ts`, desktop and phone):
  on a weak connection a request for an Ang you had already paged past could fail late and replace
  the Ang on screen with an error (a superseded request is now cancelled and can never paint); an
  Ang already being prefetched was fetched a second time when you turned to it; a link to a verse
  (`/reader?ang=…&line=…`) landed with the navigation and toolbar hidden, because the landing scroll
  itself — or the page settling as a chip or the font arrived — counted as reading downwards (only a
  wheel or touch scroll hides them now, and landing is an instant jump); reopening a bani put the
  saved line in the middle of the screen and then saved the line above it, so the place crept back a
  few lines every time (saving and resuming now share one anchor, just under the toolbar); and the
  Gurmukhi size was written inline on every page even when you had never chosen one, which
  overrode the stylesheet (it is written only once chosen; Reader and Nitnem now share one size
  control and one range, 16–40px). No change to how any page looks.
- **Every wiki page is in the sidebar again.** Fourteen of the nineteen sidebar groups rendered empty
  (Start here, Scripture 101, Architecture, Search, the handbook, Process, Brand, Decisions and the
  pinned groups), so 87 of 148 pages were reachable only through search and had no previous/next
  links. Starlight's `autogenerate` matches a page's file path under `src/content/docs`, which this
  site never uses (it reads `../docs` in place). The sidebar is now built from the pages themselves
  (`docs-site/plugins/nav.mjs`; the layout in `docs-site/sidebar.mjs`): eleven sections, short
  labels ("0007 · Three repositories" instead of a 70-character title), pinned sibling pages badged
  in their topic, only *Get started* open by default, and previous/next naming the section
  ("Data overview"). New gates: `check-nav` in `check:all` (every page in the sidebar, no empty group,
  the same sidebar on every page, previous/next everywhere — proven red on the v1.3.10 sidebar), a
  unit test that every published page is placed exactly once, e2e and a live check (on builds that
  announce `nav2`, so the watch on the older production stays quiet). API operations carry a short
  `summary` ("Search the Granth") with the sentence as `description`, so the API reference sidebar
  reads as labels, and its generated pages' *Edit this page* opens `tools/gen_openapi.py`.
- **Docs match the live mail setup and the submission gates.** `support@gurbanisoul.com` is a Zoho Mail alias
  (MX/SPF/DKIM for Zoho, DMARC `p=none` added 2026-09-26); the website README had described Cloudflare Email
  Routing and a `p=reject` DMARC record that never existed. The brand book records G3 and G4 as closed for the
  1.3.10 submission.
- **Two sequence diagrams drew broken paths** (`/data/dataset-pin/`, `/ios/how-the-app-takes-a-release/`):
  the geometry rounding added with the two-palette diagrams also matched *across* compact SVG numbers
  (`3.023.043.021` is 3.023, .043, .021) and could fuse a rounded integer with the next `.05`. It now
  rounds only numbers that start a token, never lets a result fuse, and a test proves every number of a
  real path survives (count and value within 0.005). The every-page e2e check now fails on any console
  error, not only CSP ones — it would have caught this. Found by a pre-release sweep of all 150 pages
  (dark-mode axe, phone overflow, images, console).
- **The contrast report regenerates as committed.** `scripts/brand/contrast_report.py` dropped the
  wiki frontmatter `docs/brand/contrast-report.md` gained when `docs-site/` began publishing
  `docs/`, so the brand book's "edit the JSON, re-run the report, commit both" produced a page the
  frontmatter gate rejects. It now writes the frontmatter, and its new `--check` (in
  `make docs-check`, the `docs` job and a tool test) fails when the committed page is stale.
- **`docs-pins` never loses a bump to a bad token.** Its first run with `DOCS_BOT_TOKEN` failed with a
  403: the token authenticated but could not push (its resource owner or approval), and the run just
  went red. It now proves the token with a dry-run push first and falls back to the issue — naming the
  cause — when the token is missing, cannot push, or the pull-request step fails. The runbook shows
  how to create the token. Closing that issue uses the workflow's own token, so the bot token needs
  only Contents and Pull requests (its first successful run opened #212, then failed closing the
  issue with a token that rightly had no Issues permission).
- **The wiki's deploy pipeline.** Staging refuses to be the docs project's first Vercel deployment
  (the first one became production on 2026-09-26 and served an `integration` build at
  `docs.gurbanisoul.com`) and fails unless its own deployment is a preview. Production's rollback
  target is the deployment the domain actually serves (`scripts/ci/vercel_api.py`), not the newest
  production deployment, which can be a failed, never-promoted build; the rollback runs only after a
  failed public smoke; every production failure opens an issue that says whether production changed,
  and a `main-guard` job reports a push to `main` whose `docs` job failed. Concurrency groups carry
  the event, so a manual or nightly run can no longer cancel a staging deploy.
- **The docs smoke fails on any redirect** (the `trailingSlash` loop would have passed a lenient
  check), checks `/api/meta`, and finds its poster on the architecture page instead of skipping it.
- Two wiki links that 404ed: the reader is `/reader?ang=N`, and the website has no verify page.
- The status strip's "checking /api/health…" state measured 3.17:1 (the whole chip was dimmed); only
  its dot dims now. Found by the live suite on production; a mocked test now holds axe on that state.
- **`apply_rulesets.sh` could weaken branch protection:** it PUT each committed ruleset as-is, which
  resets keys the file does not mention (both trunks have `require_extra_approval_for_unattributed_changes`
  on). It now merges the file into the live ruleset (`scripts/gh/merge_ruleset.py`, tested) and
  takes `--dry-run`.

## [1.3.10] — 2026-09-25 — the API on Vercel functions in production, the engineering wiki

No change to the scripture text, the corpus or the database bytes (`cb6775ff…`). Every legacy
`/api/*` response is byte-identical: the golden contract pins it, and production now replays it
against the new deployment before that deployment goes live.

### Added
- **The wiki launches.** An Open Graph card for every page, prerendered at build in the wiki's
  style (satori + resvg, static fonts; only the ੴ glyph is Gurmukhi); the 404 page and the cards
  are tested; Lighthouse runs on twenty pages and axe on every page the build produces; the smoke
  checks a card; `docs-site/scripts/visual-qa.mjs` shoots every section in light, dark and phone
  width for the owner's walkthrough; the launch runbook (`docs/process/runbooks/docs-site.md`):
  one-time setup, the staging walkthrough, DNS cut-over, production smoke, rollback, the routine
  after launch, the sibling README links and the open review items.
- **Learn and contribute on the wiki.** Four learning paths (platform engineer, data engineer, iOS
  engineer, reviewer or scholar) with progress remembered in the browser (`<sggs-progress>`); six
  exercises runnable with `make` targets alone, each with expected output and a self-check quiz;
  five contributing guides (writing a page, a diagram, a poster, a widget, the docs gates).
  Reference pages rendered at build: the repository map (`docs/reference/repo-map.json`, checked
  by `tools/gen_repo_map.py`), the contributors to the Granth (generated by
  `tools/gen_contributors.py` from `frontend/public/contributors.json`), releases (from
  `CHANGELOG.md`, with a filter) and the decisions timeline (from `docs/adr/`).
- **Scripture 101 and the glossary.** `docs/scripture/` — what Sri Guru Granth Sahib Ji is, the
  structure (poster 13, every number read from the pinned database), Vaars, saloks and pauris, the
  Bhatts and the Swaiyye, Gurmukhi and Unicode, transliteration and the fold, the Answer Protocol
  for engineers — each marked *explanation, not scripture; scholar review pending (G3)*, with the two
  cited lines verified against the database by the docs gate (the docs job now installs the pinned
  database for that). The glossary grows from 13 to 87 terms in four groups; `[[Term]]` in any page
  becomes a hover-card with the definition and a link (`remark-terms`, `<sggs-term>`), and an unknown
  term fails the build. Self-check quizzes (`<!-- sggs:quiz -->` + a ```quiz fence, `<sggs-quiz>`)
  on three pages.
- **The iOS app on the wiki.** `docs/ios/` — the iOS app (inputs by pin, promises), how the app
  takes a release (vendor sync, one number, the ledger, `check_release_complete.py`), contract and
  parity (the Swift suites; the Swift fold read from the source), database pair and launch
  integrity (poster 12: the archive's gates, the launch-integrity ladder, the bookmarks store
  ladder), Nitnem for engineers (the registry as pointers over the verbatim corpus, the separate
  reviewed layer, variants, numbering, the Nitnem day). gurbani-soul-ios's own docs (launch and
  test plans, listing, Nitnem spec, runbooks, ADR, contributing) and the tooling excerpted here are
  pinned in `docs-site/sources.lock.json` and published under `/ios/…` with the canonical banner.
- **Delivery, CI and operations on the wiki.** Posters 10 (the CI gates map) and 11 (the delivery
  pipeline) on the CI gates and branching pages; every page under `docs/process/`,
  `docs/engineering/` and `docs/architecture/` now carries a `verified: {commit, date}` stamp (read
  against the code; `tools/docs_check.py` requires it and warns when it falls 60 commits behind);
  the `docs` job becomes a required check on `integration` (`.github/rulesets/integration.json`;
  the owner applies it with `scripts/gh/apply_rulesets.sh`); a weekly external-link check
  (`docs-links.yml`, lychee, policy in `.lychee.toml`) that opens an issue and never blocks; an
  **Archive** page listing the design notes and audit reports with what superseded them; the
  completed org-transfer runbook moves to the archive. Corrections while stamping: the fold's three
  homes and the current `comp_id` counts in the invariants, staging's API functions and the
  data-rollback path in the process pages.
- **Search, verification and the API on the wiki.** `docs/search/` (modes and tiers, the Roman
  fold, the verification engine, harnesses and golden vectors) and `docs/api/` (the API, contract
  and OpenAPI, versioning and caching, plus `routes.md` **generated** by `tools/gen_route_table.py`
  from `serve.ROUTES`, `_CACHEABLE` and the OpenAPI declarations, checked for drift in the docs
  job). `search-waterfall.md` rewritten from `do_search`. Posters 05 (the search waterfall), 06 (the
  fold in three places) and 07 (the verification engine). New widgets: `<sggs-waterfall>` (runs
  `/api/search` and lights the tier that answered), `<sggs-verify>` (runs `/api/verify` and lights
  the verdict rung) and `<sggs-api-try>` (a try-it console for any route, form from the OpenAPI
  spec, copy-as-curl). `tools/docs_check.py` now fails if a search `mode` literal in the code is not
  named on the waterfall page and poster, or if the verify thresholds in the code differ from the
  poster's.
- **Data & pipeline on the wiki.** `docs/data/` — overview, anatomy of a line record (poster 03
  and a live Ang explorer over `/api/ang/{n}`), corpus pipeline and gates (poster 04, with code
  read from sggs-data at the pinned commit), the dataset pin, and the editorial ledger (4 rules,
  11 applications). sggs-data's canonical documents are published beside them by pin
  (`docs-site/sources.lock.json` now pins sggs-data at a commit with the sha256 of every file) with
  a "pinned copy" banner, and GitHub links to those documents stay on the wiki. New widgets:
  `<sggs-ang-explorer>` and `<!-- sggs:code -->` (a build-time excerpt from the real source, never
  a pasted copy; the build fails if the file or symbol is missing). The known-issues page is now a
  release timeline.
- **Posters and walkthroughs.** Four large process posters (system landscape, three repositories
  and pins, request lifecycle, bounded contexts and the gateway), generated from declarative specs
  in `docs-site/posters/` by the poster kit into `docs/diagrams/posters/` (checked for drift in CI),
  inlined on the site as step-through walkthroughs with a zoomable lightbox (`<sggs-walkthrough>`);
  new pages: request lifecycle, bounded contexts and the gateway, three repositories and pins,
  diagrams and posters (the spec and how to add one).
- **Onboarding track.** `docs/onboarding/` — your first week, how the three repositories fit, run it
  locally, your first pull request, who to ask, and the reverence checklist for working with sacred
  text as an engineer; plus a `CODE_OF_CONDUCT.md`. First group in the wiki's sidebar.
- **The engineering wiki is a docs site.** `docs-site/` (Astro Starlight) renders the Markdown in
  `docs/` — unchanged, still PR-reviewed and GitHub-rendered — at docs.gurbanisoul.com with search,
  a sidebar, dark mode, brand-themed Mermaid rendered to accessible SVG at build, an API reference
  generated from `contract/openapi.json`, and a live production status strip. Sibling repositories'
  docs will be published by pin (`docs-site/sources.lock.json`, `tools/fetch_sibling_docs.py`).
  `tools/docs_check.py` gates every page (frontmatter, links, widgets, palette, the scripture
  quotation rule, site configuration) in the required `python` check; the new `docs` check builds
  the site with links validated and runs unit, end-to-end, accessibility and budget tests; deploys
  are CI-gated (`deploy-docs.yml`). ADR-0012. Every published page gained a `title`/`description`
  frontmatter block and every existing diagram an accessible title.

### Changed
- **The App Store links are a launch-day switch.** `frontend/src/site.ts` now commits Apple's app id
  (`6812982384`) and product URL, and a build-time flag `APP_STORE_LIVE` (true only when the build
  env sets `PUBLIC_APP_STORE_LIVE=1`) decides what every render site shows: "Coming soon" with no
  store link, Smart App Banner or JSON-LD `installUrl` (the default), or the live links everywhere.
  Launch day is a Vercel env var plus a redeploy of the same commit, so the site keeps the version
  the App Store build carries (runbook: deploy.md, "Launch-day App Store switch"). The landing
  `@smoke` spec and the built-HTML gate accept exactly those two states and never a mix; the new
  `AppStoreSwitch` gate keeps the flag env-only and every render site keyed on it.
- **fflate 0.7.5 in the web build** (#197, GHSA-px8p-9vwx-vf98): an npm override replaces the 0.7.3
  that satori pulls in; build-time only, and the OG cards are byte-identical.
- **Production's API moves onto the Vercel functions.** `gateway/routes.json` sets production to
  `api_platform: vercel` with no per-context services, so every `/api` path on gurbanisoul.com is
  answered by `all` — the same `serve.py` handler and pinned database, now inside the web project.
  `deploy-production` checks every function (ready, this commit, its contexts, API files not
  published) and runs the whole golden contract on the unaliased deployment before promoting it.
  Vercel Git previews are off (`git.deploymentEnabled: false`); review web changes on staging.
  Render keeps deploying every release as the rollback target (runbook: services-production).
  The deploy runbook's gate table and diagram describe the new checks; its preview-check section
  and staging notes no longer assume Git previews or Render staging services.
- **The API runs as Vercel functions on staging.** Each bounded context is a Python function in
  the web's own Vercel project (plus `all`, the whole API), generated at deploy time from the pinned
  database by `tools/build_api_functions.py` — the same `serve.py` handler, each function with its
  proven slice and the commit it was built from, refusing to load if its slice lacks a declared
  table. Routing is still generated from the route table (`tools/gen_gateway.py`), now as internal
  rewrites. The build is refused if a function would bundle anything but its own code and database,
  or if a database would be published as a static file; every staging deploy checks each function's
  readiness at the commit, the routing, and the whole golden contract. Staging no longer uses Render
  (`render.yaml` and the Render deploy script are removed). Production keeps the Render API; its
  deployments carry the functions, unrouted, until it is moved (ADR-0011,
  `docs/process/runbooks/services-production.md`).

## [1.3.9] — 2026-09-25 — services on staging, a versioned API, continuous verification

No change to the scripture text, the corpus, the database bytes (`cb6775ff…`) or any page. Every
legacy `/api/*` response is byte-identical (the golden contract pins it).

### Added
- **Services, on staging.** Every bounded context runs as its own service on staging
  (`sggs-staging-reader`, `-search`, `-verify`, `-insights`, `-knowledge`): one image with
  `SGGS_MODULES`, each serving a database slice cut and proven at build time, deployed at the exact
  commit through the Render API. The gateway's routing is generated from the route table
  (`tools/gen_gateway.py`, `gateway/routes.json`); every staging deploy proves each context answers
  through the gateway (`X-Service`) and replays the whole golden contract through it. Production
  still runs the single API (ADR-0010; `docs/process/runbooks/services-production.md`).
- **`/api/v1/*`** serves every route with the same response bodies as `/api/*`, with strict
  semantics for new clients and the coming service gateway: an unknown endpoint is 404 (not 400) and
  every error is `{"error": {"code", "message", "request_id"}}`. Legacy `/api/*` is byte-identical
  (the golden contract pins it); the OpenAPI description documents both.
- **Request ids.** Every API response carries `X-Request-Id` (reusing a valid incoming id or
  Vercel's `x-vercel-id`, else a random one), and the access log line records it, so one request
  can be followed from the CDN to the API. A startup line records version, commit, dataset and
  enabled modules. The log still never contains a query string, IP or user agent.
- **Data canary** (`tools/data_canary.py`, workflow `data-canary`, `make canary`): every 6 hours
  production is proven to serve exactly the pinned scripture — a random sample of 500 lines and
  12 random Angs (plus Angs 1, 712 and 1430), fetched from the API origin and through the public
  site's CDN, compared byte for byte with the pinned database, and the golden contract replayed
  against production. A difference opens one issue; the printed seed replays it.
- **`X-Service`** on every response names the service that answered (`all` for the single API).
- **Service slices** (`tools/slice_db.py`, `make slices`) and a **latency baseline per context**
  (`tools/perf_baseline.py`, `docs/perf/baseline-2026-09.json`) that the service split is held to.

### Changed
- **The CDN cache is purged after every deploy goes live.** Vercel caches the proxied scripture reads
  for up to an hour and does not promise a deploy clears them; both deploy pipelines now purge it.
- **`verify.py` opens the database immutable and query-only**, like every other connection.

### Fixed
- The data canary ran its tool from `main`, which predated it; it now runs from its own commit and
  checks production against `main`'s pin and contract (first run: PASS).

## [1.3.8] — 2026-09-24 — three repositories: data, platform, app

No change to the scripture text, the corpus, the database bytes (`cb6775ff…`), the API's
behaviour or any user-facing page. The project is now three repositories, each owning one thing,
joined by pinned, hash-verified artifacts.

### Changed
- **Data → `Algorythmos-AI/sggs-data`.** The corpus, database, rebuild pipeline, scripture gates,
  editorial ledger and their evidence moved there with their history. This repository pins the
  database it serves in `dataset.lock.json` (sggs-data commit + sha256 + size) and installs it only
  through `scripts/data/fetch_dataset.py`: streamed, sha256- and size-verified, atomically
  installed, cached by hash. CI, the API image build and `make dataset` all use it; the image makes
  the file read-only.
- **App → `Algorythmos-AI/gurbani-soul-ios`.** The iOS app moved there with its history. It vendors
  this repository's golden contract at a pinned platform release and keeps the one-number policy
  itself (`MARKETING_VERSION` == the vendored platform release; an App Store upload must be built
  against platform `vX.Y.Z`). Each build records the platform commit it was built against;
  `scripts/release/check_release_complete.py` reads that ledger from the app repository.
- **This repository is the platform (API + web).** The `integrity` check now proves the pin: the
  lock and `contract/_meta.json` name the same object, sggs-data publishes it at the pinned commit,
  and the installed database passes `quick_check` with 60,658 lines over Angs 1–1430. The contract
  and OpenAPI generators, the HTTP contract replay and the search harnesses live in `tools/`
  (adversarial inputs in `qa/chaos/`). `check_versions.py` checks this repository's five strings.

### Fixed
- The Nitnem placement report was written into the app's docs folder by the data rebuild; it now
  lives in the data repository (`validation/banis/`), and a test keeps the rebuild inside its own
  tree.

## [1.3.7] — 2026-09-24 — contract-first API, modular services, private translation sources

No change to the scripture text, the corpus, the database or any user-facing behaviour. The API is
now organised as the bounded contexts that become the platform's services, and its contract is
enforced over HTTP.

### Added
- **Golden contract over HTTP** (`pipeline/contract_http.py`) — the same projections the golden
  vectors record, replayed against any running API; CI runs it against the booted server and the
  production Docker image, and it passes against production.
- **OpenAPI 3.1 contract** (`contract/openapi.json`) for all 26 routes — schemas inferred from real
  responses, drift-checked against the route table.
- **Bounded-context modules** (`webapp/sggs/`: core, search, reader, verification, insights,
  knowledge), each declaring the tables it reads — enforced by an SQLite-authorizer test.
- **`SGGS_MODULES`** runs any subset of contexts from one image (default `all`); **`SGGS_DB`** selects a
  database slice; **`/healthz`** and **`/readyz`** health endpoints (the Docker health check uses
  `/readyz`); a split service refuses to start on an incomplete database.

### Changed
- `serve.py` is now the composition root (route table, HTTP layer, startup); every former
  `serve.*` name is re-exported, so all callers are unchanged.
- The English translation source files moved to a private source archive; rebuilds fetch them with
  `scripts/data/fetch_translations.sh`, verified against committed checksums.

### Fixed
- `gen_golden_vectors.py` no longer mistakes a `--flag` for the database path.

### Data

## [1.3.6] — 2026-09-24 — data-integrity hardening, reproducible builds, editorial ledger

No change to the scripture text, the corpus, the database or any user-facing behaviour. This
release hardens how the data is built, proven and governed, and makes the repository
organisation-ready.

### Added
- **Editorial ledger** (`audit/editorial-ledger.jsonl`) — the register of every transform the
  pipeline applies to the source text, and a CI gate (`pipeline/ledger_check.py`) that fails any
  scripture change or new `fix_text` rule without a registered, reviewed entry. It records
  4 editorial rules applied at 11 places (Angs 573, 586, 727, 1354, 1358, 1387, 1398, 1402, 1406,
  1408, 1409); the 8 not previously itemised were reviewed and approved on 2026-09-24 (gate G3).
- **Install integrity gate** (`pipeline/db_integrity_gate.py`) — `integrity_check`,
  `foreign_key_check`, FTS5 `integrity-check` against the content table, required tables and the
  60,658-line / 1,430-Ang shape, all before a database may be installed.
- **Reproducible builds** — one build clock (`SOURCE_DATE_EPOCH`), sorted inserts and
  deterministic tie-breaks; `scripts/data/compare_builds.py` proves two builds identical table by
  table (three full rebuilds with different hash seeds: 56/56 tables identical).
- **Dataset fingerprints** (`pipeline/sggs_integrity.py`, `audit/dataset-fingerprint.json`) — a
  content identity for every table, every FTS5 index (via `fts5vocab`), `scripture_sha256` and
  `t0_sha256`, identical across SQLite versions; CI verifies the committed database against it.
- **Engineering handbook** (`docs/engineering/`) and delivery tooling under `scripts/` with Make
  targets (`pr-checks`, `release-preflight`, `watch-deploy`, `verify-prod`, `scripture-diff`,
  `ledger-check`).

### Changed
- The rebuild installs the corpus and database atomically (temp file, fsync, verified sha256,
  `os.replace`), proves the corpus before installing it, and refuses a source PDF whose hash
  differs from the reconcile attestation.
- Design documents moved to `docs/design/` and point-in-time reports to `docs/reports/archive/`;
  process docs corrected to match the real rulesets and Render Blueprint.
- The version is kept in 7 places (the retired agent-guidance file is no longer one).

### Fixed
- Translation loading and the trigram index can no longer fail silently during a rebuild.
- `golden_test.py` fails instead of skipping its corpus checks when the corpus is missing.

### Data

## [1.3.5] — 2026-09-23 — gurbanisoul.com v2, compositions as one work, widget fixes

### Added
- **Asa Di Vaar as printed** — a second, non-default `printed` variant of the Vaar in Raag Asa
  (Sri Guru Granth Sahib Ji · Ang 462–475, 637 lines, twenty-four pauris with their saloks),
  alongside the existing `kirtan` form that keeps the chhants from Ang 448–451 interleaved. The
  Nitnem default is unchanged, so every existing reading position and deep link still resolves to
  the kirtan form.
- **Range-defined banis in the registry** (ADR-0006 §4) — a bani may be declared by our own line-id
  ranges instead of a ShabadOS membership list. Every range carries verbatim text anchors that
  `build_banis.py` and `guard_banis.py` re-check, so a corpus rebuild that shifted ids would fail
  the build rather than quietly point a bani at different verses.

### Changed (iOS)
- **The Index's major compositions open their own reader.** Tapping Sukhmani Sahib, Asa Ki Vaar,
  Anand Sahib, Bavan Akhri, Sidh Gosht or Dakhni Oankaar now pushes that composition's reader onto
  the Explore stack — cover, contents, saved position, verbatim text cited by Ang — instead of
  switching to the Ang reader and landing mid-page. Back returns to the Index; the tab bar stays
  where it was. A card falls back to opening its Ang when a DB profile carries no bani registry.
- **"More compositions"** — the rest of the scripture shelf (Anand Sahib's six pauris, Salok
  Mahalla 9, Shabad Hazare, Barah Maha, Lavan) is now reachable from the Index. Banis that contain
  the separate Sri Dasam Granth / Ardaas layer stay on the Nitnem surface that labels them.
- **Reading position is one fact.** A composition read from the Index and the same bani read from
  Nitnem share the saved position and the "read today" seal.
- `sggs://composition/<key>[?variant=]` opens a composition; `sggs://bani/<key>?variant=` now
  honours the named form, so a Live-Activity tap on the printed Vaar can no longer reopen the
  kirtan one.

- **A composition opens on its own cover** — title, the Ang range it occupies, how many
  ashtapadis or pauris it runs to, about how long it takes, what it is, and one action that either
  begins it or returns the reader to the stanza they stopped at.
- **Long compositions page by their printed rhythm.** Sukhmani Sahib now steps ashtapadi by
  ashtapadi instead of showing "Part 1 of 3" (its three registry groups are the opening salok, the
  entire body, and the salok again). Rehras Sahib and Aarti keep part navigation.

### Fixed (iOS)
- **Hukam widget citation always reads in full.** The large widget drew "Sri Guru Granth Sahib Ji
  · An…" because "Tap to read the shabad" shared the citation's row; a 4-digit Ang truncated the
  medium widget too, and every size truncated at larger text sizes. The action now sits beside the
  citation only when both fit whole, otherwise drops to its own line, and a citation too wide for
  one line wraps (keeping "· Ang N" together) instead of truncating. Widget text size is capped at
  xxxLarge so the verse, ੴ and citation always fit; the shabad it opens still scales without limit.
- **Raag Now countdown targets the real boundary.** The next-watch time kept the entry's seconds
  (so the widget could still say "1 min" at the moment of the flip) and was an hour off across a
  daylight-saving change. It is now the boundary's wall-clock time, resolved through the calendar
  exactly as the timeline places its entries. The widget snapshot fixture also rendered pinned
  entries against the real clock, which is what made them read "next watch in 4 days, 18 hrs".
- **Constellation shows theme names, not raw ids.** Bubbles, the picker, the header, the cluster
  sheet and VoiceOver read "Dukh Sukh", not "Dukh_Sukh"; the Theme Network labels and the raag
  progression legend are fixed the same way. Display only — ids still drive queries and deep links.

### Fixed (web)
- **Hero text is legible over the artwork** — measured, not eyeballed: the eyebrow read 2.29:1 on
  phones and the lede 3.84:1 over the lit dome; every text-over-photo block is now at least 4.59:1.
- **No strip of page colour above the Home and The watch heroes** — the nav height is one shared
  token instead of a hard-coded offset that was 7px short on desktop.
- **Gold buttons stay readable in dark mode** — link buttons had been drawn gold on gold.
- **Website screenshots match the app** — the Constellation shots showed raw theme ids
  ("Dukh_Sukh") that 1.3.5 fixes in the app; recaptured in light and dark.

### Data
- Registry only: 637 new pointer rows in `bani_lines`, one new row in `banis`. **Scripture, corpus
  and every pre-existing table are byte-identical** (`diff_scripture.py`: no column changed;
  `guard_scripture.py`: all 46 tables match the Step-0 baseline).

### gurbanisoul.com v2 — PR A: foundations (web/presentation, tests and docs only)
Scripture, corpus and DB byte-identical; no page-layout change yet (the story layouts land in PR B).
- **Light-first marketing site** — with no stored choice every marketing page renders light, even on
  a dark OS: `Marketing.astro` pre-paint defaults to `light`, `scripts/theme.ts` gains
  `setDefaultTheme()` (the Knowledge Base keeps `system`), `landing.ts` sets it before `initTheme()`,
  and the OS-appearance dark block is removed from `marketing.css`. An explicit choice still wins
  and is shared with the Knowledge Base. The theme cycle on marketing pages is now ☀ → ☾ → ◐.
- **`theme-color` follows the page** — `Seo.astro` takes `themeColor="auto"|"light"`; the marketing
  shell emits one `#themeColorMeta` that `applyTheme()` keeps in step (`#FBF7F0` / `#171412`).
- **One marketing footer** — `MarketingFooter.astro` (brand block + Product · Learn · Support · Legal
  columns in one `nav[aria-label="Footer"]`, data-driven credits from `IMAGE_CREDITS`) replaces the
  five hand-copied footers on Home, Features, The watch and the Learn pages. `/support` gains a
  `#contact` anchor for "Report a text error".
- **Design system building blocks** in `marketing.css` (additive): `--maxw` 1200, `--sec` /
  `--sec-thin` rhythm, `.h-story` / `.h-statement` / `.body-lg` / `.detail`, `.chapter-no`,
  `.gold-hair`, `.surface-paper` / `.surface-warm`, a real `.band` rule, dark-in-dark surfaces,
  `.story-grid` (12-col, 5/7 · 6/6 · 7/5 · 4/8, `.story--flip`, text-first on mobile), `.proof`,
  `.mosaic`, `.photo-band`, `--shadow-device`, motion-safe hover + `.reveal[data-delay]`.
- **Components** — `DeviceFrame` gains `kind="ipad"`, `frame={false}`, `eager`, `sizes` (iPhone
  output unchanged); new `PhotoBand`, `LegalPage` (sticky contents rail, not yet adopted) and
  `MarketingFooter`; `landing.ts` adds `wireTocActive()` and a motion-safe ≤12px hero-phone drift.
- **Imagery credits** — `IMAGE_CREDITS` entries now carry `file` (+ optional `url`, `source`);
  `frontend/src/covers.ts` (`LEARN_COVERS`) is ready for Learn covers; NOTICE.md credits the artwork.
- **Gates** — `test_imagery_is_credited` flipped for credited Unsplash photos (one credit per file,
  every maker on the page and in NOTICE.md, `https://unsplash.com/@` urls);
  `test_marketing_page_weight_budgets` (60 KB per marketing page, 48 KB per Learn page, 340 KB
  images); `test_marketing_pages_eager_discipline`; alt text on every marketing page;
  `test_marketing_pages_have_no_kb_shell`; `test_home_has_rhythm` (expected failure until PR B).
- **e2e** — new `photo-bands.spec.ts`; `landing.spec` proves the light default under a dark OS;
  `transitions.spec` makes the dark choice in one click.
- **Docs** — `docs/website/README.md` image policy rewritten for v2 (Unsplash licence facts,
  respectful selection, credit shape, file locations, budgets, shot pipeline).

### gurbanisoul.com v2 — PR B: Home, Features and The watch
- **Home is a 14-section product story** with real rhythm — a dark hero, light stories, a photo
  band and three warm-ink chapters: a proof strip, the Ang 1 verse, Reader, Search, Nitnem, the
  Raag Clock, widgets and Live Activity, Explore, verbatim by construction, private by design,
  Learn with photo covers, and a download band.
- **`/features`** becomes eight chapters with real app screenshots (iPhone and iPad, light and
  dark), a traditional-saroop before/after strip and an accent strip.
- **`/watch`** gains a dark hero, an eight-pahar timeline, fixed vs. solar watches, and where the
  traditions disagree — the gated live arc is unchanged.
- The saroop copy makes no pixel-match claim to the printed Bir, in line with the Support FAQ.
- `test_home_has_rhythm` now passes for real; the four old app screenshots are removed.

### gurbanisoul.com v2 — PR C: Privacy and Support on the Gurbani Soul site
- **`/privacy` and `/support` move onto the Gurbani Soul site** — page hero, a contents rail
  (chips on phones) and the shared footer — instead of the Knowledge Base shell. The paths are
  unchanged, so the App Store URLs and the app's in-app links keep working.
- **Privacy policy correction.** It said the website had "no analytics"; the Gurbani Soul pages do
  load Vercel Web Analytics, which sets no cookies. The policy now says so plainly, and "no
  analytics" applies to the app, which remains true. The newsletter provider is disclosed only
  where its sign-up form appears. The website section now also lists everything the site keeps in
  your browser, and discloses the web Raag Clock's optional location use (asked only when you
  choose solar mode, rounded to about 100 m, kept in the browser, never sent). Home's privacy
  line now says plainly that the no-analytics promise is the app's. Last updated 23 September 2026.
- **Support** gains a contact card, a question jump list, and FAQ questions as proper headings
  (the FAQ structured data is unchanged).
- **Navigation:** Features · The watch · Learn · Support · Privacy · Knowledge Base.
- Social preview cards for both pages; privacy and support join the marketing gates.

---

## [1.3.4] — 2026-09-22 — gurbanisoul.com: a next-level marketing site

The public site becomes a real, **multi-page** marketing property for Gurbani Soul — redesigned,
SEO-ready, with a Learn section — while staying scripture-faithful (Gurmukhi-only on the web; every
quoted line generated **verbatim** from the corpus and gate-checked). Web/presentation, docs and
tests only; scripture, corpus and DB **byte-identical** to 1.3.3. Under the one-number policy,
iOS **1.3.4 (1)** is re-archived at the same version with no app-code change.

**Highlights**
- **Soul-Gold redesign + accessible nav** — dark-first editorial design; sticky nav with a mobile
  `<dialog>` menu (focus trap, Esc, scroll lock); theme toggle shared with the Knowledge Base.
- **Multi-page structure** — Home (hero + verse + overview grid + trust strip), **/features**, and
  **/watch** (the Raag Clock, properly composed with the live pahar/raags). Nav = real routes with
  path-based active state; ClientRouter page transitions. The Knowledge Base keeps its own name/theme.
- **Real hero + app screenshots** — a two-column hero on the owner's artistic rendering of Sri
  Harmandir Sahib at sunset (no saroop in frame), with a floating iPhone showing the real Reader; the
  device frames across the site use real public-profile screenshots.
- **Learn** — 8 evergreen articles for reach; scripture quoted only via a component that renders the
  verbatim DB line (build fails on drift), every explanation labelled per the Answer-Protocol. The
  article explanations passed a **Granthi review** (2026-09-22).
- **SEO / structured data / feeds** — canonical + Open Graph + `theme-color` + Smart App Banner
  scaffold; generated sitemap (hreflang) and RSS; build-time OG share cards; JSON-LD (Organization,
  WebSite+SearchAction, SoftwareApplication, Article, BreadcrumbList, FAQPage).
- **Privacy & security** — Vercel Web Analytics loaded only on `gurbanisoul.com` (no-op elsewhere,
  cookieless); an **enforced CSP** (proven zero-violation across every route first); an env-gated
  launch-notice sign-up that ships nothing until configured.


### Added — growth & polish (PR4)
- **Structured data (JSON-LD)** via `JsonLd.astro`: the landing (`/`) now emits **Organization**
  (Algorythmos Pty Ltd), **WebSite** (with a `SearchAction` → `/search?q={search_term_string}` on the
  canonical host) and **SoftwareApplication** (Gurbani Soul, iOS, `offers.price "0"`, no
  `aggregateRating`; `installUrl`/`url` added only once `APP_STORE_URL` is set); **`/support`** emits
  a **FAQPage** generated from the same data array that renders the visible `<h4>`/`<p>` FAQ, so the
  two can never diverge.
- **Launch-notice sign-up** (`Newsletter.astro` + `scripts/newsletter.ts`, wired through the
  idempotent `landing.ts` `init()`): **env-gated** on `PUBLIC_NEWSLETTER_FORM_URL` (Buttondown). Unset
  in CI/local/this build ⇒ **no section, no form, no Buttondown reference** in the built HTML. When
  set: email-only, `mode:'no-cors'` submit with an off-screen honeypot, inline confirmation/offline
  status, and a working no-JS native POST. Honest copy (a launch notice, not a "newsletter"), no
  tracking.
- **CSP is now enforcing.** `frontend/vercel.json` flips `Content-Security-Policy-Report-Only` →
  `Content-Security-Policy` (same directive string), gated on `frontend/e2e/csp.spec.ts` proving
  **zero** `securitypolicyviolation` events across **every** route (marketing + Knowledge Base +
  `/learn/*`) under the enforced header, on load and after theme-toggle / mobile-menu (46/46 green,
  desktop + mobile).
- **Gates**: `JsonLdInvariants` and `NewsletterPrivacy` (repo gates). `NoSecretsInFrontend` no longer
  forbids the `PUBLIC_NEWSLETTER_FORM_URL` env-var *name* (its *value*/host is covered by
  `NewsletterPrivacy`); `ExternalRequestAllowlist` allows the `schema.org` JSON-LD vocabulary URI.
- **e2e**: `csp.spec.ts`, `newsletter.spec.ts` (env-unset assertions + documented skip for the
  enabled path), `headers.spec.ts` (`@smoke`, remote-only; no-op locally).
- **Docs**: `docs/process/runbooks/newsletter.md`; Newsletter/JSON-LD/enforced-CSP sections in
  `docs/website/README.md`; `PUBLIC_NEWSLETTER_FORM_URL` listed in `docs/process/environments.md`.

Web/presentation, docs and tests only — scripture, corpus and DB byte-identical.

### Added — web foundations (PR1)
- **Shared SEO/social/PWA head** (`frontend/src/components/Seo.astro`) used by both the marketing
  shell and the Knowledge Base (`Base.astro`): canonical, Open Graph/Twitter, `theme-color`,
  `<link rel="manifest">`, and the `apple-itunes-app` Smart App Banner (once `APP_STORE_ID` is set).
- **Routes manifest** (`frontend/src/routes.ts`) driving a **generated sitemap**
  (`src/pages/sitemap.xml.ts`, fixed `lastmod`, self-referencing `en`/`x-default` hreflang) and an
  **RSS feed** (`src/pages/rss.xml.ts`, "Gurbani Soul — Learn", empty until PR3). Deleted the static
  `public/sitemap.xml`.
- **OG image cards** (`src/pages/og/[slug].png.ts`) rendered at build with satori + @resvg/resvg-js
  (gold ੴ, title in Source Serif 4, wordmark); byte-deterministic, ≤ 150 KB each.
- **Privacy-scoped analytics** (`frontend/src/components/Analytics.astro`): Vercel Web Analytics
  loaded only on `gurbanisoul.com`; a no-op everywhere else. `JsonLd.astro` helper added.
- **Design tokens for the web** (`frontend/src/theme.ts`, mirrored to `styles/marketing.css`), kept
  equal to `docs/brand/tokens.json` by the `WebThemeMatchesTokens` gate.
- **Fonts**: a Latin subset of **Source Serif 4** (`public/fonts/SourceSerif4-latin.woff2`, ≤ 130 KB,
  `scripts/subset-serif.sh`). **PWA**: `public/site.webmanifest` + `public/icons/*`
  (`scripts/gen-icons.mjs`).
- **Theme module** (`frontend/src/scripts/theme.ts`) extracted verbatim from `core.ts` so the
  toggle is shared; behaviour identical.
- **Security headers** (`frontend/vercel.json`): `Content-Security-Policy-Report-Only` (not yet
  enforcing), HSTS (preload), `Permissions-Policy`, `Cross-Origin-Opener-Policy`, and immutable
  cache for `/og` and `/icons`.
- **Config**: `@astrojs/mdx`, i18n scaffolding (`en`/`pa`, no default prefix, no `pa` pages yet),
  hover prefetch. **Deps**: `@astrojs/mdx`, `@astrojs/rss`, `satori`, `@resvg/resvg-js`, `sharp`
  (exact), and `@types/node` (dev).
- **Gates**: `SeoInvariants`, `SitemapInvariants`, `RssInvariants`, `ExternalRequestAllowlist`,
  `SmartBannerConsistency`, `NoSecretsInFrontend`, `WebThemeMatchesTokens` (repo gates) and
  `StaticRoutes` (`test_serve.py`). `Landing.astro` renamed to `Marketing.astro`.

Web/presentation, docs and tests only — scripture, corpus and DB byte-identical (`git diff -- corpus
db` empty). The landing and every Knowledge Base page render exactly as before.

## [1.3.3] — 2026-09-22 — gurbanisoul.com: landing page, canonical domain, great docs

Web, iOS links, ops and docs only — scripture, corpus and DB byte-identical to 1.3.2
(`git diff -- corpus db` empty).

### Added
- **Gurbani Soul landing page at `/`** (`frontend/src/pages/index.astro`, `layouts/Landing.astro`):
  hero with respectful Unsplash photography of Sri Harmandir Sahib, the Mool Mantar verse
  (generated verbatim from the DB, cited Ang 1), feature cards, a "Private by design" section, a
  Knowledge Base card, and a "Coming soon"/App-Store slot. The Knowledge Base search page moves to
  `/search` (old `/?q=…` bookmarks forward automatically); it keeps its own name and theme.
- **SEO + site config**: `astro.config.mjs site`, `frontend/src/site.ts` (`SITE_URL`,
  `SUPPORT_EMAIL`, `APP_STORE_URL`, photo credits), canonical/OG/Twitter tags, `robots.txt`,
  `sitemap.xml`, `og.jpg`, favicon.
- **New docs**: [`docs/website/README.md`](docs/website/README.md) (site architecture, domains &
  DNS, SEO, landing/brand rules, image policy, badge swap, gates). README rewritten to cover both
  the Knowledge Base site and the Gurbani Soul app, with live URLs, a production diagram and links
  to every runbook.
- **Gates**: `LandingPage` (verse verbatim vs. DB, honest copy, alt text, SEO head, page-weight
  budget), `SubmissionUrlsAreLive`, `test_app_links_use_the_canonical_host`, and `DocsHygiene`
  (the legacy `vercel.app` alias may be named only in the domain-topology docs). `@smoke`
  `frontend/e2e/landing.spec.ts`.

### Changed
- **Canonical public host is now `gurbanisoul.com`** everywhere: iOS `AppLinks` (Privacy/Support),
  the App Store listing URLs and contact (`support@gurbanisoul.com`), `deploy-production` /
  `uptime` / `sggs-verify-prod` targets (with a no-redirect directional guard and a landing check),
  `SECURITY.md`, `NOTICE.md`, the engineering handbook and `docs/process/environments.md`. `www` and the legacy
  Vercel alias 308-redirect to the apex.
- `testflight_archive.sh` defaults `GITHUB_REPOSITORY` from the git remote so a local
  `make testflight … UPLOAD=1` no longer trips the CI-green check.

### Removed
- The superseded standalone `landing/` static site (its policy pages are now the Astro
  `/privacy` and `/support`; keeping a second copy risked a divergent policy).

### Data
- None. Scripture, corpus and DB unchanged from 1.3.2.

## [1.3.2] — 2026-09-22 — App Review readiness

Pre-submission pass for the first public App Store release. App display, web/API and docs only —
scripture, corpus and DB are byte-identical to 1.3.0 (`git diff -- corpus db` empty).

### Added
- **In-app Privacy Policy + Support** (More → Privacy Policy / Support). A static, offline policy
  that renders in Airplane Mode and mirrors the web page, with links to the live pages —
  Guideline 5.1.1(i), since the app prompts for Location and Notifications.

### Changed
- **App Store listing, review notes and privacy/support pages made accurate to the shipping app**:
  a working reviewer path (Hukam is in the Reader bar, Save is a long-press); integrity described
  as verified on install/update and re-checked on change (not "every launch"); the correct Siri
  phrase list ("Read a bani"; "Open Ang" is a Shortcuts action); solar-mode, widget and screen-label
  wording; the submission runbook (ASC version string, Mac/Vision Pro unticked, Pending Developer
  Release → Release) and NOTICE.md (fonts, SQLite).

### Fixed
- **`PrivacyInfo.xcprivacy`** now declares reason `1C8F.1` for the App Group `UserDefaults` suite
  shared with the widget extension.
- A failed scripture-database open shows a plain message instead of a raw Swift error string.

### Data
- None. Scripture, corpus and DB unchanged from 1.3.0.

## [1.3.1] — 2026-09-20 — App Store readiness hardening + Reader navigation fixes

A production-readiness pass ahead of the first public App Store submission (2026-09-20 audit).
Scripture, corpus and DB are byte-identical to 1.3.0 (`git diff -- corpus db` empty); this release
is display, web/API, tooling and docs only.

### Added
- **Executable repo gates** (`webapp/tests/test_repo_gates.py`, run by the required `python` check):
  crash-hygiene (no `try!`/`as!`, `print`/env-hooks only under `#if DEBUG`, no network code), the
  design-token gates (`withAnimation`, hex colours) that were prose before, Info.plist and
  privacy-manifest invariants, an App Store release attestation gate, and store-listing lint.
- **Field diagnostics** — About → Share / Delete the local MetricKit files (system share sheet, never
  automatic, so the "Data Not Collected" label stays true); the folder is capped at 50 and excluded
  from backup.
- **App Store release gate** — `make testflight … CHANNEL=appstore` and `make appstore-preflight`
  (`ios/tools/appstore_preflight.py`): an App Store build must be scholar-reviewed, built with the
  required Xcode/SDK, and come from a clean, green, on-trunk commit; the ledger records channel/toolchain.
- **Uptime workflow** — 15-min probe of production `/api/health` and the `/privacy` + `/support` App
  Store URLs; **runbooks** for submission go/no-go, iOS hotfix and the support inbox.

### Changed
- **Store listing** made accurate and linted: promotional text within 170 chars, no "audio"/"AI" claims,
  the Nitnem section and the correct widget count, ShabadOS attribution, and the App Store Connect
  sections (age rating, EU DSA trader, accessibility labels, territories).
- **Privacy & support pages** renamed to Gurbani Soul and updated for reminders, the Live Activity and
  Nitnem progress, with `@smoke` coverage.
- **Web API hardening** — a claim-length cap on `/api/verify`, a socket timeout, a bounded worker pool,
  `Cache-Control`/`ETag` on immutable scripture responses, HSTS and a query-free access log. Search
  behaviour is byte-identical.
- **PR CI now builds and tests iOS on Xcode 26** (the SDK that ships), not the runner default.

### Fixed
- **Nitnem reminders now actually alert** — a real permission prompt on the explicit toggle and a
  normal banner + sound (they were requested provisional and delivered passive, so they never showed).
- **The reading Live Activity now starts on a first read**, not only a resumed one, and its Lock-Screen
  banner deep-links back to the bani.
- **A failed `sqlite3_step` is now an error, never "no more rows"** — the 46 read loops could have
  returned a silently truncated Ang on a corrupt/IO error.
- **The open Ang re-renders in place on a theme change** (accent no longer stale until the next page turn).

### Data
- None. Scripture, corpus and DB unchanged from 1.3.0.

---

The remaining notes in this entry are the iOS Reader navigation work that was previously staged as
Unreleased and ships as part of 1.3.1.

### Reader navigation fix (iOS)

Fixes the Reader page-turn controls reported broken on TestFlight 1.3.0 (2): the bottom-bar
chevrons and the "Continues on Ang N" pill did nothing after the first tap, and the pill named the
current Ang instead of the next. Root cause: `AngPager` latched an "in transition" flag on an
animated programmatic page turn that `UIPageViewController` never cleared (its completion/delegate
callbacks are gesture-only), so every later programmatic navigation was parked while the title kept
advancing — title and page desynced.

- Reworked the pager around a pure, unit-tested `PagerSync` state machine and synchronous,
  non-animated `setViewControllers` wrapped in a `CATransition` (slide for ±1, fade otherwise). No
  correctness now depends on a UIKit completion callback; a 0.5 s watchdog + a runloop self-heal
  guarantee the visible page converges to the router's Ang.
- Chevrons now show their destination (`‹ 1181 · Hukam · 1183 ›`); every Ang before 1430 ends with
  a forward control ("Continues on Ang N+1", else "Next · Ang N+1") so the reader is never stranded
  and Sehaj focus has a tap-to-advance; VoiceOver announces each page turn; the Hukam button falls
  back to its glyph at large Dynamic Type sizes.
- Also fixed: an Ang deep link/intent no longer lands behind an open sheet; the bottom bar no longer
  vanishes on arriving at a previously-scrolled Ang; the page cache anchors on the current Ang (not a
  neighbour) so the "Continues on" pill can't disappear; resume-last-Ang goes through a documented
  `Router.resumeAng`.
- Tests: `PagerSyncTests` (incl. a 5,000-sequence convergence fuzz), `AngPagerHostedTests` (real
  `UIPageViewController`), and UI tests for the chevrons, the continuation pills, rapid taps, bounds,
  and navigation around sheets/backgrounding — each asserting the title AND the visible page agree.
  CI now uploads `.xcresult` bundles on failure. Scripture, corpus, DB, API untouched.

### Reader: blank Ang after a few page turns + a tappable "Ang N" title (iOS)

Fixes the Reader going permanently blank (grey skeleton, verses never appear) a few pages after a
jump — reported on TestFlight 1.3.0 (4) at Angs 352, 918, 1106. Two independent defects in
`ReaderModel`'s page cache: (1) the eviction anchor only moved when a page loaded *as current*, but a
swiped-to page mounts *before* it is current, so the anchor stayed on the last jump and the 4th swipe
evicted the very page it had just loaded; (2) a page that mounted while its Ang was being pre-warmed
hit the `inflight` guard, got nothing back, and — because the view sampled the cache once and never
observed it — sat on the skeleton forever.

- The eviction anchor now follows every Ang change via `ReaderModel.setCurrent` (driven by
  `router.readerAng`, swipe-settle included); eviction protects anchor ±2 and never drops the page it
  just cached. Loads are coalesced through one shared `Task` per Ang, so a page mounting mid-pre-warm
  awaits that load instead of skipping it; `ensure` returns the page it loaded rather than making the
  caller re-read the cache.
- `AngPageView` observes the cache (adopts a page that arrives by any route), retries once quietly on
  a failed read, then shows a real "Couldn't load Ang N · Try again" state instead of an endless
  skeleton, and logs the failure.
- The "Ang N" reader title is now a control (`angTitle`, with a chevron affordance): tap it to open
  Jump with the number pad already up and type where to go. The existing top-left button, progress bar
  and raag banner keep their unfocused open; `.navigationTitle` is unchanged.
- Tests: new `ReaderModelTests` (the swipe-run eviction regression, the pre-warm race, no-cache-on-
  failure + retry, eviction invariants, bounds, cancellation safety); `assertOnAng` now also requires
  the loaded content view (`angContent-N`) so no Ang can pass on a skeleton; new UI tests for an
  8-page swipe run after a jump and for the tappable title. Scripture, corpus, DB, API untouched.

### Jump-to-Ang sheet: genuinely editable number, working Go, no overlap (iOS)

Follow-up polish on the Jump sheet reported from TestFlight 1.3.0 (5)–(6):

- **The Ang number is now a real, editable field** — seeded with the current Ang and shown with a
  pencil affordance + an underline (brightening on focus). Tap it and the whole number selects, so a
  new Ang replaces it in one keystroke, or place the cursor to edit a digit / backspace. (Earlier
  builds put an *empty* field over the number, so it could only be retyped from blank, not edited —
  which read as "can't edit".)
- **One honest Go.** The pinned primary action restates the destination — **"Go to Ang N"** when the
  number differs from where you are, a dimmed **"You're on Ang N"** when there's nowhere to go, and
  **"Enter an Ang from 1 to 1430"** on an out-of-range entry. Removed the duplicate keyboard "Go"
  (which looked broken next to it); the keypad now shows a plain **Done** that only drops the keypad.
- **No more overlap.** The Go bar is now opaque (`Ink.canvas`) with a top divider, so the "Jump to a
  raag" card can no longer bleed through it, and it sits cleanly above the number pad.

Verified: app compiles; the Jump UI tests (steppers → Go label + landing, typed-Ang from the title,
progress-bar open, AX5 layout) pass. Display/navigation only — scripture, corpus, DB, API untouched.

## [1.3.0] — 2026-09-19 — Nitnem, next level (premium pass)

The daily-prayer (Nitnem) experience rebuilt end to end: a time-of-day paper home, derived
pauri/ashtapadi numbering with a Contents jump, reading settings and paper tones, a quiet
completion seal, a reading journey, Home-Screen and Lock-Screen widgets, hands-free auto-scroll,
gentle on-device reminders, customisable "My Nitnem" sets, and an opt-in reading Live Activity.
iOS display layer only — scripture, corpus, DB and API untouched (`git diff -- corpus db` empty).

### Added — Live Activity (opt-in)
- **Reading Live Activity** (More → Nitnem → Live Activity, default OFF): while you read a bani,
  the Lock Screen and Dynamic Island can show its title and a whole-percent progress bar — never a
  verse. It starts only after a genuine 20-second dwell, updates on a whole-percent change and at
  most every 10 seconds, ends on completion or leaving, carries a 20-minute stale date, and any
  activity left by a previous launch is swept on startup. No push, no server; the shared attributes
  live in the widget extension. Availability is gated on the opt-in and the system.


### Added — My Nitnem
- **Customisable daily sets** (More → Nitnem → My Nitnem): reorder the banis in the morning,
  Rehras or Sohila set, hide one, or add any bani from the library (e.g. Sukhmani Sahib in the
  morning). The home screen and the widgets both follow the customised set, and the completion
  rings and reminders count against it. Every bani stays in the library — hiding only affects the
  daily set. Edits live in a new `nitnem-plan.json` sibling file; the reading-history file is never
  migrated, so an older build can never lose progress. Unknown keys are dropped, a bani added in a
  later app version is appended, and the Rehras variant is honoured.


### Added — gentle reminders
- **Opt-in Nitnem reminders**: a quiet, local nudge for the morning banis, Rehras or Sohila at a
  time you choose (More → Nitnem → Reminders). Entirely on-device — no account, no network, no
  extra entitlement. Each enabled band schedules 14 dated, non-repeating notifications so a band
  you have already read stays silent; today's is dropped the moment you complete it. Copy carries
  no Gurmukhi, no counts and no emoji, delivery is passive (never interrupts your reading), and a
  tap opens Nitnem. Permission is asked only when you turn a reminder on; a denial snaps the toggle
  back with a link to Settings.


### Added — hands-free reading
- **Auto-scroll** in the bani reader: a play/pause control paces the page at Slow / Steady / Brisk
  (chosen in Reading settings), scaled by the Gurmukhi size so a larger font never reads faster.
  It drives the real scroll view from a display link, so lazy loading and progress saving keep
  working, and it **pauses the instant you touch the page**. It never auto-starts, reaching the end
  never marks a bani read, and it is hidden entirely under VoiceOver, Switch Control and Reduce
  Motion, and paused when a sheet opens, the app backgrounds, or you jump to a section.


### Added — widgets
- **Nitnem widgets** (Home Screen small/medium, Lock Screen circular/rectangular/inline): the
  bani to read now for the time of day, today's set progress as a gold ring, and the next
  unread bani in ink Sant Lipi — the same paper-and-gold vocabulary as the Hukam widget. Tapping
  opens the bani (`sggs://bani/<key>`). The widget never opens the corpus DB: it reads the
  App-Group snapshot (resolved sets, filled by the app) plus the live progress file, and reloads
  the moment a bani is marked read. Timeline entries at the band boundaries incl. the 03:00
  Nitnem-day rollover. `NitnemBand` moved to `Shared` (widget-safe).


iOS display layer only — scripture, corpus, DB and API untouched (`git diff -- corpus db` empty).

### Added
- **Time-of-day Nitnem home**: a paper hero with a faint gold glow and the day drawn as an arc
  (sun/moon at the present moment), a small-caps date eyebrow, a serif band title, larger
  completion rings, symboled section eyebrows, a per-row "last read" line, a calm skeleton on
  load, and a two-column iPad layout. `PaperGround` is now palette/intensity-parameterised and
  reused from the widget vocabulary.
- **Reader numbering & Contents**: pauri / ashtapadi / salok margin labels and a Contents sheet
  (jump to any pauri) derived only from the verbatim `markers` via the new `BaniOutline` (Kit).
  A `baniStanza` caption ("Pauri N of M") under the position bar.
- **Reading settings**: Gurmukhi size, line spacing (floor 0.40), and paper tone Paper / Warm /
  Night. New `Ink.paperWarm` token (contrast-proven) and a `gurmukhiLeading` environment.
- **Quiet completion**: a gold seal closes the ring on "mark as read", and a calm band-complete
  card ("The morning banis are complete.") when the whole set for the time of day is done.
- **Reading journey**: a quiet month record (from the data already stored) of the days the
  morning banis / Rehras / Sohila were completed, with a consecutive-days count. No badges,
  targets, or sharing. Reached from a home card and honours the locale's first weekday and DST.

### Changed / hardened
- **One clock, a 03:00 Nitnem day** (`NitnemClock`): Sohila read at 22:00 stays complete past
  midnight; the night band never splits. Used by the home, reader, and (later) widgets/reminders.
- **Positions survive a DB rebuild**: progress stores a verbatim anchor + line count and resumes
  by anchor when the registry changed, else the top; the progress file never overwrites a newer
  schema. `nitnem-progress.json` stays schema v1.
- Brand book §6 gains a **Glow** row (≤14% wash, distinct from the Explore-hero gradient) and a
  Reader-paper row. `docs/nitnem/spec.md` records the frozen identifiers.

## [1.2.1] — 2026-09-18 — Apple-clean clock face, readable raag list, Solar by default

iOS display + widget layer only — scripture, corpus, DB and API untouched (`git diff -- corpus db` empty).

### Changed
- **The clock in the pahar ring is now an Apple-style analog face**: a quiet surface, bold hour ticks
  with thin minute ticks on the rim, thin SF numerals 1–12, tapered white hour and minute hands, a small
  **day/date complication** ("SAT 19") and a ringed hub. On the app it carries a **thin gold seconds hand
  that sweeps smoothly** (≤30 fps); the hands are their own layer (`ClockHandsLayer`) so only they animate —
  the ring redraws once a minute. The sweep pauses when the screen is scrolled away, when the app is
  backgrounded, and under Reduce Motion (then it ticks once a second). Widgets show hour and minute hands
  (WidgetKit cannot animate) at the entry minute.
- **The current watch's raags moved out of the clipped hero chip row into a readable "Sung in this watch"
  list under the clock**: one row per primary raag, the Gurmukhi name (verbatim, ink Sant Lipi) over its
  roman form, the first Ang, the whole row a single tap into the Granth. A "All claims and sources for this
  watch" link opens the full detail sheet.
- **Solar is now the default** clock mode (the traditional, sun-accurate reckoning). A reader who never chose
  gets Solar; an explicit Fixed/Solar choice is always respected. With no stored location the clock shows the
  fixed watches plus a one-tap **"Use my location"** card (location is still requested only on that tap, or
  entered by hand; rounded to ~1 km, on-device, never sent). App, snapshot and widgets read one
  `SharedDefaults.defaultClockMode` constant.

### Fixed
- The digital time and pahar label moved from inside the clock face to a readout row beneath it, so the face
  stays uncluttered like a real watch.

## [1.2.0] — 2026-09-18 — Raag Clock v2: a real local clock inside the pahar dial

iOS display + widget layer only — scripture, corpus, DB and API untouched (`git diff -- corpus db` empty).

### Added
- **The dial is now a 24-hour clock face on the reader's own wall clock.** An hour ring (24 ticks,
  a major every 3 h) with cardinal numerals in the reader's hour cycle (`6 AM · 12 PM · 6 PM · 12 AM`,
  or `06 · 12 · 18 · 00` on a 24-hour device), and the **live local time in the dial's hollow** in
  Source Serif 4 — with the current watch and a countdown to the next one — so one glance answers
  "what time is it here, which pahar is that, which raags belong to it", anywhere in the world.
  Ticks on the minute boundary; redraws on a system time-zone or clock change. The readout is a
  real accessibility element (`clockNowReadout`); the painted face stays decorative.
- **A real wall clock in the hollow**: numerals 1–12, minute ticks, ink hour and minute hands and a
  gold hub, painted by the same renderer — the modern 12-hour clock and the eight Sikhi watches on
  one face, so the reader compares "4:08 pm" and "4th pahar of day" at a glance (the ring pointer and
  the hands are both driven by the same minute). Small widget faces show 12 · 3 · 6 · 9. Widgets get
  a timeline entry every minute for the first 3 h so the hands never lag.
- **Sunrise / sunset badges** on the day–night seam when Solar mode is live.
- **`PaharFormat`** (`ios/App/Shared/`): locale-aware time/window/countdown formatting on top of the
  byte-parity `Pahar` math (`fmt12`/`range` and the golden vectors are untouched). Windows are
  resolved through `Calendar` on the calendar day, so DST days render the real wall clock; wrap-safe.
- **`PaharDialRenderer`** (`ios/App/Shared/`): one Canvas face for the app and every widget family,
  brand tokens only (`accentFill` current watch with an `accent` stroke, `accent` hand, `accentDeep`
  day / `Ink.info` night, pahar 7 faint on purpose).
- **Raag Now widget, all families**: `systemSmall` (dial + live time), `systemMedium` (dial + time,
  window, chips, next-in), new **`systemLarge`** (full dial with numerals, chips, the eight watches),
  and new **lock-screen accessories** `accessoryCircular` (mono dial, `P4`), `accessoryRectangular`
  (watch · raags · next-in) and `accessoryInline`. The digital time and countdown use WidgetKit's
  live `Text(date, style:)` so they stay current between entries; the hand is refreshed on a 15-min
  cadence plus every pahar boundary (≤120 entries/24 h, wall-clock, DST-safe).
- **Widgets follow the app's Fixed/Solar choice.** `sggs_clock_mode` and the rounded solar
  coordinates moved to the App-Group `UserDefaults` suite (`SharedDefaults`, one-time migration from
  `.standard`); the snapshot also carries `clockMode`/`solarLat`/`solarLon` (optional; older
  snapshots decode). Polar day/night or no coordinates → fixed clock, exactly as in the app.
- Unit tests `PaharFormatTests` (12/24-h, midnight wrap, DST spring-forward/fall-back, JS tz sign,
  polar/degenerate sun, dial geometry round-trip) and `RaagNowTimelineTests` (entry-at-own-date,
  cadence/boundary/budget, DST boundaries, solar fallback, legacy snapshot decode).

### Changed
- Every pahar window on the Clock (hero line, the eight watches, detail sheets) is rendered in the
  reader's locale and 12/24-hour setting (Foundation's narrow no-break space normalised to a plain
  space). `testRaagClock` pins `en_US` via launch arguments so the load-bearing
  `"4th pahar of day  ·  3–6 PM"` string is identical on every simulator, and asserts the new readout.
- The "now" pointer lives in the pahar band only (root pip at the inner edge) — it never crosses
  the hollow, which belongs to the readout. NOON/MIDNIGHT labels are replaced by the numerals.
- Widget description: "Your local time on the 24-hour Raag Clock — the current watch and its raags.
  Follows the app's Fixed/Solar setting."

### Fixed
- The dial no longer uses ad-hoc HSB colours; it is on the brand tokens in both schemes (dark stays
  warm ink). Numerals are inset so they never clip the canvas on narrow phones.

## [1.1.5] — 2026-09-18 — Premium widgets

iOS display layer only — scripture, corpus, DB and API untouched (`git diff -- corpus db` empty).

### Changed
- **Widgets redesigned to the brand system** (Hukam verse, Raag now): warm paper ground with a
  faint gold light, a small-caps gold eyebrow, the ੴ signature, scripture in ink Sant Lipi with
  room to breathe, the citation set in Source Serif 4 as the full *Sri Guru Granth Sahib Ji ·
  Ang N*, and raag chips that show the verbatim Gurmukhi raag name over its roman form. The
  snapshot gains `paharRaagsGurmukhi` (optional; older snapshots still decode). Source Serif 4
  is now bundled in the widget extension. Scripture in the widgets stays verbatim and ink.

## [1.1.4] — 2026-09-18 — Header-detector fix (DB rebuilt) + Gurbani Soul brand system

Gurbani Soul brand system for the iOS app (display layer only — scripture, corpus, DB and API
untouched; `git diff -- corpus db` empty). Governed by `docs/brand/gurbani-soul-brand-book.md`;
`docs/brand/tokens.json` is the palette source of truth and `scripts/brand/contrast_report.py`
proves every pair across light / dark / Increase Contrast.

### Added
- **Soul Gold** accent palette, now the default for readers who never chose one (a stored choice
  is kept; Saffron, Gold, Indigo, Teal unchanged). Brand gold `#FFBC0D` is a *fill-only* token
  (`accentFill`, always bordered) because it measures 1.69:1 on white; tint, icons and borders use
  `#A87900` in light mode.
- **Source Serif 4** (SIL OFL 1.1) for navigation titles and hero headings only; body stays the
  system face and Gurmukhi stays Sant Lipi. `BrandFontTests` pins registration and scaling.
- App icon **concept A** — gold ੴ on warm ink, flat, no red — and a re-tinted launch logo.
- `Ink.base` and the `inkGroupedList` / `inkPlainList` / `inkRow` helpers.

### Changed
- **Reader typography (display only — text, ids, copy/share/search and VoiceOver stay verbatim).**
  A centred 640-pt reading column on iPad; verses spaced as units (tighter wrapped lines, more
  air between verses); a hairline + heading where a new shabad opens; the ੴ invocation set at
  full verse size; a quiet accent rule beside the ਰਹਾਉ line; and a closing `॥੧॥` / `॥ ਰਹਾਉ ॥`
  can no longer wrap onto a line of its own (WORD JOINER-guarded spaces — Sant Lipi's U+00A0
  has zero advance, so a no-break space would have closed the gap before the danda).
  `VerseTypographyTests` prove the display form reduces to the verbatim line.

### Fixed
- Dark mode no longer drops to pure black on Search, More, About, Saved, Trail, Divergence,
  Constellation, Vaars, Insights and the integrity-failure view — all sit on warm ink.
- ~230 verses were drawn as centred bold headings mid-shabad (the corpus `is_header` flag
  fires on a composition-type word inside a verse — ਵਾਰ, ਅਨੰਦੁ, a leading raag name). A display
  guard now styles them as verses in the Reader and the shabad sheet; the corpus flag itself
  (which also splits those shabads' `comp_id`) is tracked separately.
- iPad Raag Clock: the dial floated in ~700 pt of empty space; content is now a centred column.
- The Appearance picker kept its previous tint after an accent change.
- The hero gradient's deep end now holds 4.5:1 under its label in Increase Contrast.

### Data — header detector fix (metadata only; scripture byte-identical, DB rebuilt)
- `detect_header` no longer takes a verse for a heading when it merely contains a
  composition-type word (ਵਾਰ, ਅਨੰਦੁ, ਪਉੜੀ, ਗੁਣਵੰਤੀ, ਵਣਜਾਰਾ, ਰੁਤੀ …), starts with a raag name
  (ਆਸਾ ਮਨਸਾ …, ਬਸੰਤੁ ਹਮਾਰੈ …), or matches a Bhagat name qualified only by a *substring*
  (ਜੀ inside ਜੀਵਨ/ਬਾਜੀ, ਵਾਰ inside ਉਰਵਾਰ/ਗਵਾਰੁ). Those signals now need a short label line,
  a title printed without ॥, an attribution (ਮਹਲਾ/ਮਹਲੇ/ਮਃ/ੴ/ਰਾਗੁ/ਘਰੁ/ਕੀ ਵਾਰ), a whole-word
  label (ਬਾਣੀ, …ਪਦੇ, ਇਕਤੁਕੇ) or the honorific ਜੀ/ਜੀਉ directly after the name. `ਸੁੰਦਰੁ` is
  dropped from the Bhagat table (no heading in the print names Baba Sundar; the entry only
  ever matched verses in M4/M5 shabads). Bare `ਰਾਗ` + raag name (Raagmala verse) is weak.
- Result: **233 verses** `is_header` 1→0 (5,380 → 5,147 headers); no line becomes a header.
  Shabads those false headers had split are whole again (distinct comps 4,706 → 4,527, e.g.
  Ang 396 `comp_id` 1484 rejoins 1482; Japji is one composition). Every `comp_id` a demoted
  verse used to open is **burned as a permanent gap** (5377–5380 among them), so no other
  composition's id moves: no `comp_id` increases, no gap is reused, no heading changes id.
  `comp_type` corrects on 18,178 lines (the false headers had been overwriting it —
  the known Japji ਰੁਤੀ/ਵਾਰ mislabel), `author` on 232 lines (Baba Sundar → M4/M5; stale
  Vaar-author on Angs 1279/1416; Kabir/Namdev → M5 on Angs 1192/1376), `ghar` on 7.
  `raag` and `section` unchanged on every line. Full before/after list for scholar review:
  `validation/header-fix-review/`.
- Gates: `reconcile.py` char-exact, golden suite (+22 detector checks) all-pass,
  `diff_scripture.py` shows only the columns above changed, `verify_regroup.py --invariants`
  updated to the 4,527 comps.
- `build_vaars.py`: a Vaar now ends at any Bhagat-bani section heading (`ਬਾਣੀ ਭਗਤ…`), not
  only Basant's — the Ramkali (Satta & Balwand) and Malar Vaars had been ending by accident
  on verses mis-flagged as ਪਟੀ headers. Malar Ki Vaar regains its 28th pauri and two saloks
  (vaar_units 1,423 → 1,426); the other 21 Vaars are unit-for-unit identical.
- Re-baselined: `audit/scripture-baseline.json`, `contract/*` (Homebrew python 3.14), `MANIFEST`
  `db_sha256` → `f8135f62…`, iOS manifests (`scripture_sha256` **unchanged** `0eff4bae…`),
  `variants` pin 79,666 → 79,840 (built from `is_header=0` lines). Harnesses: round-trip
  99.3 % / 100 % (unchanged); casual-quote within seed noise of the old DB.
- iOS: the `rendersAsHeading` display guard stays until this DB ships in the app bundle.

### Pending before App Store submission
- Brand-book gates **G3** (Granthi/scholar acceptance of the ੴ icon treatment) and **G4**
  (professional clearance of the gold-and-red palette; no Arches/Token-like lockup is used).

## [1.1.3] — 2026-09-17

Brand architecture set ahead of the first public TestFlight → App Store release: the consumer
**app** becomes **Gurbani Soul**, built by **Algorythmos Pty Ltd** (endorsed brand); the scholarly
**website/Knowledge Base** stays *Sri Guru Granth Sahib Ji — Knowledge Base*; and scripture inside
the app is always cited by its full name, *Sri Guru Granth Sahib Ji · Ang N*. Display/metadata
only — scripture, the DB (`db_sha256` unchanged), and all bundle identifiers are untouched
(`git diff -- corpus db` empty).

### Changed
- **App (iOS/Android) product name → `Gurbani Soul`.** iOS on-device label
  (`CFBundleDisplayName`/`CFBundleName`) and widget-group name → `Gurbani Soul` (12 chars, fits
  under the icon); About screen → "Gurbani Soul" + "Built by Algorythmos", still crediting the
  scripture as *Sri Guru Granth Sahib Ji*.
- **App Store listing** (`docs/ios/app-store-listing.md`) rebranded to Gurbani Soul: Name,
  keyword-dense subtitle, trust-led promotional text + description opening (verified, cited, never
  AI-invented), keyword field, About/footer credit, and `gurbanisoul.com` URL targets.
- In-app **scripture citations** (verse-card, share/copy, Spotlight, verify verdict) keep the full
  **Sri Guru Granth Sahib Ji** wording — they cite the text, not the app.
- **Website / Knowledge Base** page titles, site header and Study-Trail export header → full
  *Sri Guru Granth Sahib Ji* (the KB is a distinct property from the Gurbani Soul app); the
  Raag-Clock and divergence tabs no longer abbreviate to "SGGS".
- **iOS build-number hygiene.** New tracked ledger `ios/testflight-builds.json` +
  `ios/tools/testflight_ledger.py` are now the source of record for every App Store Connect upload.
  `ios/tools/testflight_archive.sh` gains a pre-work gate (step 0b): it runs `check_versions.py`
  and refuses a reused CFBundleVersion or a marketing-version downgrade **before** archiving, then
  records the upload on `SGGS_UPLOAD=1`. `make testflight-next` prints the next build number;
  `ios.yml` fails if a committed `Info.plist` drifts from the XcodeGen spec.

### Fixed
- `testAboutShowsVersion` no longer hardcodes the version string (it was pinned to a stale
  `1.1.1+1`, then hand-edited to `1.1.3+1`). The `SGGSUITests` bundle now carries the app's
  `MARKETING_VERSION`/`CURRENT_PROJECT_VERSION` in its own `Info.plist`, and the test reads the
  built version from it — so it passes for any archive/build number and can't silently rot.
  `check_versions.py` now also enforces the `CURRENT_PROJECT_VERSION` floor and bans `x.y.z+n`
  literals in the UI tests (8 version strings → 10 checks).

## [1.1.2] — 2026-09-16 — TestFlight launch kit + support/privacy pages

### Added
- **TestFlight → App Store launch kit** (docs/CI/tooling only; no code, corpus or DB change):
  `docs/ios/testflight-launch-plan.md` (phased plan with entry/exit gates),
  `docs/ios/testflight-test-plan.md` (device matrix, test charters incl. the mandatory
  scripture-fidelity charter, triage rules, build log) and `docs/ios/app-store-listing.md`
  (metadata, privacy answers, review notes).
- `ios/tools/testflight_archive.sh` + `make testflight`: derives the chosen DB profile
  (default `public`, Gurmukhi-only), runs `check_release_license.sh` on that exact artifact,
  generates the project, archives with the Team ID and build number passed on the command
  line, exports or uploads to App Store Connect, then proves the version/build/widget version
  and the DB hash *inside* the archived `.app`.
- `.github/workflows/ios-testflight.yml`: manual (`workflow_dispatch`) upload on a hosted
  macOS runner through the same script, keyed by an App Store Connect API key in the
  `testflight` environment.

- **`/support` and `/privacy` pages** (`frontend/src/pages/support.astro`, `privacy.astro`) — the
  public Support URL and Privacy Policy URL the App Store listing requires; linked from the site
  footer. Every privacy statement is checked against the code (no network, no analytics, location
  rounded and on-device, local diagnostics only, hosting-provider server logs disclosed).

### Data
- None. Scripture, corpus and DB unchanged (`db_sha256` 883f6f80…).

### Versions
- `APP_VERSION` 1.1.2 · `MANIFEST.json` 1.1.2 · iOS `MARKETING_VERSION` 1.1.2 · built 2026-09-16.

## [1.1.1] — 2026-09-15 — Deploy foundations

### Added
- `/api/meta` and `/api/health` report `commit` (the running build's source SHA, from
  `RENDER_GIT_COMMIT`), so a deploy is verified by identity, not just by version.
- `.github/actions/lfs-db`: the 108 MB database is fetched through an oid-keyed cache in
  every CI job, so repeated runs stop spending Git LFS bandwidth.
- `scripts/release/release_notes.py`: shared, tested CHANGELOG-section extractor.
- Playwright remote mode: `PLAYWRIGHT_BASE_URL` (+ Vercel protection-bypass header) runs
  the `@smoke` heading tests against any deployed URL.

### Changed
- Release PRs `integration → main` are merge commits; `main` no longer requires linear
  history (squash/rebase releases made the branches diverge). Documented in branching.md.
- `render.yaml` is staging-only with `autoDeploy: false`, so linking the Blueprint can never
  create a duplicate production service.
- `release.yml` is a manual fallback; releases will be cut after a verified deploy.
  The auto back-merge PR is removed (a `GITHUB_TOKEN` PR can never pass required checks).
- Frontend pins `engines.node 22.x` so Vercel builds on the same Node as CI.

### Fixed
- Old release-notes regex could run past the version's section into older prose entries.

### Data
- None. Scripture, corpus and DB unchanged (`db_sha256` 883f6f80…).

## [1.1.0] — 2026-09-15 — Composition heading fix (header-run regroup)

### Fixed
- **The composition sheet (web + iOS) now shows the printed heading.** Opening a
  shabad — e.g. Ang 712 — previously showed only `ੴ ਸਤਿਗੁਰ ਪ੍ਰਸਾਦਿ ॥` and the
  verses, dropping the title line `ਟੋਡੀ ਮਹਲਾ ੫ ਘਰੁ ੨ ਚਉਪਦੇ`. Root cause: the
  corpus extractor gave every heading line its own `comp_id`, so a title line
  followed by a separate ੴ invocation became a one-line "orphan" composition
  that `/api/shabad/{comp_id}` (and the iOS `fetchShabad`) never fetched. Now a
  run of consecutive heading lines opens ONE composition together with the body
  it introduces (`pipeline/build_corpus.py` post-pass 1b).
- **Pin button no longer overlaps long Gurmukhi verses** in the composition sheet
  (`.haspin .g` reserves 48px for the 36px pin control).

### Changed
- The composition sheet drops its synthesized raag/section title when the real
  heading row is present, so the title is never shown twice (web `panel.ts`, iOS
  `ShabadSheet` renders heading rows centred, like the Reader).
- `/api/shabad/{comp_id}` returns **404** for an unknown or now-vacated `comp_id`
  instead of an empty sheet.
- Bani-forms derivation (`derive_bani_forms.py`) and Vaar detection
  (`build_vaars.py`) choose the title across the whole heading run — 495 shabads
  now surface their form/genre (`shabd_poetic_genre` 57→67); Vaar count unchanged
  (22 / 1423 units).

### Data
- **Scripture byte-identical.** 60,658 lines, 1,430 Angs; reconcile char-exact vs
  the source PDF; every field except `comp_id`/`line_no` is byte-for-byte
  unchanged (proven by `pipeline/verify_regroup.py`, and independently at the
  JSONL level). 674 heading lines folded; distinct compositions 5,380 → 4,706
  (vacated `comp_id`s become permanent gaps — no body line or saved bookmark
  changes id). `db_sha256` `883f6f80…`; scripture hash `0eff4bae…` unchanged.
- Contract vectors regenerated (reader/timing/analytics changed; search / verify /
  roman-norm / difflib / pahar **unchanged**). iOS bundles rebuilt (both profiles),
  Swift golden-parity 17/17. `audit/scripture-baseline.json` re-recorded.

### Added
- `pipeline/verify_regroup.py` — mechanical old-vs-new proof (release gate: only
  `comp_id`/`line_no` may change; scripture and text-derived tables identical).
- `pipeline/api_superset_check.py` — integration proof that every composition
  serves its exact lines, headings appear, and gap ids 404.

### Versions
- `APP_VERSION` 1.1.0 · `MANIFEST.json` 1.1.0 · built 2026-09-15.


## v1.0.0 — Unified Production Baseline & TestFlight Release
Version-unification pass: iOS, web, and API version strings reset to a single `1.0.0` baseline (iOS build 1) ahead of the first public TestFlight/production release. Metadata and documentation only — no corpus, DB, or search-logic change (`git diff -- corpus db` empty). Consolidates the recently landed pre-TestFlight hardening work now shipping under this baseline: Reader/sheet layout hardening (AX3 Dynamic Type truncation fix, scene-active watchdog), iOS 26 tab bar UX polish (bottom-bar controls moved out from under the floating glass tab bar; iPad search-presentation tab bar fix), precision deep-link/verse routing (`sggs://ang`, `sggs://shabad`, Spotlight, Study Trail — every entry point lands scrolled to and highlighting the exact verse), and full test-suite stabilization (kit 17/17, 33 unit, 26/26 UI tests green in one uninterrupted run).
- **Versions.** `APP_VERSION` 1.0.0 / `MANIFEST.json` 1.0.0 (`db_sha256`/`corpus_sha256` unchanged), iOS `MARKETING_VERSION` 1.0.0 build 1, README/MASTER-INDEX/engineering handbook in step.

## iOS 1.1.1 + web v2.12.1 — 2026-09-05 — pre-TestFlight hardening pass (scripture byte-identical; no DB rebuild)
Full-project audit before the first TestFlight build: four audit agents over every iOS source, the Swift kit, tests, CI, plists and the web server/frontend, then an adversarial review of each proposed fix before it was applied. Everything below is verified: kit 17/17 (golden contract), app 30 unit + 22 UI, search harnesses byte-identical to the pre-pass baseline, `/api/health` all true, `git diff -- corpus db ios/Resources` empty.
- **iOS release blockers.** `PrivacyInfo.xcprivacy` now declares the file-timestamp required-reason API (`C617.1`) that `LaunchIntegrity` uses every launch (was an ITMS-91053 on upload). The single root sheet could **latch shut for the whole session** when a `present()` arrived before the TabView mounted (cold launch from a widget/Spotlight/`sggs://` link during the integrity check, or an integrity re-verify under an open sheet) — `AppContainer.sheetHosted` + host appear/disappear hooks; two new `HardeningTests`. The SwiftData bookmarks ladder no longer **destroys saved verses on the first open failure**: persistent → in-memory (nothing lost) → destroy only on a second consecutive failure (`sggs_saved_store_fail_count`); `SavedLineSchemaV1: VersionedSchema` + migration plan adopted before any user data exists (`SavedStoreLadderTests`, incl. an upgrade gate against the store an older build created). `MARKETING_VERSION` 1.1.1 / build 3, Release-config signing slot (`DEVELOPMENT_TEAM` to fill), `LSApplicationCategoryType`, `SGGS_CLOCK_NOW` test hook now `#if DEBUG`.
- **Licence coherence.** `ios/Resources/TRANSLATION-LICENSE.md` attestation (`LICENSED: false` until the written Khalsa-translation licence is recorded); `check_release_license.sh` passes an English-bundled build only with `LICENSED: true` (`SGGS_LICENSE_ATTESTATION` override); CI tests both directions; NOTICE.md and the DB-builder warning name TestFlight explicitly.
- **iOS P1 found by driving the simulator.** On iOS 26 the Reader's `.bottomBar` toolbar (Previous · Hukam · Next) was drawn *underneath* the floating glass tab bar — invisible to users (the July baseline screenshots show the same; a UI test that "tapped Hukam" was actually landing on the tab bar). The page controls now live in a bottom `safeAreaInset` capsule that lays out above the tab bar; Reader tests re-run green.
- **iOS correctness/UX.** Explore/Index captions derive their counts from the bundled data (never hard-coded facts); About shows version+build, the widget App-Group availability and the local diagnostics count, and credits the English layer; Search idle state shows guidance per mode instead of a blank pane; every failed load has **Try again**; "Composition not found" instead of "Ang 0"; Trail load honours cancellation; dead `Route.raagAng`/`openExplore` removed; theme-network slider clamped to the query's `[0,1]` with an honest empty state; Clock deep link to an unknown raag says so; widget timeline resolves pahar boundaries as wall-clock times (no DST drift); public `Pahar.label`/`dayOfYear` range-guarded. Five new XCUITests (search idle, saved-verse round trip, sheet Done returns to origin, About version, live `sggs://hukam` deep link).
- **Web P0.** The Study-Trail pin captured `textContent` of the saroop-painted DOM, so display-only Variation-Selector markup leaked into `localStorage` and the exported study trail/JSON (and echo-card pins stored empty text). Pins now carry `data-gm` from the API model; new `/api/lines?ids=` restores verbatim text for any previously corrupted pin on load. Saroop painter now also covers the composition modal and the drawer.
- **Web server.** Every integer parameter goes through `_int()` (length-capped, `OverflowError` → 400) — huge ids/offsets used to 500 and tear down the thread's DB connection; `OverflowError` added to the 400 tuple as a backstop. `verify.py` now folds Roman claims with the **same `roman_norm`** that built `translit_norm` (moved to `webapp/romannorm.py`, re-exported by `serve.py`; identity proven on all 24,719 golden inputs) — a loosely spelled Roman line now verifies instead of NOT_FOUND; a whole-line match is no longer mislabelled PARTIAL; NOT_FOUND reports confidence 0. `contract/golden_verify` regenerated against the iOS DB (7 vectors changed, all listed in the readiness report) and ported to `VerifyEngine.swift` in the same commit. Fonts/`contributors.json` get sane cache headers.
- **Web UI.** Stale `akal_kaal` theme key replaced by `akal`+`kaal` (Akāl was silently dropped from "The Divine Reality"); "53 concepts" → 54; unguarded chart loads on Insights/Constellation now render an honest error line; request tokens stop duplicate SVGs on rapid select changes; loading placeholders clear on error; `markPins` reflects pinned state after every re-render; `history.replaceState` keeps `?ang=`/`?q=` shareable and Back on-page; a11y: dial is a `group` (its arcs are reachable again), study-trail drawer is a `dialog` with a focus trap, constellation stars no longer 360 tab stops; escape-helper bypasses closed and inline `goReader(...,'name')` string-building replaced by `data-go-*` delegation; network table follows the PPMI slider.
- **Pre-merge audit (second commit).** `guard_scripture.py` GUARD PASS recorded; one uninterrupted 31-unit + 22-UI green run; **AX3 Dynamic Type bug fixed** — scripture in List rows truncated with "…" at accessibility sizes (vertical `fixedSize` on `GurmukhiText`/translit/English; Search idle view scrolls; Lineage fixed-width labels → min-width). Scene-active `flushIfIdle()` watchdog that cannot present mid-dismiss (+ unit test). Search field placement `.always` so it can never collapse behind the pill row. **iPad bug fixed:** after a search the tab bar stayed hidden for the whole search presentation (no way to leave Search) — `searchPresentationToolbarBehavior(.avoidHidingContent)`. iPad regular-width caps: Reader capsule 520 pt, Clock dial 420 pt, Explore grid 720 pt. XCUITest resilience helpers (launch env reset, tab-switch verification, keyboard-focus check, context-menu retry) and the iPad-capable `tab()` helper; capture test gains an env-gated landscape mode.
- **Reader & Shabad UX (third commit).** *Precision routing:* every verse tap (Search, Themes, Saved, Constellation, Trail, Reader, Spotlight, `sggs://shabad/C?line=Y`) opens the composition **scrolled to and highlighting that verse** (`Presentation.shabad(compId:focusLineId:)`; sheet: two-pass `ScrollViewReader` landing in the `List`; Reader: `scrollPosition(id:)` + `LazyVStack.scrollTargetLayout()` with the verse set as the page's initial position and re-asserted after the page-turn transition settles (proxy-based scrolling was dropped by that transition; an eager `VStack` made accessibility snapshots stall — both verified in the simulator); `FocusHighlight` accent wash fading over 1.6 s; VoiceOver focus moved to the verse after the sheet settles). "Open Ang N in Reader" is now an always-visible footer on the sheet that opens the Ang **of the focused verse** (compositions span Angs — it used to open the composition's first Ang, so the Reader could never land on a verse from a later page) (it used to be the last row — unreachable without scrolling a 385-line composition) and, like `sggs://ang/N?line=Y`, lands the Reader on the same verse (`Router.pendingReaderLineId`, always overwritten; landing runs from the page's `onAppear` and on pending-id change so the same-Ang case works). Web: `/reader?ang=X&line=Y|comp=Z` scrolls (`scrollIntoView` centre, reduced-motion aware) + `.verse-focus` flash + programmatic focus; the composition modal scrolls **its own** `#panel` scroller to the tapped line and its "Open Ang N" carries the line; every "open →" (pins, echoes, trail) passes the line. *Immersive reading:* ambient chrome — Reader nav bar/page capsule (iOS) and nav + toolbar (web) slide away while reading downwards and return on any upward scroll, at the top, on a page turn, key press, or top-edge pointer; never for VoiceOver/Switch Control, never while a modal/drawer is open, instant under Reduce Motion. Adjacent Angs are prefetched (iOS `ReaderModel.pages` ×5, web `angCache` ×6 via raw fetch — no toast on failure) so page turns never show a spinner; a fixed-height **"Continues on Ang N+1"** pill (derived strictly from the next page's `continued_from`, never from the last line's comp_id) joins the existing "Continues from" pill. *State hardening proofs:* new XCUITests `testSearchResultOpensShabadAtLine`, `testReaderChromeReturnsOnScrollUp`, `testDeepLinkAngBeatsResume` (control relaunch resumes 1430, linked launch lands on 7), `testRapidTapsNeverStrandSheets`; unit tests for `?line=` parsing and Spotlight line ids. Presentation layer only — no DB/pipeline/search/verify/kit change.
- **Versions.** `APP_VERSION` 2.12.1 / `MANIFEST.json` 2.12.1 (`db_sha256` unchanged `b513da34…`), README/MASTER-INDEX/engineering handbook in step. Human-gated: Developer Program activation + Team ID, App Group provisioning, translation licence (`LICENSED: true`), Granthi review of icon/saroop, on-device A11Y pass, store metadata.

## iOS 1.1.0 — 2026-07-12 — "Ink & Saffron" premium pass: hardening + designed light/dark + accent system (iOS app only; web/scripture untouched)
- **Correctness first (9 verified app-layer bugs fixed, each with regression tests where testable):** "Ang 0" share cards from shabad/theme/saved rows (line identity now plumbed everywhere; card share refuses to render uncited; Save + Explore-related restored inside sheets); iPad multi-window state mirroring (multi-scene disabled until navigation is per-scene); widget target shipped without the Sant Lipi font, a privacy manifest, or a matching `CFBundleShortVersionString` (App Store rejection); root-sheet swap race stranding modals (explicit dismiss-in-flight flag); `sggs://ang/1` hijacked by resume-last-Ang; stale-response races on Constellation/Progression; launch-integrity hash could **crash** (uncatchable ObjC exception) instead of failing closed on a corrupt bundle; `SavedScreen` `@Query` crash when the bookmarks store is unavailable; `CLLocationManager` re-created on every ClockScreen init.
- **Design system (`ios/App/Shared/DesignTokens.swift`, compiled into app + widgets):** four curated accents (Saffron default / Gold / Indigo / Teal) with per-scheme fill/text/on-fill/gradient legs; warm-ink dark ramp (never pure black; light mode keeps native system surfaces); status tokens replace ~30 raw `.green/.red/.blue/.purple/.white`; **WCAG contrast is a unit test** (`ThemeContrastTests`: 4 accents × 2 schemes × 2 contrast modes, ≥4.5:1 text / ≥3:1 fills, asset↔code parity). Accent picker in More → Display (`@AppStorage sggs_accent` → `\.palette` environment). Light saffron tuned `#E8730C→#E06E09` to clear 3:1 on paper.
- **Premium UI:** Reader hero (paper/ink canvas, gold continues-capsule, directional page-turn with no spinner flash, validated jump input); Explore hub hero gradient + pressable cards; Clock ember-wash now-card + AX-safe mode picker + range-validated manual coordinates; one `ModePill` component replaces six copy-pasted pill patterns; Card v2 (shadow in light / hairline in dark); branded ੴ empty states; motion layer gated on Reduce Motion (`Components/Motion.swift`, ≤0.3 s springs); glass-tab-bar clearance on iOS 26.
- **Widgets/share/launch/icon:** widgets get brand identity + honest empty-state copy + font actually bundled; share cards render scheme-correct paper/ink with gradient rule + gold citation; launch screen is paper/ink with a saffron-tinted ੴ at real 1x/2x/3x (+ dark variants); deterministic app-icon generator (`ios/tools/make_app_icon.swift`) produces light/dark/tinted 1024s (ੴ in Sant Lipi on the saffron→gold ramp).
- **Verification:** kit 17/17 · app 41/41 (24 unit incl. 6 hardening + 6 contrast, 17 UI incl. new accent-persistence test) on iPhone 17 sim; perf budgets green; grep gates (no raw colors / no `withAnimation` outside Motion / no hex outside DesignTokens); light+dark screenshot sets captured and reviewed vs pre-pass baseline; `git diff -- corpus db ios/Packages` empty — **scripture byte-identical**. Branch `ios-premium-v2`. Human-gated as before: signing/TestFlight, Granthi saroop review.

## v2.12.0 — 2026-07-11 — Raag Timing Knowledge Layer + Bani Forms metadata (additive; scripture byte-identical, proven)
- **Timing as attributed claims, never facts** (`Raag_Timing_Knowledge_Layer.md`): 7 NEW tables (`timing_sources`, `raag_timing_claims`, `shabd_raag_map`, `shabd_musical_markers`, `shabd_structural_form`, `shabd_poetic_genre`, `timing_migrations`). 46 seeded claims — 32 primary pahar placements across all 31 raags (majority Gurmat Sangeet convention, pahar 1 = 6–9 AM … 8 = 3–6 AM; **pahar 7 deliberately empty**), 5 **disputed variants** (Gauri, Tilang, Gaund, Ramkali, Kedara), 2 seasonal (Basant/Malhar), 7 ceremonial (Anand Karaj, Ghorian/Alahunian, Antim Sanskar, Rehras & Kirtan Sohila, Asa di Var, Rehras/So Dar) — every row citing a `timing_sources` entry; divergence is preserved with citations, never adjudicated. Seed is idempotent (INSERT OR IGNORE vs a COALESCE unique index).
- **Bani forms derived from verbatim headings only** (`pipeline/timing/derive_bani_forms.py`): shabd→raag map for all 5,380 compositions, musical markers (ghar ੧–੧੭, partaal, rahao/rahao-dooja, all **9 traditional dhunni vaars**, jati marks incl. ਦਖਣੀ/ਸੁਧੰਗ/ਜਤਿ), structural forms, and heading-stated poetic genres. `comp_type` (known-mislabeled) is never trusted — kept only as a hint in `source_label`; unknowns stay NULL, never guessed. No `lavan` genre by design (ਲਾਵ is never a heading; it lives as the Anand-Karaj ceremonial claim).
- **Integrity machinery**: Step-0 checksum-verified backup + committed per-table baseline (`audit/scripture-baseline.json` — rows + data SHA-256 + schema SHA-256 of all 46 pre-existing tables); whitelist-enforced transactional migration runner with a **proven** DROP-only rollback; `guard_scripture.py` standing gate (**PASS: all 46 tables byte-identical after migrate+seed+derive**); 21/21 layer gate tests; additive stage 7b in `rebuild_all.sh`; MANIFEST re-stamped (`db_sha256` → `b513da34…`) with a `scripture_baseline` pointer.
- **API** (`serve.py` 2.12.0): `/api/timing/clock|raag|divergence`, `/api/forms?comp_id=`, `meta.timing_available` — all additive, degrading to `{"available": false}` on DBs without the layer.
- **UI**: **/raag-clock** (SVG 24-h dial — day/night themed arcs, glowing current pahar + live hand, ghosted† variants, dark "quiet hours" pahar 7 with its note, Basant/Malhar seasonal ring, keyboard-focusable markers with cited tooltip, screen-reader table twin, "What raag is it now?" widget with fixed-clock + solar NOAA modes and next-pahar countdown); **/divergence** (side-by-side conflicting claims with tradition/confidence badges + citations, card layout on mobile); **reader timing chip** (dashed metadata chip beside the raag chip, toolbar "timing" switch, default ON, `show_timing`). Pure `pahar.js` with a 47-case Node gate (boundaries, midnight wrap, DST wall-clock, NOAA invariants, polar guard).
- **Fidelity**: scripture proven byte-identical by the committed baseline (guard PASS); corpus `72c86816…` unchanged; `/api/health` all-true. New tables are additive; the DB file-hash change is the documented, guarded consequence.

## v2.11.0 — 2026-06-26 — "Apple-grade" hardening & accessibility pass (display/server/docs only; scripture byte-identical)
- **Server robustness (`webapp/serve.py`, `webapp/verify.py`).** Fixed a crafted-input crash: a `"`/`*`/`(` in `/api/verify?q=` produced a malformed FTS5 expression → **HTTP 500** (it leaked `OperationalError: unterminated string`). `verify.py` now sanitises and quotes each FTS token as a literal and drops empties, with a central empty-MATCH guard in `_fts_query` (this also closes a latent empty-`OR` 500 from vowel-stripped translit tokens). 500 responses now return a generic body (full detail stays on stderr) instead of leaking the exception type. `/api/themes/network?min_ppmi=` is clamped to `[0,1]` with a `math.isfinite` guard (NaN/inf previously slipped through and returned empty edges). Added `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer` to all responses.
- **Accessibility.** `<html lang>` corrected to `en` (the UI is English prose) with `lang="pa"` now marking the actual Gurmukhi verse containers (reader / search / panel / trail) so screen readers pronounce scripture correctly; pinch-zoom re-enabled (`maximum-scale=5, user-scalable=yes`); OS **reduce-motion** now honoured for the D3 charts (force layout settles synchronously instead of animating; chord transitions become instant); a **keyboard/screen-reader data-table** text alternative was added under the theme-co-occurrence chart (the documented "mouse-only charts" gap); larger pin touch targets; clearer saroop-toggle label.
- **UX.** Friendlier search empty-state (echoes the query + suggested themes + Index link) and a styled **404 page** (`serve.py` serves it for unknown paths).
- **Repo/docs.** Stray display-fidelity artifacts (`webapp/static/_cmp/`) git-ignored; `Validation-Report.md` banner-flagged as superseded; `MASTER-INDEX` theme count corrected (53 → 54).
- **Fidelity.** No DB rebuild — `db_sha256` unchanged (`cde0baa6…`), corpus `72c86816…`. `reconcile.py` char-exact (1,643,385) + `golden_test.py` all-pass + `/api/health` all-true re-verified; search results byte-identical vs the pre-change baseline. Presentation/server/docs layers only.

## v2.10.1 — 2026-06-20 — Traditional saroop is now the default rendering (display-only)
- **Traditional-saroop toggle now defaults to ON.** The Granth renders in the original saroop (the single tucked addha-yayya for the doubled subjoined-ya) out of the box, matching the printed Bir's wording; the **ਯ** header toggle still switches to the verbatim two-glyph form, and an explicit reader choice is stored in `localStorage` and respected on return. Initial state is applied without persisting, so the default can be changed later without overriding readers who never toggled.
- Still **display-only / scripture byte-identical**: the stored corpus, DB, API, FTS search, and Copy-verse remain verbatim (`db_sha256` unchanged `cde0baa6…`, corpus `72c86816…`); the variation-selectors never reach stored text, search, or the clipboard. No DB rebuild. Reversible (toggle off, or flip the default in `saroop.ts`).

## v2.10.0 — 2026-06-20 — Authentic Gurmukhi display font (Sant Lipi) + opt-in traditional-saroop toggle (display-only)
- **Bundled the Sant Lipi webfont** (SIL OFL 1.1; 27.8 KB variable WOFF2 at `frontend/public/fonts/`, `@font-face` + prepended to `--font-gm` in `global.css`, preloaded in `Base.astro`) so the Granth renders identically on every device instead of falling back to whatever Gurmukhi font each OS happens to ship. `unicode-range` scopes it to the Gurmukhi block (+ dandas + VS), so transliteration/English keep the system Latin font even inside a `.gm` element. Verified full coverage of all **67 corpus codepoints (zero tofu)**; license shipped at `/fonts/OFL.txt`.
- **Opt-in "traditional saroop" toggle** (header **ਯ**, default **OFF**; `frontend/src/scripts/saroop.ts`): a DISPLAY-ONLY transform that renders the source-faithful doubled subjoined-ya `੍ਯ੍ਯ` (and single `੍ਯ`) as Sant Lipi's tucked addha-yayya via Variation-Selector markup injected **only** into the rendered glyphs. The stored corpus, DB, API, FTS search, and **Copy verse** all use verbatim Unicode; a `copy`-event interceptor strips the selectors from any selected text, so the clipboard is always verbatim. Sihari-on-yayya and pairin haha/rara/vava are left plain. State persisted in `localStorage`; re-applied to dynamically-rendered scripture via a `MutationObserver`.
- **Scripture byte-identical — presentation layer only.** `db_sha256` unchanged (`cde0baa6…`), corpus sha256 unchanged (`72c86816…`); no DB rebuild (UI-only release, version decoupled from DB). Validated by a Phase-0 feasibility spike + SME QA (coverage, transform correctness on all 9 cases, clipboard/search safety). **Fidelity note:** Sant Lipi's addha-yayya is the accepted Shabad-OS rendering — *inline*, not the deep subscript of some printed Birs — which is exactly why the toggle ships opt-in, pending a Granthi/scholar's review.

## v2.9.5 — 2026-06-19 — Insights accuracy: theme-tag curation + faithful network/radar (audit-driven, live-verified)
- **Theme tagging curated** (`validation/concepts_*.json`, from `../SGGS-Insights-Audit-2026-06-19.md`): `kaam` dropped ਕਾਮਣਿ ("bride") + ਕਾਮਿ ("of no use") → 473→320 verses; `moh` dropped the pronoun ਮੋਹਿ → 810→471; `simran` gained the ਧਿਆਨ/dhyaan + ਅਰਾਧਿ/ਆਰਾਧਿ family → 1,255→2,128 (large recall gap closed); `krodh` gained the full-vowel ਕਰੋਧ spelling → 211→229; the conflated **`akal_kaal` split into `akal` (the Eternal) + `kaal` (death/time)** — `kaal` now correctly clusters with jam/mukti. Independent SME re-grade: every change improved precision/recall with **zero regressions** (control concepts byte-identical). Concepts 53→54; `ml_analytics_builder.py` integrity gate updated.
- **Resonance refreshed** (`build_resonance.py`) so the Cross-Contributor chord matches the v2.9.4 exact-cosine `line_neighbors` (it had been built against the older neighbor graph; the shrink was uniform, so rankings were unaffected).
- **Theme-network render** (`analytics.ts` + `serve.py`): now fetches the full edge set and opens at min-PPMI 0.7 (~470 strongest links), with the slider revealing **all ~1,255** bonds down to 0 (caption discloses it); the **radar caption** is clarified so the ×-multiple reads off the ring labels.
- **`build_shabad_neighbors`** hardened: the cosine matmul is wrapped in `np.errstate` + `np.nan_to_num` so a stray non-finite value can never reach the top-K (silences a benign float32 BLAS warning).
- **Audit findings re-confirmed**: theme-network PPMI/Jaccard recompute matched the DB exactly (0 mismatches); fingerprints/stylometry/raag/vaars correct; rendering faithful. `MANIFEST.db_sha256` → `cde0baa6…`. **Scripture byte-identical** — analytics/UI layers only; reconcile char-exact, integrity gate green.

## v2.9.4 — 2026-06-19 — Lineage redesign · Insights clarity · Semantic Trail accuracy + UX (live-verified)
- **Semantic Trail / "closest verses by meaning" engine rebuilt for accuracy.** `pipeline/build_semantic_vectors_lite.py` now computes **exact sparse TF-IDF cosine** (the lossy 128-d random projection is gone), **excludes header/label lines**, **de-duplicates verbatim-English twins**, applies a **0.30 min-cosine floor**, and stores **true cosine** as `score` (`line_neighbors_source = 'tfidf-exact-cosine-lite'`). An independent SME re-grade found NEW **better on 21/32** stratified seeds (same on 9, worse on 2 — minor list-shortening). Whole-corpus it removed **21,346 verbatim-twin** neighbour rows and **all header-label** neighbours, and eliminated OLD's **4,929 impossible >1.0** "scores" (random-projection artifacts; NEW is true cosine ∈ [0.30, 1.0]). Cross-Granth traversal preserved (98% cross-shabad, 88% cross-raag). Build-time dep: **scipy**. Full audit + before/after: `../SGGS-Trail-Audit-2026-06-19.md`.
- **Trail / Reader UX.** Raw "%" replaced with calibrated **relatedness bands** (Strong / Related / Faint echo); honest dead-end state ("this verse stands apart" + a "Begin a new trail" button) instead of a contradictory heading; **Ang-labeled breadcrumb** with reset; **Pin + Copy** on the current verse (Pin wired into the Study Trail FAB); English line-clamp for tidy, even cards.
- **Lineage ("The Contributors") redesign.** Magazine-style hero with live stats, an interactive kind-legend filter, three views (Timeline / By tradition / Most Bani), medallioned era-banded cards, rich profile panels (composition stats, signature themes, distinctive words), and a Compare-two-voices feature.
- **Insights clarity.** Plain-language captions (tech + non-tech) across all analytics charts and the Constellation / Themes / Trail / Lineage intros.
- **`load_translations.py`** now records the true `meta.translations_en` count (58,039).
- **Provenance:** `MANIFEST.db_sha256` re-certified to the rebuilt DB (`4d00e571…`); the change is the additive `line_neighbors` table only. **Scripture byte-identical throughout** — every change lives in the analytics/UI layers; reconcile char-exact, golden all-pass. Verified live in-browser (light + dark).

## v2.9.3 — 2026-06-19 — Concept Constellation performance fix (live-verified in browser)
- **Bug (found by a live browser walkthrough of all 8 tabs):** the Concept Constellation hung on "Loading…" for the **default** concept (`satguru`, 6,319 verses) — the request never returned (no error). Smaller concepts (e.g. `vahiguru`, 82 verses) rendered instantly and correctly.
- **Root cause:** the per-concept cluster query self-joins `concept_lines` on `line_id` (`co.line_id=cl.line_id`), but `concept_lines` was indexed only on `concept` — so the join degraded to ~O(n²) on large concepts.
- **Fix:** added `CREATE INDEX idx_cl_line ON concept_lines(line_id)` in `pipeline/build_db.py` (now baked into every `rebuild_all.sh`) and to the shipped DB. Constellation now renders `satguru` instantly into 9 thematic sub-constellations — confirmed live. All other tabs (Search, Reader, Index, Themes, Lineage, Trail, Insights) and the full ML/analytics layer (theme-network/PPMI, stylometry, resonance, raag streamgraph, Vaars, semantic neighbors) verified working.

## v2.9.2 — 2026-06-19 — post-2.9.1 maintenance: provenance re-certified, docs/version synced, rebuild script completed
- **Live verification pass (2026-06-19)** confirmed scripture integrity against the *running* system: `reconcile.py` char-exact (1,643,385 chars), `golden_test.py` all-pass, all 1,430 Angs gap-free, 60,658 lines, `/api/health` 6/6 green, search modes correct (Anand Sahib→Ang 917, baba farid→Ang 1377), p50 1.8 ms. The **Ang 1256 "ਵੈਦ ਨ ਭੋਲੇ ਦਾਰੂ ਲਾਇ" recurrence is a confirmed legitimate refrain** (verified in-DB — three occurrences with different end-markers — and against two external publishers); it is NOT a duplicate and must not be de-duplicated. Full report: `../SGGS-Live-Verification-2026-06-19.md`.
- **Provenance fixed:** the shipped DB had drifted from `MANIFEST.json` (analytics/vaars built 06-14/06-15, after the 06-13 manifest). `MANIFEST.json` `db_sha256` re-certified to the on-disk DB (`5be9aa…`, the freshly rebuilt DB), `version` → 2.9.2.
- **Version hygiene:** `serve.py` `APP_VERSION` → 2.9.2, README badge + `MASTER-INDEX.md` synced to v2.9.2, and MASTER-INDEX's wrong "60,193" line count corrected to **60,658**; `build_db.py` now stamps `meta.version` from `webapp/serve.py:APP_VERSION` (no longer hardcoded `'1.4.0'`).
- **Reproducible rebuild completed:** `rebuild_all.sh` now also runs the v2.0 structural enrichment (`enrich_v2.py --apply` → `stanza_index`/`pada_total`/`source_category`) and the Insight-Engine builders (`ml_analytics_builder.py`, `build_semantic_vectors_lite.py`, `build_resonance.py`, `build_vaars.py`), so a from-scratch rebuild reproduces the full shipped DB (analytics/vaars/neighbors). *Script edits passed QA review but have not been run end-to-end (no shell) — validate on the next real rebuild.*
- **Known/deferred:** one line with empty `translit_norm` (id 35328, Ang 829 — fixes on next rebuild); source-faithful `ਓ ੁ` / isolated-matra rows in the Sahaskriti zone flagged for scholarly review (corpus is char-exact to the source PDF); analytics D3 chord/streamgraph remain mouse-only (a11y).

## v2.2.0–v2.9.1 — 2026-06-14/15 — Astro UI + Insight Engine Phases 2–3 (consolidated; CHANGELOG had lagged)
- **UI migrated to an Astro multi-page app** (offline monolith) + premium Tailwind v4 redesign + path-safe static server.
- **v2.3.0** Phase 2: offline semantic vectors (`line_neighbors`) + Insights dashboard (D3 / Chart.js) + Related Verses.
- **v2.4.0** Semantic Trail + Contributor Timeline (Lineage). **v2.5.0** Cross-Contributor Resonance Map (D3 chord; `author_resonance`).
- **v2.6.0** Raag Theme-Progression streamgraph + Sehaj focus mode. **v2.7.0** AI-powered Cross-Reference Study Trail.
- **v2.8.0** Vaar Anatomy (`vaars`/`vaar_units`) + Majh pauri fix + repo hygiene. **v2.8.1** Study-Trail localStorage + analytics a11y.
- **v2.9.0** Concept Constellation + network-graph keyboard a11y + Maru-M5 ordinal pauri fix. **v2.9.1** Constellation filter by author + raag.
- (Reconstructed from git history on 2026-06-19; per-release detail is in the commit log. These releases were search-untouched/additive; scripture byte-identical throughout.)

## v2.1.0 — 2026-06-13 — Insight Engine Phase 1: offline analytics (additive DB; search untouched)
- **From search engine to insight engine** — a 3-agent SME design pass (ML methodology / domain-ethics / architecture+vector) produced a statistically rigorous, respectful analytics layer. All computation is **offline** in `pipeline/ml_analytics_builder.py`; the live server gains only cached `SELECT`s and **zero** new runtime dependencies. Full design: `ML_Analytics_Engine.md`.
- **The data is purely additive.** The builder copies the DB, **adds 7 tables**, and asserts every existing table (`lines`, `fts*`, `variants`, `translations`, `concepts`, `concept_lines`) is **content-hash identical** — verified. `serve.py`'s search path is untouched. (This release does change `db/sggs.sqlite`: `db_sha256` → `9f629b90…`, +<0.5 MB.)
- **Shipped tables:** `theme_network` (theme co-occurrence by **PPMI + Jaccard** — raw counts are base-rate biased, so this surfaces real associations like kaam↔krodh and anhad↔shabad, not just frequent ones), `theme_fingerprint` (per author/raag theme **emphasis as lift**), `author_analytics`/`raag_analytics` (**MATTR** vocabulary richness, hapax, word/line structure), `author_distinctive_terms` (**Monroe log-odds** distinctive English words), `shabad_neighbors` (**related shabads** by IDF-weighted theme-profile cosine), `analytics_meta` (provenance + caveats).
- **The sentiment decision (important).** The domain/ethics SME demonstrated that generic sentiment (VADER/TextBlob) mislabels **~47%** of devotional lines and *inverts* the most sacred idioms — scoring "dying while alive → liberation" as the **most negative line in the corpus**, and *bhau*/awe and *viraha*/longing as negative. **No sentiment model ships.** Affect is expressed through the corpus's own verified themes (anand→joy, prem_pyar→devotion, maran_jeevan→detachment, bhau→awe, bhana→surrender, nimrata→humility). Nothing ranks or judges scripture.
- **New endpoints (additive, cached, graceful):** `/api/themes/network`, `/api/analytics/author`, `/api/analytics/raag`, `/api/related` — each carries a `note` framing it as descriptive, never a judgement.
- **Vector search:** a feasibility report (`Vector_Search_Feasibility_Report.md`) concludes that live semantic search needs the transformer at runtime (breaks the stdlib-only server), so the sovereign-fit path is **offline-precomputed neighbors**. Phase 1 ships theme-grounded related-shabads; a MiniLM line-level semantic upgrade (+9 MB, zero runtime deps) is a documented one-command Phase-2 regen.
- **Validation:** existing tables content-identical; search canonical spot-check unchanged; **chaos 175/200** held; all endpoints 200; build ~2 s (2,520 edges, 2,265 fingerprints, 45,430 neighbor rows). Footer `APP_VERSION` → 2.1.0.

## v2.0.8 — 2026-06-13 — Index page: tabbed sub-navigation (frontend; DB byte-identical)
- **Problem:** the Index view stacked all three grids (Major Compositions, The 31 Raags, Banis & closing sections) vertically — ~40 large cards, so reaching the Nitnem/closing banis meant a long scroll.
- **Fix — a client-side tab/pill sub-navigation** that toggles between the three, eliminating the scroll. The three existing grids were wrapped in tabpanels (`#tab-major` / `#tab-raags` / `#tab-sections`); a pill row (`#raagTabs`, reusing the search page's `.modes` chip styling) toggles them via a small `showRaagTab(key)` that sets `display` on the panels and `.on`/`aria-selected`/`tabindex` on the pills. Default view = **Major Compositions**. **Guardrail honoured: the data arrays (`QUICK_ACCESS`, `CLOSING_FIX`) and every card render template are byte-identical — only display visibility was added** (the grids `#quickOut`/`#raagsOut`/`#sectionsOut` are unchanged, just wrapped).
- **Top nav label** renamed "Raags" → "Index" (the `data-v="raags"` route is unchanged) to reflect that the view holds the whole structural index, not only the 31 raags.
- **Accessibility (proper WAI-ARIA tabs):** `role="tablist"`/`tab`/`tabpanel`, `aria-selected`, `aria-controls`, `aria-labelledby` linking each panel to its tab, roving `tabindex`, and keyboard support — Enter/Space activate, Arrow keys move focus **and** activate ("follows focus", since switching is just a display toggle). Two parallel SME reviews (a11y/UX + functional/no-regression) returned SHIP; both shipped nits (arrow auto-activate, aria-labelledby) were applied. The new `#raagTabs` handlers are id-scoped and don't collide with the search `#modes` chips.
- **Frontend only** (`index.html`); `serve.py` changed one line (version). DB byte-identical (`db_sha256` f0a64f78), never staged. Validated: JS `node --check` clean, tags balanced, toggle logic simulated (exactly one panel visible, active pill tracks), live HTTP 200 with all markers, card routing unaffected (event bubbles through the wrappers), 0 search impact. Footer `APP_VERSION` → 2.0.8.

## v2.0.7 — 2026-06-13 — Raags page: Bhagat-Salok section fix + Major-Compositions Quick Access (frontend; DB byte-identical)
- **Reported flaw — the "Banis & closing sections" grid showed "ਚਉਬੋਲੇ — Angs 1363–1384" (815 lines), erroneously swallowing two standalone sections.** Ground-truthed: the section-header lines ARE present and correct in the text (`ਸਲੋਕ ਭਗਤ ਕਬੀਰ ਜੀਉ ਕੇ` at Ang 1364, `ਸਲੋਕ ਸੇਖ ਫਰੀਦ ਕੇ` at Ang 1377), but the `lines.section` metadata column (and therefore the aggregated `sections` table) carried "ਚਉਬੋਲੇ" forward across both, so one row absorbed all three.
- **STEP 1 — closing sections corrected at the display layer** (`CLOSING_FIX` in `index.html`): the swallowed row is split back into **ਚਉਬੋਲੇ (1363–1364, 24 lines)**, **ਸਲੋਕ ਭਗਤ ਕਬੀਰ ਜੀ (1364–1377, 494 lines)**, **ਸਲੋਕ ਭਗਤ ਫਰੀਦ ਜੀ (1377–1384, 298 lines)** — line counts ground-truthed against the header-bounded id ranges (24+494+298 = 816 ≈ the 815 it had swallowed). The corrected array drives both the grid render and the click-routing (kept index-aligned). The Reader's section chip for Angs 1364–1384 gets the same correction so a click lands on a page whose chip matches the card.
- **STEP 2 — new "Major Compositions — Quick Access" grid above the Raags grid.** Six routing cards for the most-sought banis that live structurally *inside* a raag (so they don't belong in "closing sections" and were previously buried): **ਸੁਖਮਨੀ ਸਾਹਿਬ → Ang 262**, **ਆਸਾ ਕੀ ਵਾਰ → 462**, **ਅਨੰਦੁ ਸਾਹਿਬ → 917**, **ਬਾਵਨ ਅਖਰੀ → 250**, **ਸਿਧ ਗੋਸਟਿ → 938**, **ਓਅੰਕਾਰੁ (Dakhni) → 929**. Every Ang verified against the composition's section-header line in the corpus. Cards route via a new `data-ang` delegated handler; keyboard-accessible (role=button, tabindex, Enter/Space) like the existing tiles.
- **Frontend only** (`index.html`); `serve.py` changed by one line (version stamp). DB byte-identical (`db_sha256` f0a64f78), never staged. Validated: JS `node --check` clean, tags balanced, live HTTP 200 with all new markers present, all 6 routing Angs + the 1363/1364/1377 section Angs return valid pages, 0 canonical search regressions (engine untouched). Footer `APP_VERSION` → 2.0.7.
- **Root-cause note / optional follow-up:** the underlying defect is in `lines.section` (and the derived `sections` table), which is *not* an FTS-indexed column — so a targeted `UPDATE` to re-tag Angs 1364–1376 as Salok Kabir and 1377–1384 as Salok Farid, then rebuilding the `sections` aggregation, would fix this at the data layer with **no FTS/search impact**. Deferred to keep the DB byte-identical per the project convention; the display-layer fix above makes the UI correct in the meantime.

## v2.0.6 — 2026-06-13 — Proactive hardening: 4-agent corpus QA fleet (query-side only; DB byte-identical)
- **Moved from reactive patching to proactive corpus-wide hardening.** A read-only 4-agent QA fleet (lexicon coverage, phonetic fold-gaps, hukam/passage boundaries, adversarial seeker queries) swept the corpus for latent loopholes before users hit them. Every proposed fix was ground-truthed against the DB and gated against "do no harm" (chaos ≥175/200, exact round-trip ≥99.3%, 0 canonical regressions). Full write-up: `Proactive_Hardening_Report_v2.0.6.md`. DB unchanged (`db_sha256` f0a64f78), never staged.
- **Shipped — modern pronoun/particle/compound/named-figure lexicon layer (12 entries, all canon-verified, 0 hijack):** `mein`/`me`→ਮਹਿ/ਵਿਚਿ, `ye`→ਇਹੁ/ਏਹ, `main`→ਮੈ/ਹਉ, `inka`→ਤਿਨ, `jivan`→ਜੀਵਨੁ, `mua`→ਮੂਆ, `keertan`→ਕੀਰਤਨ, `raidas`→Bhagat ਰਵਿਦਾਸ (was **0 results**), `waheguruji`→ਵਾਹਿਗੁਰੂ, `sachkhand`→ਸਚ ਖੰਡ (was 0 results; now Ang 8), `kirtan sohila`→ਸੋਹਿਲਾ. With the v2.0.5 का/के/की postpositions this completes the modern function-word class — a handful of words that recur on tens of thousands of lines.
- **Shipped — boundary DEFECT-1:** the Hukamnama complete-unit window was ±9 comps; exactly one Vaar (Maajh, comps 399–409 at Ang 141) has a 10-comp Salok run before its Pauri, so a seed at the run's head returned a lone salok. Widened to ±15. Proven safe by a full before/after diff over all 4,703 body comps — **exactly 2 comps change (399, 409), both fragment→complete**; everything else byte-identical, 0 over-merges.
- **Found but deliberately deferred (documented, not shipped):** `jiu`→`jeeu` (false-friend with ਜਿਉ "as", risks 562 lines — skipped); DEFECT-2 Vaar-salok interposition (~0.26%, root cause is the `comp_type` mislabel — 74 of 116 `ਵਾਰ`-typed comps are real >8-line compositions, so a query-side merge would over-collect; needs the DB `comp_type` correction); not-in-corpus intercepts for Dasam/greeting phrases (needs a confidence-floor design, not a brittle blocklist — flagged as the top next item); `god` English false-friend (needs a tier reorder). Caught and discarded several agent errors: hallucinated `waaste`/`vaste` entries (don't exist) and dead targets `jio`/`rehraas`/`japu`/`japajee` (0 lines).
- **Validation:** 0 canonical regressions; chaos 175/200; round-trip exact 99.3%/100% pass@3 (0 miss), casual 98.4%/99.7%; casual-quote battery 98.1%/99.8%; `/api/health` 6/6; hukam sweep over 5,380 comps = 0 over-merges/0 crashes, seed 399 fixed (4→93 lines). Footer `APP_VERSION` → 2.0.6.

## v2.0.5 — 2026-06-13 — Modern postposition layer for casual-quote search (search-logic only; DB byte-identical)
- **Reported bug — `jamuna ka kul khel kelio` returned a short decoy (Ang 651) instead of the line the user was quoting — FIXED.** The verbatim line is **Ang 1403** (`…jamunaa kai kool khel khelio jin gi…`). (Ground-truthing corrected the brief: the line is on Ang 1403, not 1195, and the word is `kool`, not `kooli`.)
- **Root cause (ground-truthed, not the surface diagnosis).** Aspirates are *already* folded — `roman_norm` collapses `kh→k` and voices `k→g`, so `kelio` and `khelio` **both** fold to `gl` today; a "query-side aspirate swap" would have been dead code. The real failure is the **opposite**: the fold is so coarse that `kul`, `khel`, `kelio` all collapse to `gl` and the Hindi postposition `ka` collapses to a weak 1-char `g` and drops out — so the 5-word quote degenerated to "`jmn` AND `gl`", which thousands of lines satisfy, and BM25 floated a short unrelated line to #1.
- **The systematic fix — a modern postposition layer (closed class) in `SEEKER_LEXICON`.** The Hindi/Punjabi function words का/के/की/कउ/को (`ka`/`ke`/`ki`/`kau`/`ko`) are mapped to the Gurbani spellings the corpus actually uses (`kai`/`kaa`/`ke`/`kee`/`kau`/`ko`). This restores a **strong exact-translit discriminator** for the word the fold was throwing away — `jamunaa kai kool khel khelio` now out-scores the decoy. These five words recur on tens of thousands of lines, so this lifts the whole "casual quote" class, not one query. Additive OR-alternatives only (the canonical fold stays in every token's group), so matching can't regress.
- **Why not "in the database for all lines".** The DB-level lever is `roman_norm`, and it *already* handles aspirates — the gap is coarseness, not a missing fold rule. Making the fold finer would need a full re-migration (translit_norm + norm_blob + FTS rebuild) and would trade away the hard-won 99.3% / 175-chaos precision to chase a fold that's coarse *by design*. The correct, lower-risk lever for a closed function-word class is the query-side lexicon. (A tier-reorder to let the in-order passage tier win for quotes was evaluated and **declined** — the lexicon already drove the casual-quote battery to 0 fails, and reordering carries the documented passage-ranking regression risk.)
- **New permanent harness:** `pipeline/casual_quote_harness.py` measures this class corpus-wide — sample real lines, type them as a casual modern fragment-quote (modern postpositions + dropped aspirates + shortened vowels), check top-1/top-3. This is the "loop over all the lines" regression guard for the class.
- **Validation:** target `jamuna ka kul khel kelio` → **Ang 1403 #1** (variant-match); a second same-class case `gur ka bai ujal haumai mal` → **Ang 121 #1**; casual-quote battery **98.8% pass@1 / 100% pass@3 (0 fails)**, up from 1 fail; regression gate **0 canonical ranking regressions**; chaos **175/200** (parity); round-trip **exact 99.3% / 100% pass@3**, **casual 98.4% / 99.7%** (all unchanged); bare `kul`/`ka`/`ke` queries verified not hijacked. An independent fresh-eyes SME reviewer ran 15+ realistic multi-word queries containing these tokens — verdict **SHIP**, no regression, no collision (canonical form always present in the OR group). Footer `APP_VERSION` → 2.0.5; DB byte-identical (`db_sha256` unchanged f0a64f78), not re-committed.

## v2.0.4 — 2026-06-13 — Overnight hardening pass: 6-agent audit + fixes (code only; DB byte-identical)
- **A six-dimension read-only SME audit fleet** (backend/security, search precision-recall, data integrity, frontend/a11y, API contract, performance) swept the whole app for loopholes. Findings were triaged into a no-break fix plan and shipped in four validated batches. Full detail: `Audit_Report.md`. The DB (`db/sggs.sqlite`) is untouched — `db_sha256` unchanged (f0a64f78…).
- **Batch 1 — backend hardening (no ranking change).** `/api/search` now clamps `limit`/`offset` (a negative `limit` was `LIMIT -1` in SQLite = a full-corpus dump of 5,662+ rows); `/api/word` strips `"`/`*` (a bare quote crashed the FTS `MATCH` with an HTTP 500); `api()` guards an empty path and a missing `ang`/`shabad` id (clean 400 instead of an `IndexError`); `HAVE_FTS` is initialised for **every** endpoint (`/api/word` returned `[]` on a fresh server); `fts_query` strips `*` on all terms; `search_fts`/`search_like` take a column allowlist; `term_concepts` uses a double-checked lock (TOCTOU on the lazy concept index under threads); `hukam_package` guards an empty-corpus draw; `blob_search` skips only absurd 15+ token pastes (DoS bound).
- **Batch 2 — search quality (0 chaos regressions).** The phonetic-fold tier now **excludes header lines** — `bihaagarhaa` folds to the same `vhgr` as `vaahiguroo`, so raag/author captions polluted `waheguru ji` (#2/#3) and `jio prabh` (#3); now gone. `baba farid` resolved to a vrata line because `baba` is a honorific that drops to one token (so honorific-drop never fired) — added a `baba farid`→`phareed` bigram; `maaya`→`maaiaa`, `kya`→`kiaa` (a 1-char weak fold was dropping the distinctive token). `variant_search` now **dedupes identical OR-groups** so a repeated mantra (`satnam waheguru satnam waheguru`) no longer inflates the all-but-one threshold and crashes into the junk blob tier — it now returns the ਵਾਹਿਗੁਰੂ line.
- **Batch 3 — API consistency + perf (additive).** `/api/search` attaches English translations for **every** mode (roman/gurmukhi/theme/first/variant previously returned none); `related_themes` is always present; `/api/verify` now returns `comp_id` + `section` so the UI can open the full shabad from a verified line; `/api/meta` is cached (drops the ~50 ms concept-count join from every page load).
- **Batch 4 — frontend a11y / robustness / XSS.** Dialog focus management + Tab focus-trap + `aria-labelledby`; mode chips are a real keyboard radiogroup; result/verify cards are keyboard-activable; `aria-live` results, labelled Ang input, `aria-current` nav, skip link, `lang="en"` on English text; `go()` request-stamp race guard (no stale results); loading states; "Another" spam guard; boundary nav labels; `esc()` also escapes `>`/`"`, related-theme links moved off inline handlers; dynamic `--nav-h` so the sticky reader toolbar clears the wrapping nav on phones; 44px touch targets; Japji title shows "Guru Nanak Dev Ji (M1)" instead of a blank byline.
- **Validation (every batch).** In-process regression gate (canonical query set frozen — 0 ranking regressions across all four batches); chaos **175/200** (parity held); full-corpus round-trip **exact 99.3% pass@1 / 100% pass@3**, **casual 98.4% / 99.7%** (≥ baseline); live HTTP smoke test (page + every endpoint 200, the `word?w="` 500 fixed); JS `node --check` clean. DB sha256 verified byte-identical. Footer `APP_VERSION` → 2.0.4.
- **Deliberately deferred (documented, not shipped):** the comp_type source mislabels and Japji NULL-author / refrain-translation gaps are DB-layer items requiring a re-migration (the title/byline already work around them in the display layer); the all-but-one OR-fallback perf cap (correctness > ~40 ms on a local app); a light-mode saffron contrast tweak (exact values in `Audit_Report.md`, left to your call since the app is dark-mode-primary).

## v2.0.3 — 2026-06-12 — Shabad modals show a real composition title (frontend; DB unchanged)
- **Reported flaw — the random/Hukam modal showed "Random shabad · Ang N" and the invocation but no composition title.** The actual title header (e.g. ਸਲੋਕ ਮਹਲਾ ੪) sits at a section's start, outside the seed unit, so it isn't in the returned package.
- **Fix:** a `compTitle()` helper synthesizes a title from the metadata every line already carries — works for ALL shabads regardless of whether a title header is in the unit. The random modal and the composition modal now lead with a styled header: **Gurmukhi descriptor** (raag, e.g. ਧਨਾਸਰੀ / ਆਸਾ / ਗਉੜੀ; or the section, e.g. ਸਲੋਕ ਵਾਰਾਂ ਤੇ ਵਧੀਕ / ਜਪੁ) above a **muted line** of author + Ang (e.g. "Guru Arjan Dev Ji (M5) · Ang 673").
- `comp_type` is deliberately excluded from the title — the source mislabels it for some compositions (Japji as ਰੁਤੀ, shabads as ਪਉੜੀ), so surfacing it would print wrong forms. Raag/section + author are reliable.
- Frontend only (`index.html`); no API/DB change. Footer → 2.0.3.

## v2.0.2 — 2026-06-12 — Hukamnama returns complete structural units (endpoint refactor; DB unchanged)
- **Reported flaw — "Hukam-style random" returned fragments** (e.g. on Ang 951, a lone `Salok Mahala 3` ending `॥੧॥` with no Pauri). Root cause: `/api/random` fetched a single random `comp_id`, but — exactly as the v2.0 checksum audit found — `comp_id` isolates a Vaar's Saloks from its concluding Pauri.
- **Fix:** new `hukam_package()` expands a random seed to its **complete liturgical unit**:
  - *Vaar* — a Salok attaches to its concluding **Pauri**, and a Pauri gathers all the **Saloks that precede it** (back to the prior Pauri, never across it). Ang 951 now returns the full Salok(s) + Pauri ending `॥੧੦॥`.
  - *Standard shabad* — already one `comp_id` holding all Padas + Rehao, returned whole (verified: Sukhmani/Asatpadi/Anand shabads return every pada and the Rehao, with no cross-shabad bleed).
  - *Composite banis* (Gatha, Patti, Dakhni Onkar, Sahaskriti, Salok M9, Thitee) — deliberately **not** merged across comps; each returns its own comp, so the scan can never run away. A ±9-comp window hard-bounds expansion.
- **Validation:** corpus-wide over all 5,380 comps — 1,447 multi-comp units, **0 over-merges, 0 fragmented Vaar Saloks, 0 crashes**; 500+ vaar-salok seeds all include their Pauri; search/FTS/DB untouched (isolated to `/api/random`). Three SME passes (structural analysis, implementation, fresh-eyes QA — verdict SHIP). Footer → 2.0.2.
- Known pre-existing DB-encoding quirk (not a regression): a few `ਸਲੋਕੁ`-typed comps at Ang 141–143 embed a Pauri section, yielding one larger (but theologically coherent) Vaar unit; 0.15% of comps.

## v2.0.1 — 2026-06-12 — Themes page: theological exploration hub (frontend; DB unchanged)
- The Themes view was a flat alphabetical grid of raw DB keys (`akal_kaal`, `ik_onkar`). Rebuilt into a categorized hub:
  - **Human-readable Title Case** — `akal_kaal` → "Akal Kaal", `ik_onkar` → "Ik Onkar" (underscores stripped, each word capitalized).
  - **Six theological sections** with elegant headers + subtitles: The Divine Reality · The Human Condition & Illusions · The Five Vices · The Path & Praxis · Virtues & Divine Attributes · Spiritual States. All 53 corpus concepts are assigned (verified: 0 uncategorized, 0 duplicates), with a "More Themes" safety bucket so a theme can never be dropped.
  - **Polished cards** — whole card clickable (reuses the existing saffron-border + lift hover), flex-column layout that pins an **"Explore N lines →"** count cue to the bottom (N from a new `n_lines` count per concept, added to `/api/meta` via `concept_lines` COUNT). Keyboard (Enter/Space) + focus-visible + `role="heading"` section labels for screen-reader navigation; light-mode contrast fix on the cue.
- Backend change is additive only (one extra aggregated field in `/api/meta`); search tiers, FTS, and the DB are untouched. An SME design/a11y reviewer verified correctness, routing, escaping, and grouping (verdict: SHIP). Footer → 2.0.1.

## v2.0.0 — 2026-06-12 — Structural enrichment + Double-Confirmation checksum (additive, zero-data-loss)
- **The DB now understands structure, not just text.** Three columns added to `lines` via `ALTER TABLE … ADD COLUMN` (additive — no drop, no rebuild): `stanza_index` (running pada number within a shabad), `pada_total` (padas per shabad), `source_category` (Gurus / Bhagats / Bhatts / Other). Derived entirely from data already in the DB (the `markers` Ank field, `author`) — no re-parse, no guessing. `is_rahao` and `comp_type` already existed and were reused as-is (not rebuilt). The API now returns these fields for the UI to use.
- **Double-Confirmation checksum** (`pipeline/enrich_v2.py`): the terminal Ank `॥N॥…` of each shabad is cross-checked against the padas actually indexed. Of 3,688 stanza-groups: **3,159 CLEAN** (pada==count exact), **527 STRUCTURAL** (Vaar/Japji/Thitee/astpadi cumulative regimes where the simple rule doesn't apply by design), **2 ANOMALY** — both manually verified as legitimate ਛੰਤ+salok composites at Ang 81. Net: the pada numbering is fully internally consistent, corroborating the v1.x char-exact reconciliation. A naive "॥4॥ ⇒ 4 stanzas else FATAL" rule was deliberately *not* shipped — it false-alarms on 3 of SGGS's 4 numbering regimes; the auditor is comp_type-aware and classifies instead.
- **Zero-data-loss, search untouched.** FTS5 is external-content over 6 fixed columns, so ADD COLUMN doesn't affect it — verified byte-for-byte: lines 60,658; FTS ਨਾਮੁ 3,293 / `vhgr` 29; fts_shabad 4,703; variants 79,666; translations 58,039 — all identical before/after. Migration built on a `/tmp` copy then copied into `db/` (SQLite can't create/modify on the mounted folder). Search regression 11/11, chaos 175/200 — unchanged. An independent SME reviewer verified zero-loss + correctness (verdict: SHIP).
- Full detail: `Schema_v2_Migration_Report.md`. Footer + DB meta → 2.0.0. (This release changes `db/sggs.sqlite`; `db_sha256` updated in MANIFEST.)

## v1.9.5 — 2026-06-12 — Graceful all-but-one matching + subjoined-h + casual lexicon (search-logic only; DB unchanged)
- **Reported bug — `Tum Karoh Daya Mere Sai` returned the wrong line (Ang 170) instead of Ang 673 (ਤੁਮ੍ਹ ਕਰਹੁ ਦਇਆ ਮੇਰੇ ਸਾਈ) — FIXED.** Root-caused to the strict per-token AND being brittle: (a) the line's word is `tumh` (ਤੁਮ੍ਹ, subjoined ਹ) → fold `dmh`, but the user types `tum` → `dm`; (b) `sai` resolved to a rare canonical `sai`, but the line has `saaee`, so the `sai` group matched nothing and **zeroed the whole AND**, dumping the query into a worse tier.
- **The systematic fix (this is the important one): a graceful all-but-one fallback in `variant_search`.** When the strict AND of every token group returns nothing, the engine now re-ranks candidates by **how many groups they satisfy** and accepts lines matching ≥ N−1 tokens — so one casual/uncovered word can no longer zero out a multi-word query. A line matching every token still wins; the fallback only runs when the strict AND already failed, so exact-match precision is untouched. This is why chaos robustness jumped **164 → 175 / 200**.
- **Subjoined-h twin** in `fold_match_alts`: the index keeps the aspiration (`tumh`→`dmh`, `cheenhe`→`cnh`) that casual typing drops (`tum`→`dm`, `chine`→`cn`); the helper now inserts an `h` after a nasal/l so the short query fold reaches the aspirated index fold. Exact folds only — `hamra dhara har` still returns Ang 366 #1.
- **Casual lexicon**: `sai`/`sain`/`saeen`/`saai` → `saaee`/`saaeen` (Lord/Master), `karoh`/`karo` → `karah`. Casual short forms that previously resolved to the wrong canonical.
- **The honest metric.** The old round-trip harness typed each line's *exact* transliteration back (trivially matches our own index — 99.3%). The harness now also simulates **how users actually type** (drop subjoined-h, `saaee`→`sai`, shorten vowels, casual verb forms). On that realistic test the corpus went from **pass@1 95.8% / pass@3 97.5% → 97.8% / 99.5%**; the exact round-trip stays 99.3% / 99.96% (1 line of 55,277 outside top-3).
- **Validation:** core regression 17/17; chaos **175/200 (88%, +11)**; clean round-trip 99.3% pass@1; casual round-trip 97.8% pass@1 / 99.5% pass@3; two SME subagents (recall + fresh-eyes reviewer, verdict SHIP). Footer `APP_VERSION`→1.9.5. DB byte-identical, not re-committed.

## v1.9.4 — 2026-06-11 — Modern-spelling recall + passage line-bubbling + full-corpus harness (search-logic only; DB unchanged)
- **Reported bug — `kanthe rah gaya ram` returned a buried passage block instead of Ang 1372 (ਕਾਂਠੈ ਰਹਿ ਗਇਓ ਰਾਮੁ) at #1 — FIXED.** Two independent causes, both addressed:
  - *Recall:* `gaya` and `gaio` fold identically, but the variant engine had generated `gaya`→[`gaiaa`,`gaaiaa`,`gaeeaa`] and **never `gaio`**, so the per-token AND failed on the canonical line and the query fell through to the passage tier. Added a **modern spoken-verb lexicon** mapping casual Hindi/Punjabi perfectives to their Gurbani canonical forms: `gaya`→[`gaio`,`gaiaa`], `hua`→[`hoaa`,`hoiaa`], `raha`→[`rahio`,`rahiaa`], `kaha`→[`kahio`,`kahiaa`], `kiya`/`kia`→[`keeaa`,`keeo`], `aaya`, `diya`, `liya`, `bhaya`, `paya`, … (every target verified present in the corpus). The query now resolves at the line-level `variant-match` tier and returns Ang 1372 at #1.
  - *Passage line-bubbling:* when a quote did legitimately hit the passage tier, lines from a matched shabad were returned **chronologically**, so in a long Salok block (one comp_id spanning dozens of lines) the real hit sank below preceding verses (the reported #6). Lines are now ranked so the line carrying the in-order quote (`_seq`), then by fold-hit count, bubbles to the **absolute top**, with context following in reading order. Cross-line couplets (Ang 410) still surface both tuks in order. This is a general fix for every passage query, not just this one.
- **Initial-vowel-confusion twin** (`fold_match_alts`): `roman_norm` keeps the leading vowel and canonical long `oo`/`ee` fold to head `o`/`e`, but users type the short `u`/`i` (`oopar`~`upar`, `ootam`~`utam`). The variant/mixed tiers now add the head-swapped exact fold (`o`↔`u`, `e`↔`i`) as an alternative — exact, never prefix, so precision is preserved (`hamra dhara har` still returns Ang 366 #1, 1142 absent).
- **New full-corpus round-trip harness** (`pipeline/roundtrip_harness.py`): types every line's own transliteration (and an aggressive modern-spelling perturbation) back as a query and checks it returns at #1/top-3, bucketed by comp_type and Ang range. Result: **exact round-trip pass@1 99.4%, pass@3 100%** over the corpus; **aggressive-perturbation pass@1 97.7%, pass@3 98.9%** (up from 96.6%/97.7% before the vowel twin). This is the objective "every line in SGGS resolves when a user types it" metric.
- **Validation:** core regression 15/15; chaos 164/200 (82%, +1 vs v1.9.3, continuing 159→162→163→164); two SME subagents (modern-spelling recall + fresh-eyes pre-commit reviewer, verdict SHIP). Footer `APP_VERSION`→1.9.4. DB byte-identical, not re-committed.

## v1.9.3 — 2026-06-11 — Exact-fold precision + per-line passage scoring (search-logic only; DB unchanged)
- **Reported regression — `hamra dhara har` returned Ang 1142 (`teerath hamaraa har ko naam`) at #1 instead of Ang 366 (`hamaaraa dharhaa har rahiaa samaaee`) — FIXED.** Root cause: the v1.9.2 typo-tail patch left an FTS **prefix wildcard** on fold-skeletons in the line-level tiers (`translit_norm:"<fold>" *`). A 2–3-char skeleton prefix-matches hundreds of unrelated words: `dhara`→`dr` wrongly prefix-matched `teerath`→`drd`, and BM25 floated the shorter line to #1. Fix: **exact folds** (`translit_norm:"<fold>"`) in `variant_search` and `mixed_search`. Verified the true line survives because `dharhaa` folds to exactly `dr`; `teerath`=`drd` no longer matches and is removed entirely. (Ground-truthed against `roman_norm`; an SME audit confirmed all 294 words folding to `dr` are covered by `canon_tokens`/`variants`, so recall is carried by curated layers, not a blunt wildcard.)
- **Passage tier upgraded to per-line span scoring (a genuine correctness gain, surfaced while recovering the 2 chaos queries the precision fix cost).** Span is now measured **within each line** (a quote normally sits inside one line), falling back to whole-shabad scoring only for true cross-line couplets (Ang 410). This stops one incidental short-fold hit elsewhere in a long shabad from inflating the span and sinking the real line. LIMIT 40→60 so a true line in a long shabad isn't truncated out of the candidate window. Recovers `jaisee aag udar mah…` (Ang 921, was span 3495/rank #4) and `kah naanak jau piyar seegaaree` (Ang 372, was bm25 rank #58); couplet/jasodh unchanged.
- **Two most-searched seeker terms fixed** (pre-existing fold collisions found by the precision audit): `darshan` (folds to `drsn` = *trisanaa*, thirst — the opposite meaning) now routes to `darasan`; `sewa`/`seva` (fold `sv`, dominated by *sabh*) route to `sevaa`. Pure SEEKER_LEXICON additions, no DB change.
- **Validation: core regression 22/22; chaos 163/200 (82%, +1 vs v1.9.2)** — net improvement, zero regressions. Two SME subagents (precision auditor + recall/QA) plus a fresh-eyes pre-commit reviewer (verdict: SHIP, no blockers). UI footer now reflects the running build: `APP_VERSION`→1.9.3, `APP_BUILT`→2026-06-11, surfaced via `/api/meta` (DB `db_version` preserved separately; DB byte-identical).

## v1.9.2 — 2026-06-11 — Passage tier: span-ranked, regression-fixed (search-logic only; DB unchanged)
- **Reported regression — `kahat ma jasodh jise dahi bhaat kahe` must return Ang 1402 (Bhatt Gayand) at #1 — FIXED.** Root cause: the query word `jise` folds to `js`, but the canonical line has `jisahi` → `jsh`; exact-fold AND in the token waterfall broke, and the passage tier then ANDed scattered tokens across junk shabads. Fix: prefix-fold alternatives (`translit_norm: "fn" *`) in the token waterfall and `mixed_search`, so a one-character typo tail still resolves at the **line level** — the query now returns Ang 1402 at #1 via `variant-match`, never reaching the passage tier.
- **Passage tier hardened with a true relevance signal.** Two bugs found and fixed while validating the above against the full regression + 200-query chaos suite:
  - *Candidate-window bug:* prefixing 2–3-char fold skeletons (`jvd`/`mr`/`dr`) in the shabad-level MATCH matched 176 shabads and pushed the true couplet (Ang 410) from bm25 rank #20 to #42 — outside the window. → passage MATCH uses **exact folds** (the discriminating filter); typo-tail queries already resolve earlier at the waterfall tier.
  - *Ranking bug:* the old density score counted 1-char folds (`j`/`h`/`s`), rewarding long shabads for incidental hits and sinking the short true couplet. → rerank by the **span of the tightest in-order match** (non-greedy): a genuine quote keeps its words contiguous (Ang 410 spans ~19 chars; coincidental scatters span hundreds). Span cleanly ranks the true couplet #1.
- The prefix-aware in-order **seq-gate** stays (passage abstains — returns nothing — rather than emit junk when no in-order match exists).
- **Validation: core regression 17/17; chaos 162/200 (81%, +3 vs v1.9.1)** — the span metric is strictly better than the old density hack (acoustic_dyslexic 9→12). Zero regressions. Release stamp moved to a code constant (`APP_VERSION`) so a search-only patch needs no 86 MB DB re-commit; `db_sha256` is byte-identical to v1.9.x.

## v1.9.1 — 2026-06-11 — Chaos-tested (10-agent red team + auto-fix loop)
- 200 adversarial queries across 10 extreme behaviors (voice dictation, honorific hallucination, bilingual blending, keyboard smashing…): **36% → 80% pass** in 3 fix rounds, 13/13 core regression. Full report: `QA_Resolution_Report.md`; attack sets + per-query results: `validation/chaos/`.
- Patches: mixed-script per-token search; early honorific-drop retry; English-suffix stripping; t/d + p/v voicing fold (column re-migration); `norm_blob` + skeleton-blob desperate tier; synonym lexicon (rabb, dard, dil…); passage tier re-ranking by in-order fold sequence + prefix density (fixes BM25 mush from voicing folds); tier order passage>fold-full.
- Honest known limits documented: English-homophone dictation (3/20), r/l-n/m acoustic swaps (rejected as precision-destroying), >40%-corrupted smashes.

## v1.9.0 — 2026-06-11 — Generalized Phonetic Matrix
- **Root cause of `jeevat jo mara ha duttar so tara ha` → 0: the quote is a COUPLET spanning two ॥-lines (Ang 410)** — no per-line AND could ever match it. New **passage tier**: shabad-level FTS (4,703 shabads) catches quotes crossing line boundaries and returns the relevant lines of the top shabads. Both tuks now surface together.
- **Generalized rules** R17 (terminal ai→a: marai→mara) and R18 (nasal-anchor strip: haan→haa→ha), +9k variants → **79,666 total**; 2-char veto exemption for refrain particles.
- **Token waterfall v3**: every query token gets a full OR-group — variants ∪ canonical (new `canon_tokens` table, all 24,676 corpus tokens — fixes words that had no variants losing their exact alternative) ∪ lexicon phrases (satnam→"sat naam") ∪ long-vowel twin (ki↔kee) ∪ nasal-trim (main→mai) ∪ phonetic fold — so no single token can poison a phrase. Weak (1-char-fold) tokens are skipped, killing junk-query false positives.
- **Trigram FTS index** built (SQLite 3.37, per spec mandate); 300-char input guard (400); battery: 2 fresh SME agents, 26 GOOD/8 WEAK/0 BAD → all 8 WEAKs fixed same-session; final suite 19/20 (1 = correct ਸ੍ਵਾਮੀ-spelling result), p95 ~40ms.

## v1.8.0 — 2026-06-11 — Full-corpus enrichment (the bulletproof release)
- **Root cause of `nij bhakti sheelbanti naar` → 0 results: FIXED deterministically** before any LLM call — R16 ਬ/ਵ swap (+10,238 variants), k↔g Sanskrit voicing in the fold (bhakti≡bhagatee), punctuation/danda sanitation (`naar.` ≡ `naari ॥`), terminal-vowel retry, and a HYBRID multi-token AND (per-token: variants→translit, else fold→translit_norm) so one stubborn token can't kill a query.
- **Full-corpus LLM sweep — 100% of the 21,701-word vocabulary** via the resumable block orchestrator (`pipeline/enrich_orchestrator.py`, 29 blocks × 750, prepare/status/merge, idempotent): 29 Worker agents proposed ~2,400 loanword/deep-typo variants; the deterministic Supervisor purged duplicates/English/canonical with full audit (`enrichment/qa_log.jsonl`); **1,059 novel LLM variants merged → 70,604 total** (rule 69,455 · llm 1,059 · typo 90).
- shakti/kripa/darshan/maya/yogi/narayan/vidya/jagannath/sandhya/lila… all resolve; 19/20 battery (1 = richer-than-expected lexicon output), zero regressions.

## v1.7.1 — 2026-06-11 — LLM typo-enrichment pass (Worker→Supervisor)
- Sam's Worker/Supervisor agent pipeline executed for the one class rules can't derive: **common_typo** on the top-500 words. Worker proposed 344; Supervisor purged 245 with full audit trail (`validation/variant_qa_log.jsonl`: 227 duplicate — evidence the rule engine already covers them — 11 canonical, 4+1 English, 2 implausible); **99 approved, 90 loaded** (rebuild-safe input `pipeline/variants_typo.jsonl`, rtype='typo').
- swami→ਸੁਆਮੀ, nanakji→ਨਾਨਕ, gurbani→ਗੁਰਬਾਣੀ now resolve; compounds added to the lexicon (satnam→ਸਤਿ ਨਾਮੁ, onkar→ਓਅੰਕਾਰ).
- Docs reconciled: variant rules spec amended to BFS depth 3 (implementation reality; wahiguru needs 3 composed rules).

## v1.7.0 — 2026-06-11 — Phonetic Variant Engine
- **Precomputed romanization-variant index** (Sam's Worker/Supervisor design, productionized): 59,227 variants for 29,241 words from a 15-rule weighted engine (BFS depth 3), built deterministically in 0.7s. LLM agents repositioned to rule-design + adversarial review (2 SME agents; 6 blocking changes applied).
- **Lowercase-vocabulary English veto**: real-English collisions purged (372) while reverentially-capitalized Gurbani loans (Kirtan, Amrit, Naam) stay searchable; canonical-translit collisions purged (6,232).
- New `variant-match` query tier (exact → lexicon → variants → English → fold → theme); single-FTS-expression AND with ≤3 fan-out per token. wahiguru/kirtan/hukum/kartaa/nirbhau/darsan/prabhu all resolve; 22/22 battery, 0 regressions.
- Design doc: `03_Phonetic-Variant-Engine.md`; specs in `validation/`.

## v1.6.1 — 2026-06-11 — seeker-grade search (SME-validated)
- **Any natural word now resolves professionally.** SME battery of 73 seeker queries found 18 failures (yashoda→nothing, mercy→ਮੋਰਚਾ "rust", krishna→ਕਿਰਸਾਣੁ "farmer"…); all 18 fixed, zero regressions (26-check suite).
- **Phonetic-fold v2** on the Roman tier, both index and query: y/j (yashoda≡jasodaa), sh/s, aspirate digraphs (kh gh ch jh th dh bh ph rh), z/j, glide-y (gyan≡giaan), w/v.
- **English-translation search tier** (`fts_en` over all 58,039 SSK lines) + explicit "English" mode — meaning-search like *compassion mercy* now works.
- **Curated seeker lexicon** (36 entries): common English/Hindi words route to corpus terms or themes (mercy→ਦਇਆ/ਕਿਰਪਾ, death→ਕਾਲ, ego→theme:haumai, farid→ਫਰੀਦ, sita→ਸੀਤਾ, dhru→ਧ੍ਰੂ…). Tier order: exact → lexicon → English → fold → theme (fold is last resort, killing its false positives).

## v1.6.0 — 2026-06-11 — FULL English layer
- **Complete English translation layer: 58,039 lines (95.7% of the corpus — effectively every translatable line, headers included)** from the ShabadOS open database (release 4.8.7, `database.sqlite`, gitignored), Dr. Sant Singh Khalsa's translation. Replaces the partial v1.5.0 API ingest; Anand Sahib and Sukhmani gaps fully closed (918: 36/36, 920: 35/35, 296: 49/51).
- New `pipeline/shabados_ingest.py`: AnmolLipi-ASCII → Unicode converter (vowel composition, vishraam stripping, nukta folding, sihari reordering) validated at **97.26% character-exact** against our corpus — doubling as a second-source cross-verification of our extraction. Alignment: 96.9% exact/skeleton, 1,318 fuzzy, only 102 unmatched (their two-tuks-per-line liturgy variants).
- Fidelity gate: 200 random stored translations byte-equal to source — 0 mismatches.

## v1.5.0 — 2026-06-10 (overnight build)
- **English translation layer (first external source)**: 2,587 lines of Dr. Sant Singh Khalsa's English, ingested via BaniDB/GurbaniNow APIs (personal use, attributed) by a 10-agent fleet. Coverage: Japji Sahib + So Dar/So Purakh/Sohila (Angs 1-13) complete; Sukhmani Sahib (262-296) ~90%; Anand Sahib (917-922) partial (API truncation; re-pass listed). Stored in a separate `translations` table with per-line match-quality — never mixed with scripture; shown labeled "EN ·" in Reader, shabad panel, and search cards. Alignment QA: 12/12 correct, fidelity vs source 5/5 character-exact, 99% exact-match alignment (30 edition-variant lines documented).
- **/api/health** — one-call self-test (line counts, Angs, FTS, Mool Mantar, ੴ count, verify engine, translation count).
- **Search-term highlighting** in result cards; loading states; footer attribution for the EN source.
- `sources` table begins the multi-source registry (source, attribution, license, ingest date).

## v1.4.0 — 2026-06-10
- **Layer-3 runtime verification**: `/api/verify?q=…&ang=…` + "Verify quote" search mode. Cascade exact→normalized→skeleton→roman-norm→fuzzy; verdicts VERIFIED_EXACT / VERIFIED / PROBABLE / AMBIGUOUS / NOT_FOUND with Ang cross-check and confidence. 7/7 adversarial tests, <14 ms.
- **BM25 relevance ranking** on all search modes (FTS5 weighted columns; fallback to id-order on ancient SQLite).
- **Related-theme hints**: Gurmukhi searches surface matching themes from the 53-concept index (measured +73%…+1,003% recall vs single-term).
- Governance: `MANIFEST.json` (sha-256 of corpus and DB), this changelog; Answer-Protocol now requires machine verification of quotes.
- `02_Sovereign-Architecture-Assessment.md`: truth assessment of the 5-layer sovereign architecture + rights-checked corpus-expansion menu.

## v1.3.0 — 2026-06-10
- Per-Bhatt Swaiyye attribution (603 lines, signature-verified). Vaar pauris carry the Vaar's author (206 fixed; ordinal ਮਹਲੇ ਪਹਿਲੇ titles parsed). Double-click launcher; version stamp.

## v1.2.x — 2026-06-10
- Full audit round: char-for-char source reconciliation (1,643,385 chars exact); ॥ ਜਪੁ ॥ enclosing dandas; orphan marker merge; split-vowel re-attachment; Sahaskriti repairs; invocation metadata adoption; Satta & Balwand + Bhatts authorship; server hardening (400/HEAD/favicon/conn-reset); frontend hardening (delegation, toasts, race guard, a11y).

## v1.1.x — 2026-06-10
- Raag-opening pages restored (480 ੴ invocations split into proper headers; ੴ count = 568 exact). True raag spans (majority-contiguous; ਗੂਜਰੀ 489–526). Reader redesign (shabad grouping, sticky toolbar, translit toggle, font size, keyboard, dark mode). Spelling-tolerant Roman search (waheguru → ਵਾਹਿਗੁਰੂ).

## v1.0.0 — 2026-06-10
- Initial build: 1,430 Angs extracted with proven visual→logical corrections; SQLite FTS5 KB; 53-theme concept index; zero-dependency local web app; golden suite + canonical validation + adversarial red-team.
