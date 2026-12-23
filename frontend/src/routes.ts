// routes.ts — the manifest of public marketing + Knowledge Base routes.
//
// Single source of truth for the sitemap (src/pages/sitemap.xml.ts) and for <Seo>'s default OG
// image (og slug → /og/v2/<slug>.png). It must list EXACTLY the pages that build to HTML under
// webapp/static (the SitemapInvariants gate compares the sitemap's <loc> set to the built HTML
// route set), so keep it in step when a page is added or removed under src/pages/*.astro.
//
// Marketing pages are listed once, unprefixed ("/features"), and expand to one route per enabled
// language ("/en/features", …; the home page is "/en"). Knowledge Base pages are not localized.
// The bare "/" is a noindex language chooser (pages/index.astro), so it is not a route here.
//
// `lastmod` is a FIXED ISO date (never Date.now()) so the built sitemap is byte-deterministic
// across builds — bump it deliberately when a route's content meaningfully changes.
import { ENABLED_LOCALES, type Locale } from "./i18n/locales";
import { isLocalizedPath, stripLocale } from "./i18n/paths";
import { articleLocales } from "./i18n/content";
import { DEVELOPERS_PATH, HUKAMNAMA_LIVE } from "./hukamnama";

export type ChangeFreq =
  | "always" | "hourly" | "daily" | "weekly" | "monthly" | "yearly" | "never";

export interface Route {
  path: string;        // root-relative, no trailing slash (except "/")
  lastmod: string;     // YYYY-MM-DD
  changefreq: ChangeFreq;
  priority: number;    // 0.0–1.0
  og: string;          // OG card slug → /og/v2/<og>.png (copy in share.ts)
}

const LASTMOD = "2026-09-23";

// Learn article slugs (src/content/learn/<slug>.mdx), newest-first for the index + teaser order.
// Kept here so the sitemap, the OG cards and the /learn index share one ordered list. Must list
// exactly the non-draft articles — the SitemapInvariants gate compares this to the built HTML.
export const LEARN_SLUGS: string[] = [
  "what-is-a-hukamnama",
  "how-to-read-nitnem",
  "the-31-raags-and-the-watches-of-the-day",
  "what-is-an-ang",
  "how-gurbani-soul-verifies-scripture",
  "how-the-daily-hukamnama-is-verified",
  "hukamnama-corrections-log",
  "search-by-first-letters",
  "offline-and-private-by-design",
  "widgets-and-live-activity",
];

const learnRoutes: Route[] = [
  { path: "/learn", lastmod: LASTMOD, changefreq: "weekly", priority: 0.7, og: "learn" },
  ...LEARN_SLUGS.map((slug): Route => ({
    path: `/learn/${slug}`,
    lastmod: LASTMOD,
    changefreq: "monthly",
    priority: 0.5,
    og: `learn-${slug}`,
  })),
];

