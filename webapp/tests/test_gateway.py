"""frontend/vercel.json's routing and API functions are generated from the code (tools/gen_gateway.py)."""
import copy
import importlib.util
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("gen_gateway", ROOT / "tools/gen_gateway.py")
gg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gg)
CFG = json.loads((ROOT / "gateway/routes.json").read_text(encoding="utf-8"))
VERCEL = json.loads((ROOT / "frontend/vercel.json").read_text(encoding="utf-8"))


class Gateway(unittest.TestCase):
    def test_vercel_json_is_generated(self):
        self.assertEqual(gg.main(["--check"]), 0, "run: python3 tools/gen_gateway.py")

    def test_every_prefix_has_exactly_one_context(self):
        seen = [p for ps in gg.prefixes_by_context().values() for p in ps]
        self.assertEqual(len(seen), len(set(seen)))

    def test_staging_rules_come_first_and_production_catches_every_other_host(self):
        rw = VERCEL["rewrites"]
        staging_host = [{"type": "host", "value": CFG["staging"]["host"]}]
        first_prod = next(i for i, r in enumerate(rw) if not any(h.get("type") == "host" for h in r.get("has", [])))
        for r in rw[:first_prod]:
            self.assertEqual([h for h in r["has"] if h["type"] == "host"], staging_host)
        for r in rw[first_prod:]:
            self.assertFalse(any(h.get("type") == "host" for h in r.get("has", [])))
        self.assertIn(rw[-1]["source"], ("/api/:path*", "/healthz"))

    def test_each_routed_context_prefix_reaches_its_own_function(self):
        by_ctx = gg.prefixes_by_context()
        for ctx in CFG["staging"]["services"]:
            for p in by_ctx[ctx]:
                for base in ("/api", "/api/v1"):
                    rule = next(r for r in VERCEL["rewrites"] if r["source"] == f"{base}/{p}(/.*)?")
                    self.assertEqual(rule["destination"], f"/api/svc/{ctx}")

    def test_function_rewrites_never_use_named_segments(self):
        # a named segment the destination does not use is appended to the query the handler sees
        for r in VERCEL["rewrites"]:
            if r["destination"].startswith("/api/svc/"):
                self.assertNotIn(":", r["source"], r)

    def test_the_committed_file_names_no_functions(self):
        # A build without the generated function files (a Vercel Git preview) must still succeed:
        # a `functions` pattern that matches no file fails the build. The deploy adds them.
        self.assertNotIn("functions", VERCEL)
        self.assertNotIn("regions", VERCEL)

    def test_every_function_excludes_the_web_and_the_other_databases(self):
        names = gg.function_names()
        fns = gg.functions()
        self.assertEqual(sorted(fns), sorted(f"api/svc/{n}.py" for n in names))
        for name in names:
            excl = fns[f"api/svc/{name}.py"]["excludeFiles"]
            for n in names:
                self.assertEqual(f"_sggs/db/{n}.sqlite" in excl, n != name, (name, n))
            for w in gg.WEB_ONLY:
                self.assertIn(w, excl)

    def test_services_exist_only_on_the_vercel_functions(self):
        bad = copy.deepcopy(CFG)
        bad["production"] = {"api_platform": "render", "api": "https://example.onrender.com", "services": ["search"]}
        with self.assertRaises(SystemExit):
            gg.environments(bad)
        bad = copy.deepcopy(CFG)
        bad["staging"]["api_platform"] = "fly"
        with self.assertRaises(SystemExit):
            gg.environments(bad)

    def test_production_can_roll_back_to_render(self):
        back = copy.deepcopy(CFG)
        back["production"] = {"api_platform": "render", "api": "https://sggs-knowledge-base.onrender.com", "services": []}
        prod = [r for r in gg.rewrites(back) if not r.get("has")]
        self.assertEqual(prod, [{"source": "/api/:path*",
                                 "destination": "https://sggs-knowledge-base.onrender.com/api/:path*"}])

    # -- the Hukamnama pages: the only page routes a function answers --------------------------
    def _page_rules(self, rw):
        return [r for r in rw if "/hukamnama" in r["source"]
                and not r["source"].startswith(("/feeds", "/embed", "/hukamnama-card"))]

    def test_hukamnama_feeds_go_to_all_with_the_pages(self):
        import sys
        sys.path.insert(0, str(ROOT / "webapp"))
        import hukamnama_feed
        self.assertEqual(sorted(gg.FEEDS), sorted(hukamnama_feed.PATHS))        # the routes are the paths it serves
        import hukamnama_sitemap
        self.assertEqual(gg.SITEMAP, hukamnama_sitemap.PATH)
        sitemap = [r for r in VERCEL["rewrites"] if r["source"].startswith("/sitemap")]
        # staging by its host, production (launched in 1.7.0) unconditionally
        self.assertEqual([(r["destination"], r.get("has")) for r in sitemap],
                         [("/api/svc/all", [{"type": "host", "value": CFG["staging"]["host"]}]), ("/api/svc/all", None)])
        self.assertTrue(re.fullmatch(sitemap[0]["source"], gg.SITEMAP))
        self.assertFalse(re.fullmatch(sitemap[0]["source"], "/sitemap.xml"))             # the site's own sitemap stays static
        rules = [r for r in VERCEL["rewrites"] if r["source"].startswith("/feeds")]
        self.assertEqual(len(rules), 2 * len(gg.FEEDS))
        for r in rules:
            self.assertEqual(r["destination"], "/api/svc/all")
            self.assertIn(r.get("has"), ([{"type": "host", "value": CFG["staging"]["host"]}], None))
        self.assertEqual(len([r for r in rules if not r.get("has")]), len(gg.FEEDS))
        sources = [re.compile("^" + r["source"] + "$") for r in rules]
        for path in gg.FEEDS:
            self.assertTrue(any(s.match(path) for s in sources), path)
        for path in ("/feeds/hukamnamaXxml", "/feeds/hukamnama.xml/x", "/feeds/other.xml", "/en/feeds/hukamnama.xml"):
            self.assertFalse(any(s.match(path) for s in sources), path)
        off = copy.deepcopy(CFG)
        del off["staging"]["hukamnama_api"], off["production"]["hukamnama_api"]
        self.assertFalse(any(r["source"].startswith("/feeds") for r in gg.rewrites(off)))

    def test_hukamnama_pages_go_to_all_only_where_the_environment_names_the_api(self):
        self.assertTrue(CFG["staging"].get("hukamnama_api"), "staging serves the pages")
        self.assertEqual(CFG["production"].get("hukamnama_api"), "https://api.gurbanisoul.com", "launched in 1.7.0")
        rules = self._page_rules(VERCEL["rewrites"])
        self.assertEqual(len(rules), 6)                      # today, a day, a month: for staging by host and for production
        for r in rules:
            self.assertEqual(r["destination"], "/api/svc/all")
            self.assertIn(r.get("has"), ([{"type": "host", "value": CFG["staging"]["host"]}], None))
        self.assertEqual(len([r for r in rules if not r.get("has")]), 3)
        dark = copy.deepcopy(CFG)
        del dark["production"]["hukamnama_api"]               # before launch: production keeps the static site
        self.assertFalse(any(not r.get("has") for r in self._page_rules(gg.rewrites(dark))))
        off = copy.deepcopy(CFG)
        del off["staging"]["hukamnama_api"], off["production"]["hukamnama_api"]
        self.assertEqual(self._page_rules(gg.rewrites(off)), [])
        self.assertEqual(gg.hukamnama_apis(CFG), {"preview": CFG["staging"]["hukamnama_api"],
                                                  "production": "https://api.gurbanisoul.com"})

    def test_hukamnama_page_rules_match_exactly_the_paths_the_renderer_serves(self):
        import sys
        sys.path.insert(0, str(ROOT / "webapp"))
        import hukamnama_page
        sources = [re.compile("^" + r["source"] + "$") for r in self._page_rules(VERCEL["rewrites"])]
        langs = gg.languages()
        yes = [f"/{l}/hukamnama" for l in langs] + [f"/{l}/hukamnama/2026-11-11" for l in langs] + \
            [f"/{l}/hukamnama/2026-11" for l in langs]             # the month archive
        no = ["/de/hukamnama", "/hukamnama", "/en/hukamnama/hk-shell", "/en/hukamnama/2026-1", "/en/hukamnama/2026-11-11/x",
              "/en/hukamnama/2026", "/en/hukamnama/202611",
              "/en/hukamnamas", "/en/learn/what-is-a-hukamnama", "/api/en/hukamnama", "/en/hukamnama/20261111"]
        for path in yes:
            self.assertTrue(any(s.match(path) for s in sources), path)
            self.assertTrue(hukamnama_page.PATH_RE.match(path), path)     # the function will recognise it
        for path in no:
            self.assertFalse(any(s.match(path) for s in sources), path)

    def test_hukamnama_api_must_be_an_https_origin_on_the_vercel_functions(self):
        for value in ("http://api.gurbanisoul.com", "https://api.gurbanisoul.com/v1", "https://u@api.gurbanisoul.com",
                      "https://api.gurbanisoul.com?x=1", "", 7):
            bad = copy.deepcopy(CFG)
            bad["staging"]["hukamnama_api"] = value
            with self.assertRaises(SystemExit, msg=repr(value)):
                gg.environments(bad)
        bad = copy.deepcopy(CFG)
        bad["production"] = {"api_platform": "render", "api": "https://example.onrender.com", "services": [],
                             "hukamnama_api": "https://api.gurbanisoul.com"}
        with self.assertRaises(SystemExit):
            gg.environments(bad)

    def test_the_embed_goes_to_all_and_is_the_only_path_spared_the_frame_ban(self):
        import sys
        sys.path.insert(0, str(ROOT / "webapp"))
        import hukamnama_embed
        self.assertEqual(gg.EMBED, hukamnama_embed.PATH)
        embeds = [r for r in VERCEL["rewrites"] if r["source"].startswith("/embed")]
        self.assertEqual([(r["source"], r["destination"], r.get("has")) for r in embeds],
                         [("/embed/hukamnama", "/api/svc/all", [{"type": "host", "value": CFG["staging"]["host"]}]),
                          ("/embed/hukamnama", "/api/svc/all", None)])
        site, embed = VERCEL["headers"][0], VERCEL["headers"][1]
        site_re, embed_re = re.compile("^" + site["source"] + "$"), re.compile("^" + embed["source"] + "$")
        for path in ("/", "/en", "/en/hukamnama", "/embed", "/embed/other", "/embedded", "/api/health", "/en/embed/hukamnama",
                     "/feeds/hukamnama.xml", "/reader"):
            self.assertTrue(site_re.match(path), path)
            self.assertFalse(embed_re.match(path), path)
        for path in ("/embed/hukamnama", "/embed/hukamnama/x", "/embed/hukamnamas"):      # exactly one rule each
            self.assertFalse(site_re.match(path), path)
            self.assertTrue(embed_re.match(path), path)
        site_h = {h["key"]: h["value"] for h in site["headers"]}
        embed_h = {h["key"]: h["value"] for h in embed["headers"]}
        self.assertEqual(site_h["X-Frame-Options"], "DENY")
        self.assertIn("frame-ancestors 'none'", site_h["Content-Security-Policy"])
        self.assertNotIn("X-Frame-Options", embed_h)
        self.assertEqual(embed_h["Content-Security-Policy"], hukamnama_embed.CSP)         # the page's own policy
        self.assertIn("noindex", embed_h["X-Robots-Tag"])
        for key in ("X-Content-Type-Options", "Referrer-Policy", "Strict-Transport-Security"):
            self.assertEqual(embed_h[key], site_h[key], key)
        for h in VERCEL["headers"][2:]:                                                  # no later rule touches framing
            self.assertFalse({x["key"] for x in h["headers"]} & {"X-Frame-Options", "Content-Security-Policy"})

    def test_the_hukamnama_card_goes_to_all_only_where_the_api_is_set(self):
        import sys
        sys.path.insert(0, str(ROOT / "webapp"))
        import hukamnama_card
        self.assertEqual(gg.CARD, hukamnama_card.PATH)
        cards = [r for r in VERCEL["rewrites"] if r["source"] == gg.CARD.replace(".", "\\.")]
        self.assertEqual([(r["destination"], r.get("has")) for r in cards],
                         [("/api/svc/all", [{"type": "host", "value": CFG["staging"]["host"]}]),
                          ("/api/svc/all", None)])

    def test_one_shell_per_enabled_language(self):
        self.assertEqual(gg.shell_files(), [f"_sggs/webapp/hukamnama_shells/{l}.html" for l in gg.languages()])
        self.assertIn("en", gg.languages())

    def test_routed_contexts_have_probes(self):
        for env in ("staging", "production"):
            for ctx in CFG[env]["services"]:
                self.assertIn(ctx, gg.PROBES)


if __name__ == "__main__":
    unittest.main()
