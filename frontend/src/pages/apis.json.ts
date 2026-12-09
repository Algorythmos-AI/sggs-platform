// apis.json.ts — /apis.json: the site's APIs.json index (https://apisjson.org, version 0.23), the file
// API directories such as APIs.io read to list an API from what its provider states, rather than
// from what a crawler guesses.
//
// Facts only, each already published on the site, and only public URLs on gurbanisoul.com and its
// subdomains: never a staging host, a platform origin (onrender.com, vercel.app), an owner route or
// the Knowledge Base's own /api (an internal interface, not a public API). No scripture, no claim the
// pages do not make, and no person's name: the maintainer is the support address. A gate in
// webapp/tests/test_repo_gates.py holds all of this. The Hukamnama API is listed only once it is
// launched in production (src/hukamnama.ts HUKAMNAMA_LIVE), as llms.txt does.
import type { APIRoute } from "astro";
import { SITE_URL, SUPPORT_EMAIL } from "../site";
import { DEVELOPERS_PATH, HUKAMNAMA_API, HUKAMNAMA_LIVE, TERMS_ANCHOR } from "../hukamnama";

// Change MODIFIED by hand when what this file says changes (the build must stay reproducible).
const CREATED = "2026-12-09";
const MODIFIED = "2026-12-09";
const DOCS = "https://docs.gurbanisoul.com";

const developers = `${SITE_URL}/en${DEVELOPERS_PATH}`;
const terms = `${developers}#${TERMS_ANCHOR}`;

const hukamnama = {
  aid: "gurbanisoul.com:hukamnama",
  name: "Hukamnama · Sri Harmandir Sahib",
  description:
    "The daily Hukamnama from Sri Harmandir Sahib, Amritsar, as JSON. Each day is located by Ang from the Hukamnama SGPC " +
    "publishes; every line is read from the verbatim Sri Guru Granth Sahib Ji corpus and checked against its SHA-256 " +
    "before it is served. Free, read-only, with no key and no account. Gurbani Soul is not affiliated with SGPC.",
  humanURL: developers,
  baseURL: HUKAMNAMA_API,
  version: "1",
  tags: ["Sikhism", "Gurbani", "Hukamnama", "Religion", "Free", "Read-only"],
  properties: [
    { type: "OpenAPI", url: `${SITE_URL}/openapi/hukamnama.json`, mediaType: "application/json" },
    { type: "Documentation", url: developers },
    { type: "GettingStarted", url: `${developers}#quick-start` },
    { type: "Documentation", name: "Reference", url: `${DOCS}/api/hukamnama/reference/` },
    { type: "ChangeLog", url: `${DOCS}/api/changelog/` },
    { type: "TermsOfService", url: terms },
    { type: "License", name: "Gurbani Soul API terms of use", url: terms },
    { type: "PrivacyPolicy", url: `${SITE_URL}/en/privacy` },
    { type: "Support", url: `mailto:${SUPPORT_EMAIL}` },
  ],
};

export const GET: APIRoute = () => {
  const doc = {
    aid: "gurbanisoul.com",
    name: "Gurbani Soul",
    description:
      "Sri Guru Granth Sahib Ji in verbatim Gurmukhi, cited by Ang: an app for iPhone and iPad, a Knowledge Base on the " +
      "web, and a free public API for the daily Hukamnama from Sri Harmandir Sahib.",
    image: `${SITE_URL}/favicon.svg`,
    url: `${SITE_URL}/apis.json`,
    created: CREATED,
    modified: MODIFIED,
    specificationVersion: "0.23",
    type: "Index",
    tags: ["Sikhism", "Gurbani", "Sri Guru Granth Sahib Ji"],
    apis: HUKAMNAMA_LIVE ? [hukamnama] : [],
    common: [
      { type: "LlmsText", url: `${SITE_URL}/llms.txt` },
      { type: "PrivacyPolicy", url: `${SITE_URL}/en/privacy` },
    ],
    maintainers: [{ FN: "Gurbani Soul support", email: SUPPORT_EMAIL, url: `${SITE_URL}/en/support` }],
  };
  return new Response(JSON.stringify(doc, null, 2) + "\n", {
    headers: { "Content-Type": "application/json; charset=utf-8" },
  });
};