const pageRoutes: Route[] = [
  { path: "/",             lastmod: "2026-12-06", changefreq: "weekly",  priority: 1.0, og: "home" },
  { path: "/features",     lastmod: LASTMOD, changefreq: "weekly",  priority: 0.8, og: "features" },
  { path: "/watch",        lastmod: LASTMOD, changefreq: "weekly",  priority: 0.7, og: "watch" },
  { path: "/library",      lastmod: LASTMOD, changefreq: "weekly",  priority: 0.8, og: "library" },
  { path: "/search",       lastmod: LASTMOD, changefreq: "weekly",  priority: 0.9, og: "search" },
  { path: "/reader",       lastmod: LASTMOD, changefreq: "weekly",  priority: 0.8, og: "reader" },
  { path: "/nitnem",       lastmod: LASTMOD, changefreq: "weekly",  priority: 0.7, og: "nitnem" },
  { path: "/browse",       lastmod: LASTMOD, changefreq: "monthly", priority: 0.6, og: "browse" },
  { path: "/themes",       lastmod: LASTMOD, changefreq: "monthly", priority: 0.6, og: "themes" },
  { path: "/lineage",      lastmod: LASTMOD, changefreq: "monthly", priority: 0.6, og: "lineage" },
  { path: "/trail",        lastmod: LASTMOD, changefreq: "monthly", priority: 0.5, og: "trail" },
  { path: "/analytics",    lastmod: LASTMOD, changefreq: "monthly", priority: 0.6, og: "analytics" },
  { path: "/constellation",lastmod: LASTMOD, changefreq: "monthly", priority: 0.5, og: "constellation" },
  { path: "/raag-clock",   lastmod: LASTMOD, changefreq: "monthly", priority: 0.6, og: "raag-clock" },
  { path: "/divergence",   lastmod: LASTMOD, changefreq: "monthly", priority: 0.4, og: "divergence" },
  { path: "/privacy",      lastmod: "2026-12-24", changefreq: "yearly",  priority: 0.4, og: "privacy" },
  { path: "/support",      lastmod: "2026-12-24", changefreq: "yearly",  priority: 0.5, og: "support" },
  { path: "/contribute",   lastmod: "2026-12-06", changefreq: "yearly",  priority: 0.4, og: "contribute" },
  { path: DEVELOPERS_PATH, lastmod: "2026-12-09", changefreq: "monthly", priority: 0.5, og: "developers" },
  ...learnRoutes,
];

// "/features" + "en" → "/en/features"; "/" + "en" → "/en".
const inLocale = (path: string, l: Locale) => (path === "/" ? `/${l}` : `/${l}${path}`);

// A Learn article exists only in the languages it is published in (i18n/content.ts).
const langsOf = (path: string): Locale[] => {
  const article = path.match(/^\/learn\/([^/]+)$/)?.[1];
  return article ? articleLocales(article) : ENABLED_LOCALES;
};

// The Developers page is built before the Hukamnama is launched, noindex (hukamnama.ts): it joins
// the sitemap on launch day. Its share card is built either way (ogSlugs reads pageRoutes).
const listed = (r: Route) => r.path !== DEVELOPERS_PATH || HUKAMNAMA_LIVE;

export const routes: Route[] = pageRoutes.filter(listed).flatMap((r) =>
  isLocalizedPath(r.path) ? langsOf(r.path).map((l) => ({ ...r, path: inLocale(r.path, l) })) : [r]);

// The set of distinct OG card slugs the site needs (drives og/v2/[slug].png getStaticPaths).
export const ogSlugs = (): string[] => [...new Set(["knowledge-base", ...pageRoutes.map((r) => r.og)])];

// Normalise a URL pathname to a manifest path ("" or "/x/" → "/" or "/x").
export const normPath = (p: string): string => {
  const s = (p || "/").replace(/\/+$/, "");
  return s === "" ? "/" : s;
};

// OG slug for a given path, in any language (default "knowledge-base" when the path is not in the
// manifest). Every language shares the page's card.
export const ogForPath = (p: string): string => {
  const n = normPath(stripLocale(p));
  return pageRoutes.find((r) => r.path === n)?.og ?? "knowledge-base";
};

// The share-card URL for an OG slug. "v2" is the cache key link-preview services fetch by.
export const ogImagePath = (slug: string): string => `/og/v2/${slug}.png`;

// The pages for people who build with the free Hukamnama API: the Developers page and the Learn
// article that explains the hash it serves. /sitemap-api.xml lists them (a subset of /sitemap.xml,
// so Search Console can report on them on their own). Empty until the Hukamnama is launched,
// because the Developers page is noindex until then.
export const API_PAGE_PATHS: string[] = [DEVELOPERS_PATH, "/learn/how-the-daily-hukamnama-is-verified"];
export const apiRoutes: Route[] = HUKAMNAMA_LIVE
  ? routes.filter((r) => API_PAGE_PATHS.some((p) => r.path.endsWith(p)))
  : [];
