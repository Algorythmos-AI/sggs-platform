import { fileURLToPath } from 'node:url';
// @ts-check
// docs.gurbanisoul.com — the SGGS engineering + domain wiki. Starlight renders the Markdown that
// lives in ../docs (ADR-0003: the wiki is PR-reviewed Markdown in the repository; ADR-0012: this
// site renders it). Nothing is copied: the collection reads ../docs in place.
import { execSync } from 'node:child_process';
import { defineConfig } from 'astro/config';
import { unified } from '@astrojs/markdown-remark';
import starlight from '@astrojs/starlight';
import starlightOpenAPI, { openAPISidebarGroups } from 'starlight-openapi';
import { remarkStripTitleH1 } from './plugins/remark-strip-title-h1.mjs';
import { remarkAdr } from './plugins/remark-adr.mjs';
import { remarkAlerts } from './plugins/remark-alerts.mjs';
import { remarkRepoLinks } from './plugins/remark-repo-links.mjs';
import { remarkWidgets } from './plugins/remark-widgets.mjs';
import { remarkCodeExcerpt } from './plugins/remark-code-excerpt.mjs';
import { remarkApiTry } from './plugins/remark-api-try.mjs';
import { remarkTerms } from './plugins/remark-terms.mjs';
import { remarkGlossaryAnchors } from './plugins/remark-glossary-anchors.mjs';
import { remarkQuiz } from './plugins/remark-quiz.mjs';
import { remarkRepoMap } from './plugins/remark-repo-map.mjs';
import { remarkAdrTimeline } from './plugins/remark-adr-timeline.mjs';
import { remarkReleases } from './plugins/remark-releases.mjs';
import { remarkDocsHealth } from './plugins/remark-docs-health.mjs';
import { remarkAppBuilds } from './plugins/remark-app-builds.mjs';
import { remarkCards } from './plugins/remark-cards.mjs';
import { remarkSwatches } from './plugins/remark-swatches.mjs';
import { remarkMermaid } from './plugins/remark-mermaid.mjs';
import { remarkPosters } from './plugins/remark-posters.mjs';
import { remarkTaskLists } from './plugins/remark-task-lists.mjs';
import { remarkFacts } from './plugins/remark-facts.mjs';
import { rehypeLangPa } from './plugins/rehype-lang-pa.mjs';
import { SIDEBAR } from './sidebar.mjs';
import { FEATURES, PDFS } from './plugins/features.mjs';
import { API_REFERENCES } from './plugins/paths.mjs';
import { referenceSchema } from './plugins/reference-specs.mjs';
import { buildPdfs } from './scripts/build-pdfs.mjs';

// The commit this build documents: CI passes PUBLIC_DOCS_COMMIT; locally, git. Emitted as
// <meta name="sggs-docs-commit"> and checked by scripts/ci/docs_smoke.py after every deploy.
if (!process.env.PUBLIC_DOCS_COMMIT) {
  try { process.env.PUBLIC_DOCS_COMMIT = execSync('git rev-parse HEAD', { stdio: ['ignore', 'pipe', 'ignore'] }).toString().trim(); }
  catch { process.env.PUBLIC_DOCS_COMMIT = 'unknown'; }
}

export default defineConfig({
  site: 'https://docs.gurbanisoul.com',
  trailingSlash: 'always',
  build: { format: 'directory', assets: '_astro' },
  markdown: {
    // The unified (remark/rehype) processor: Astro 7's default is Sätteri, but Starlight supports
    // both, and these plugins (including the async Mermaid renderer) are unified plugins.
    // Order matters: links and widgets are rewritten before Starlight's own plugins see the tree;
    // Mermaid renders at the remark stage, before Expressive Code sees code blocks. Links in the
    // built HTML are validated afterwards by scripts/check-links.mjs.
    processor: unified({ remarkPlugins: [remarkStripTitleH1, remarkFacts, remarkAdr, remarkAlerts, remarkRepoLinks, remarkWidgets, remarkCodeExcerpt, remarkApiTry, remarkQuiz, remarkRepoMap, remarkAdrTimeline, remarkReleases, remarkDocsHealth, remarkAppBuilds, remarkCards, remarkSwatches, remarkTerms, remarkGlossaryAnchors, remarkMermaid, remarkPosters, remarkTaskLists], rehypePlugins: [rehypeLangPa] }),
  },
  integrations: [
    starlight({
      title: 'Sri Guru Granth Sahib Ji — Knowledge Base',
      titleDelimiter: '·',
      description: 'The engineering and domain wiki of the SGGS Knowledge Base and the Gurbani Soul app: how the verbatim scripture corpus is built, proven, searched, verified, served and shipped.',
      favicon: '/favicon.svg',
      defaultLocale: 'root',
      locales: { root: { label: 'English', lang: 'en' } },
      social: [{ icon: 'github', label: 'GitHub', href: 'https://github.com/Algorythmos-AI/sggs-platform' }],
      lastUpdated: true,
      routeMiddleware: './src/route-data.ts',
      pagination: true,
      customCss: ['./src/styles/theme.css', './src/styles/widgets.css', './src/styles/look.css', './src/styles/page-actions.css', './src/styles/print.css'],
      components: {
        Head: './src/components/Head.astro',
        Header: './src/components/Header.astro',
        EditLink: './src/components/EditLink.astro',
        Footer: './src/components/Footer.astro',
        SiteTitle: './src/components/SiteTitle.astro',
        Sidebar: './src/components/Sidebar.astro',
        TableOfContents: './src/components/TableOfContents.astro',
        PageTitle: './src/components/PageTitle.astro',
        LastUpdated: './src/components/LastUpdated.astro',
      },
      head: [
        { tag: 'meta', attrs: { name: 'sggs-docs-commit', content: process.env.PUBLIC_DOCS_COMMIT } },
        // what this build can be held to (scripts/ci/docs_smoke.py, e2e-live): plugins/features.mjs
        { tag: 'meta', attrs: { name: 'sggs-docs-features', content: FEATURES.join(' ') } },
      ],
      // the generated API reference sits inside the API group, not after Reference
      sidebar: SIDEBAR.map((/** @type {any} */ g) => (g.label === 'API' ? { ...g, items: [...g.items, ...openAPISidebarGroups] } : g)),
      plugins: [
        // one reference per generated spec (plugins/paths.mjs API_REFERENCES): the Knowledge Base
        // API and the public Hukamnama API. Operation labels are each spec's short `summary`, with a GET badge.
        starlightOpenAPI(API_REFERENCES.map((r) => ({
          base: r.base,
          // rendered from a copy with the production server, so snippets don't say example.com
          schema: referenceSchema(r),
          sidebar: { label: r.label, collapsed: true, operations: { labels: 'summary', badges: true } },
        }))),
      ],
    }),
    // A PDF of every page, made here — inside the build — because the deploy jobs run their own
    // `vercel build` and deploy only what it writes to dist/ (scripts/build-pdfs.mjs explains the rest).
    {
      name: 'sggs-pdfs',
      hooks: {
        'astro:build:done': async ({ dir }) => {
          // imported at the top, not here: this file is loaded through Vite, whose module runner has
          // closed by the time this hook runs, so an import() at this point fails
          if (PDFS) await buildPdfs(fileURLToPath(dir));
        },
      },
    },
  ],
  vite: {
    server: {
      fs: { allow: ['..'] },
      // `astro dev` against a local API: cd webapp && python3 serve.py (port 7777)
      proxy: { '/api': { target: 'http://127.0.0.1:7777', changeOrigin: true } },
    },
  },
});
