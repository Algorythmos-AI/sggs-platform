// sitemap.xml.ts — static endpoint emitting /sitemap.xml over the routes manifest (src/sitemap.ts).
//
// robots.txt points at /sitemap.xml. (frontend/public/sitemap.xml was removed: Astro forbids a
// public file colliding with a page route.)
import type { APIRoute } from "astro";
import { routes } from "../routes";
import { urlset, xmlResponse } from "../sitemap";

export const GET: APIRoute = () => xmlResponse(urlset(routes));
