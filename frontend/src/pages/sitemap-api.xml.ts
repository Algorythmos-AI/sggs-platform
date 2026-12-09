// sitemap-api.xml.ts — /sitemap-api.xml: the pages about the free Hukamnama API (routes.ts
// apiRoutes), in every language they are published in. Every URL here is also in /sitemap.xml; this
// file exists so Search Console can report on the API pages by themselves. robots.txt names it only
// once the Hukamnama is launched (before that the list is empty and the Developers page is noindex).
// It lists pages, never API endpoints: JSON responses are not documents for a search index.
import type { APIRoute } from "astro";
import { apiRoutes } from "../routes";
import { urlset, xmlResponse } from "../sitemap";

export const GET: APIRoute = () => xmlResponse(urlset(apiRoutes));
