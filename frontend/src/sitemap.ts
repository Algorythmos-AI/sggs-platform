// sitemap.ts — the <urlset> body shared by /sitemap.xml and /sitemap-api.xml.
//
// Deterministic (routes.ts uses a fixed lastmod). Each marketing URL lists its language versions
// and x-default, the same set its page's <head> carries (i18n/content.ts alternates()).
import { SITE_URL } from "./site";
import type { Route } from "./routes";
import { alternates } from "./i18n/content";

const loc = (path: string) => new URL(path, SITE_URL).href;

export function urlset(routes: Route[]): string {
  const urls = routes
    .map((r) => {
      const href = loc(r.path);
      return [
        "  <url>",
        `    <loc>${href}</loc>`,
        `    <lastmod>${r.lastmod}</lastmod>`,
        `    <changefreq>${r.changefreq}</changefreq>`,
        `    <priority>${r.priority.toFixed(1)}</priority>`,
        // Marketing pages list every language version and x-default (the bare root, which picks a
        // language); the Knowledge Base is English-only and names itself.
        ...(alternates(r.path).length
          ? alternates(r.path).map((a) => `    <xhtml:link rel="alternate" hreflang="${a.hreflang}" href="${loc(a.href)}"/>`)
          : [`    <xhtml:link rel="alternate" hreflang="en" href="${href}"/>`]),
        "  </url>",
      ].join("\n");
    })
    .join("\n");

  return (
    '<?xml version="1.0" encoding="UTF-8"?>\n' +
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" ' +
    'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' +
    (urls ? urls + "\n" : "") +
    "</urlset>\n"
  );
}

export const xmlResponse = (body: string) =>
  new Response(body, { headers: { "Content-Type": "application/xml; charset=utf-8" } });
