# Licensing & Attribution Notice

**This repository is intended to remain PRIVATE.**

## The scripture (Gurmukhi corpus)
Sri Guru Granth Sahib Ji is sacred scripture. The Gurmukhi text served here (built in [`sggs-data`](https://github.com/Algorythmos-AI/sggs-data), pinned by `dataset.lock.json`) was extracted, with documented deterministic corrections only, from a freely-circulated Unicode Gurmukhi edition ("Siri Guru Granth Sahib in Gurmukhi, with Index", 1,483 pp) supplied by the repository owner. The source PDF itself is not included. The text is treated with reverence: verbatim, always cited by Ang, never paraphrased. Handle accordingly.

## English translation layer
`translations` table: **English translation by Dr. Sant Singh Khalsa.** Full layer (58,039 lines) sourced from the **ShabadOS open database** (github.com/shabados/database, release 4.8.7 — the 151MB `database.sqlite` is gitignored, re-download to rebuild); earlier partial layer via the **BaniDB/GurbaniNow** public APIs. Translation used with attribution for personal, local, non-commercial study. **Do not redistribute publicly or commercially.** ShabadOS's own licensing page (release 4.8.7) states that supporting text such as translations is "subject to their respective source copyrights" — the rights holder's written licence is the only route to distributing this layer (gate G4). If this repository is ever made public, remove `pipeline/translations/`, the `translations` table from `db/sggs.sqlite`, and this layer's UI display first.

**Status (2026-09-24):** the translation source files are not in this repository. They live in the private `Algorythmos-AI/sggs-source` repository (release `translations-en-v1`) and are restored for a rebuild in `Algorythmos-AI/sggs-data` (its `scripts/data/fetch_translations.sh`, verified against `pipeline/translations.SHA256SUMS`). Earlier commits in this repository's history still contain them, and the served database still carries the `translations` table; both are addressed before this repository is published (see the licence gate G4).

### The daily Hukamnama (owner's decision, 2026-11-11)
The owner has decided that the daily Hukamnama on gurbanisoul.com (its pages, the public Hukamnama API, the feeds and the daily email) **may** show this translation as a separate, labelled layer ("English translation: Dr. Sant Singh Khalsa"), behind one switch, `HUKAMNAMA_MEANING`, on the Hukamnama service. **No written licence is held for this, and none of the statements above is changed by it:** it is shown on the owner's judgment that the rights holders want Gurbani and its meaning spread. If a rights holder objects, the switch is turned off and the layer leaves every page, feed and API answer the same day. The switch is off by default and is off everywhere as of 2026-11-12. The decision covers the daily Hukamnama only, never the app, the whole translation or any bulk form. Recorded in `docs/adr/0015-hukamnama-meaning-layer.md`.

### The daily Hukamnama's recording (owner's decision, 2026-12-24)
The owner has decided that SGPC's audio recording of the daily Hukamnama **may** be copied to our own storage and played from there, credited "Recording: SGPC, Sri Amritsar", behind one switch, `HUKAMNAMA_AUDIO`, on the Hukamnama service. **No written licence is held for this:** it is done on the owner's judgment that SGPC does not mind the audio being downloaded and wants Gurbani spread. The rights in the recordings stay with their holders. If one objects, the switch is turned off and every copy is deleted the same day. The switch is off by default and is off everywhere as of 2026-12-24. The decision covers the daily Hukamnama recording only, never the katha or any other SGPC audio. No recording is in this repository. Recorded in `docs/adr/0016-hukamnama-audio.md`.

### iOS app distribution (TestFlight / App Store)
The app lives in `Algorythmos-AI/gurbani-soul-ios`. TestFlight and App Store builds are *distribution*. The bundled iOS database (`personal` profile) embeds this translation layer, so that repository's `pipeline/check_release_license.sh` blocks such a build **until** a written distribution licence is recorded in its `ios/Resources/TRANSLATION-LICENSE.md` (fields filled in and `LICENSED: true`). Without that, it ships the Gurmukhi-only `public` profile. Its CI checks both directions.

## Code
The web app and API code (everything in `webapp/`, `frontend/` and `tools/` except data files) was built for the repository owner; treat as private unless separately licensed.

## Attribution line shown in the app
“English translation by Dr. Sant Singh Khalsa (sourced via BaniDB).”

## Nitnem bani layer (v1.2.0)

`banis` / `bani_lines` / `extra_lines` tables (built in sggs-data by `pipeline/banis/`, migration 002):

- **Bani membership** (which lines make up Japji Sahib, Rehras Sahib, Sukhmani Sahib, …
  and in what order) comes from the **ShabadOS open database** (github.com/shabados/database,
  release 4.8.7, `banis` + `bani_lines`). Every Sri Guru Granth Sahib Ji line is resolved to
  this project's own verbatim `lines.id` and rendered from **our** reconciled corpus; the
  ShabadOS text is used only as a match key, never displayed.
- **Non-SGGS text** — Sri Dasam Granth banis (Jaap Sahib, Tav-Prasad Savaiye, Benti Chaupai,
  Shabad Hazare Patshahi 10, the Dasam portions of Rehras Sahib) and Ardaas — is converted
  from the same ShabadOS dataset into `extra_lines`, **unfolded** (nukta, addak and udaat kept)
  and labelled by source. It is a separate layer: never mixed into `lines`, never indexed by
  FTS, never cited as an Ang, and it carries **no English translation**. It is **not** covered
  by the character-for-character reconcile proof; it ships in a public build only after the
  scholar review recorded in `ios/Resources/NITNEM-REVIEW.md` of the app repository (`REVIEWED: true`).
- **Licence — as published at ShabadOS tag `4.8.7`, the release used** (read 2026-09-26 from
  `github.com/shabados/database` at that tag: `docs/licensing.md` and the README's "License" and
  "Gurbani and Panthic Compositions" sections):
  - *Gurbani* in the `data` folder and generated under `build`, "including the `gurmukhi` JSON and
    SQLite fields", is marked with the **Creative Commons Public Domain Mark 1.0**; the README adds
    that "derogatory treatments (including adding to, deleting from, altering of, or adapting) the
    words" are forbidden. This covers the Sri Dasam Granth and Ardaas text of the Nitnem layer, which
    is rendered verbatim and never edited.
  - "Supporting text … are subject to their respective source copyrights, some by other authors" —
    this includes translations such as the English layer above: ShabadOS grants no licence for it.
  - "Translations, transliterations, notes, compilations, or other items which are not Gurbani and
    which are created or uniquely organized by the Shabad OS team" are **CC BY-SA 4.0**. Whether the
    bani membership and order used here (a traditional composition per the SGPC Sikh Rehat Maryada)
    counts as such a compilation is an open item for the licence review (gate G4 / H3): if it does,
    the attribution below also needs the CC BY-SA 4.0 link and the derived bani tables stay
    share-alike.
  - Code outside `data`/`build` was GPL v3 at that tag (not used here). The project moved to MIT on
    2025-01-14; that change does not apply to release 4.8.7.

  Provenance is recorded in `banis.source_label` and here. The Ardaas wording follows the SGPC Sikh
  Rehat Maryada.
- Required in-app attribution: "Bani ordering and Sri Dasam Granth / Ardaas text via the
  ShabadOS open database. Sri Guru Granth Sahib Ji text is this project's own verified corpus."

## Bundled in the iOS app (public build; paths in `Algorythmos-AI/gurbani-soul-ios`)

- **Sant Lipi** (Gurmukhi typeface) — © Shabad OS, SIL Open Font License 1.1; shipped as
  `ios/App/Resources/OFL.txt`.
- **Source Serif 4** (headings) — © Adobe, SIL Open Font License 1.1; shipped as
  `ios/App/Resources/OFL-SourceSerif4.txt`.
- **SQLite** — public domain (vendored amalgamation; provenance in
  `ios/Packages/GurbaniSearchKit/Sources/CSQLite/PROVENANCE.md`).
- **Bani ordering and Sri Dasam Granth / Ardaas text** — via the ShabadOS open database
  (release 4.8.7). Scholar review recorded in `ios/Resources/NITNEM-REVIEW.md`.

## Website imagery (gurbanisoul.com landing)

**Artwork.** The landing hero (`frontend/src/assets/landing/harmandir-sahib-sunset.jpg`) is an
original artistic rendering of Sri Harmandir Sahib at sunset, made for Gurbani Soul by
**Algorythmos** (no stock photography; no saroop in frame).

Photographs of Sri Harmandir Sahib on the Gurbani Soul landing page
(`frontend/src/assets/landing/`) are used under the
[Unsplash License](https://unsplash.com/license) — commercial use and modification permitted, no
permission required; attribution appreciated. We credit anyway, in the landing footer and here:

- **Salil** — https://unsplash.com/@salilkoli (Sri Harmandir Sahib at night)
- **UnKknown Traveller** — https://unsplash.com/@kushlav (by day)
- **Aryan Nikhil** — https://unsplash.com/@aryannikhil (reflected in the sarovar)
- **Ravindra Sharma** — https://unsplash.com/@ravindrasharma (golden at night)
- **Reubx** — https://unsplash.com/@reubx (across the sarovar)

Selection is limited to respectful devotional imagery (no saroop being handled, no identifiable
faces). Add a credit here and in the footer whenever a photo is added — see
`docs/website/README.md` → "Image policy".
