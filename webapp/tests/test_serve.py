#!/usr/bin/env python3
"""
Stdlib unittest smoke suite for webapp/serve.py — runs in CI (web-ci) with no
extra deps. Needs the LFS DB present (db/sggs.sqlite). Run:
    python3 -m unittest discover -s webapp/tests -v
"""
import os, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "webapp"))
import serve  # noqa: E402

DB_PRESENT = os.path.exists(serve.DB)
skip_no_db = unittest.skipUnless(DB_PRESENT, "db/sggs.sqlite not present (run `git lfs pull`)")


class IntParsing(unittest.TestCase):
    def test_clamps_into_range(self):
        self.assertEqual(serve._int_str("5", 1, 10), 5)
        self.assertEqual(serve._int_str("0", 1, 10), 1)      # below → lo
        self.assertEqual(serve._int_str("99", 1, 10), 10)    # above → hi

    def test_rejects_oversized_digit_string(self):
        with self.assertRaises(ValueError):
            serve._int_str("9" * 40, 0, serve._ID_MAX)       # would OverflowError SQLite

    def test_rejects_non_integer(self):
        with self.assertRaises(ValueError):
            serve._int_str("abc", 0, 10)

    def test_int_reads_query_dict(self):
        self.assertEqual(serve._int({"limit": ["7"]}, "limit", 20, 1, 100), 7)
        self.assertEqual(serve._int({}, "limit", 20, 1, 100), 20)   # default


class FtsClean(unittest.TestCase):
    def test_strips_operator_chars(self):
        self.assertEqual(serve._fts_clean('naam"'), "naam")
        self.assertEqual(serve._fts_clean("naam*"), "naam")
        self.assertEqual(serve._fts_clean('a"*b'), "ab")


@skip_no_db
class ShabadEndpoint(unittest.TestCase):
    def test_shabad_includes_heading_run(self):
        # Ang 712 Todi shabad (comp 2845) must lead with the printed title header.
        d = serve.api("/api/shabad/2845", {})
        self.assertTrue(d["lines"], "shabad returned no lines")
        self.assertEqual(d["lines"][0]["is_header"], 1)
        self.assertTrue(d["lines"][0]["gurmukhi"].startswith("ਟੋਡੀ ਮਹਲਾ ੫ ਘਰੁ ੨"),
                        f"unexpected first line: {d['lines'][0]['gurmukhi']!r}")

    def test_gap_comp_id_raises_404(self):
        # comp 2844 folded away → gap → ApiError(404)
        with self.assertRaises(serve.ApiError) as ctx:
            serve.api("/api/shabad/2844", {})
        self.assertEqual(ctx.exception.status, 404)

    def test_meta_and_health_expose_commit(self):
        # deploy verification polls this to prove the running build is the tested SHA
        serve._META_CACHE = None
        self.assertIn("commit", serve.api("/api/meta", {}))
        self.assertIn("commit", serve.api("/api/health", {}))

    def test_health_all_true(self):
        h = serve.api("/api/health", {})
        self.assertTrue(h["ok"], f"health not ok: {h}")
        self.assertTrue(all(h["checks"].values()), f"a health check failed: {h['checks']}")

    def test_search_returns_results(self):
        r = serve.api("/api/search", {"q": ["maya magan swad lobh"]})
        self.assertGreater(len(r.get("results", [])), 0)


@skip_no_db
class BaniEndpoints(unittest.TestCase):
    """Nitnem registry: SGGS lines are verbatim pointers, non-SGGS text is a labelled layer."""

    def test_list_is_available_and_ordered(self):
        d = serve.api("/api/banis", {})
        self.assertTrue(d["available"])
        keys = [b["key"] for b in d["banis"]]
        self.assertEqual(keys[:5], ["japji", "jaap", "savaiye", "chaupai", "anand"])
        self.assertEqual(sum(1 for b in d["banis"] if b["key"] == "rehras"), 2)

    def test_japji_is_lines_1_to_385_verbatim(self):
        d = serve.api("/api/bani/japji", {})
        self.assertEqual([ln["id"] for ln in d["lines"]], list(range(1, 386)))
        self.assertTrue(d["lines"][0]["gurmukhi"].startswith("ੴ ਸਤਿ ਨਾਮੁ ਕਰਤਾ ਪੁਰਖੁ"))
        self.assertEqual((d["ang_first"], d["ang_last"]), (1, 8))
        self.assertTrue(all(ln["source"] == "sggs" for ln in d["lines"]))

    def test_rehras_default_and_variant(self):
        d = serve.api("/api/bani/rehras", {})
        self.assertEqual(d["bani"]["variant"], "sgpc")
        self.assertEqual(d["variants"], ["sgpc", "taksal"])
        t = serve.api("/api/bani/rehras", {"variant": ["taksal"]})
        self.assertGreater(len(t["lines"]), len(d["lines"]))

    def test_extra_lines_are_labelled_and_never_carry_english(self):
        d = serve.api("/api/bani/rehras", {})
        extra = [ln for ln in d["lines"] if ln["source"] != "sggs"]
        self.assertTrue(extra, "Rehras should contain the Dasam layer")
        for ln in extra:
            self.assertIn(ln["source"], ("dasam", "ardaas"))
            self.assertNotIn("en", ln)
            self.assertNotIn("ang", ln)          # never cited as an Ang
            self.assertIn("extra_id", ln)

    def test_asa_di_vaar_default_is_kirtan_printed_is_the_vaar_as_printed(self):
        d = serve.api("/api/bani/asa_di_vaar", {})
        self.assertEqual(d["bani"]["variant"], "kirtan")          # the default must not move
        self.assertEqual(sorted(d["variants"]), ["kirtan", "printed"])
        p = serve.api("/api/bani/asa_di_vaar", {"variant": ["printed"]})
        self.assertEqual([ln["id"] for ln in p["lines"]], list(range(20883, 21520)))
        self.assertEqual((p["ang_first"], p["ang_last"]), (462, 475))
        self.assertTrue(all(ln["source"] == "sggs" for ln in p["lines"]))
        self.assertTrue(p["lines"][0]["gurmukhi"].startswith("ੴ"))
        self.assertEqual(p["lines"][-1]["gurmukhi"], "ਸੁਧੁ")

    def test_unknown_key_is_404_and_bad_input_rejected(self):
        with self.assertRaises(serve.ApiError) as ctx:
            serve.api("/api/bani/no_such_bani", {})
        self.assertEqual(ctx.exception.status, 404)
        with self.assertRaises(ValueError):
            serve.api("/api/bani/../etc", {})
        with self.assertRaises(ValueError):
            serve.api("/api/bani/rehras", {"variant": ["x' OR 1=1"]})

    def test_meta_and_health_flag_the_registry(self):
        serve._META_CACHE = None
        self.assertTrue(serve.api("/api/meta", {})["banis_available"])
        self.assertTrue(serve.api("/api/health", {})["checks"]["banis_ok"])


if __name__ == "__main__":
    unittest.main(verbosity=2)


@skip_no_db
class AbuseResistance(unittest.TestCase):
    """One request must not be able to pin a core, and bad numbers are a 400, never a 500."""

    def test_oversized_verify_claim_is_rejected_fast(self):
        import time
        claim = " ".join(["waheguru"] * 2500)            # ~22 KB; measured ~7 s of CPU before the cap
        t0 = time.monotonic()
        with self.assertRaises(ValueError):
            serve.api("/api/verify", {"q": [claim]})
        self.assertLess(time.monotonic() - t0, 0.5)

    def test_verify_claim_at_the_limit_still_works(self):
        claim = ("ik oankar sat nam " * 40)[: serve.MAX_CLAIM_CHARS]
        self.assertIn("verdict", serve.api("/api/verify", {"q": [claim]}))

    def test_verify_ang_goes_through_int_parsing(self):
        for bad in ("abc", "1" * 40, "1e3"):
            with self.assertRaises(ValueError, msg=bad):
                serve.api("/api/verify", {"q": ["ik oankar"], "ang": [bad]})

    def test_ang_path_goes_through_int_parsing(self):
        for bad in ("abc", "1" * 40):
            with self.assertRaises(ValueError, msg=bad):
                serve.api(f"/api/ang/{bad}", {})
        self.assertEqual(serve.api("/api/ang/99999", {})["ang"], 1430)   # clamped, as before

    def test_resonance_min_lift_is_clamped(self):
        base = serve.api("/api/analytics/resonance", {})
        for weird in ("nan", "inf", "-inf", "banana"):
            r = serve.api("/api/analytics/resonance", {"min_lift": [weird]})
            self.assertEqual(len(r["edges"]), len(base["edges"]), weird)   # falls back to the default 1.0


@skip_no_db
class RepeatedLines(unittest.TestCase):
    """A line printed on several Angs is found on whichever of them the caller names."""

    @classmethod
    def setUpClass(cls):
        import collections
        from verify import _clean_gurmukhi
        cls.lines = collections.defaultdict(dict)
        for r in serve.db().execute("SELECT id, ang, gurmukhi, translit FROM lines WHERE is_header=0 ORDER BY id"):
            key = _clean_gurmukhi(r["gurmukhi"])
            if len(key.split()) >= 4:
                cls.lines[key].setdefault(r["ang"], (r["id"], r["gurmukhi"], r["translit"]))
        cls.repeated = [on for on in cls.lines.values() if len(on) > 1][::8]

    def verify(self, q, ang):
        return serve.api("/api/verify", {"q": [q], "ang": [str(ang)]})

    def test_every_ang_that_prints_the_line_matches(self):
        self.assertGreater(len(self.repeated), 20)
        for on in self.repeated:
            for ang, (_, gurmukhi, translit) in on.items():
                for q in (gurmukhi, translit):
                    r = self.verify(q, ang)
                    self.assertTrue(r["verdict"].endswith("+ANG_MATCH"), (ang, r["verdict"]))
                    self.assertEqual(r["ang"], ang)
                    row = serve.db().execute("SELECT ang, gurmukhi FROM lines WHERE id=?", (r["matched_line_id"],)).fetchone()
                    self.assertEqual((row["ang"], row["gurmukhi"]), (ang, r["gurmukhi"]))

    def test_a_fragment_matches_on_every_ang_too(self):
        checked = 0
        for on in self.repeated:
            for ang, (_, gurmukhi, _) in on.items():
                r = self.verify(" ".join(gurmukhi.split()[:3]), ang)
                if r["verdict"].startswith("VERIFIED_PARTIAL"):
                    checked += 1
                    self.assertTrue(r["verdict"].endswith("+ANG_MATCH"), (ang, r["verdict"]))
        self.assertGreater(checked, 20)

    def test_an_ang_without_the_line_is_still_a_mismatch(self):
        for on in self.repeated:
            _, gurmukhi, _ = next(iter(on.values()))
            wrong = next(a for a in range(1, 1431) if a not in on)
            plain = serve.api("/api/verify", {"q": [gurmukhi]})
            r = self.verify(gurmukhi, wrong)
            self.assertEqual(r["verdict"], f"{plain['verdict']}+ANG_MISMATCH(actual={plain['ang']})")
            self.assertEqual(r["matched_line_id"], plain["matched_line_id"])


class BlobPaging(unittest.TestCase):
    """The last-resort tier pages through all its matches. The pinned database has no norm_blob
    column (the tier is off there), so this runs on a small table that has one."""

    def test_pages_join_up_to_the_full_ranking(self):
        import sqlite3
        from unittest import mock
        from sggs import search
        con = sqlite3.connect(":memory:")
        con.row_factory = sqlite3.Row
        blob = "".join(search.roman_norm("satnaamkartapurakh").split())
        con.execute("CREATE TABLE lines (id INTEGER, is_header INT, norm_blob TEXT)")
        con.executemany("INSERT INTO lines VALUES (?, 0, ?)", [(i, blob + "k" * i) for i in range(9)])
        with mock.patch.object(search, "db", lambda: con), mock.patch.object(search, "LINE_COLS", "id"):
            pages = [search.blob_search("satnaamkartapurakh", 4, o) or [] for o in (0, 4, 8, 12)]
        self.assertEqual([[r["id"] for r in p] for p in pages], [[0, 1, 2, 3], [4, 5, 6, 7], [8], []])


@skip_no_db
class ConstellationV2(unittest.TestCase):
    """Constellation v2 invariants: the maths always closes, every pair verse carries both themes'
    words, the distinctive order is theme_network's PPMI order, and every lens narrows, never adds."""

    def _c(self, **q):
        return serve.api("/api/analytics/constellation", {k: [str(v)] for k, v in q.items()})

    def test_total_is_solo_plus_shared(self):
        db = serve.db()
        for con in ("naam", "seva", "kaam", "akal"):
            r = self._c(concept=con)
            ids = {x[0] for x in db.execute("SELECT line_id FROM concept_lines WHERE concept=?", (con,))}
            multi = {x[0] for x in db.execute(
                "SELECT a.line_id FROM concept_lines a JOIN concept_lines b ON b.line_id=a.line_id "
                "AND b.concept<>a.concept WHERE a.concept=?", (con,))}
            self.assertEqual(r["total"], len(ids), con)
            self.assertEqual(r["shared"], len(multi), con)
            self.assertEqual(r["total"], r["solo"] + r["shared"], con)
            self.assertEqual(sum(r["ang_bins"]), r["total"], con)
            self.assertEqual(len(r["ang_bins"]), 15, con)

    def test_naam_matches_the_measured_plan(self):
        r = self._c(concept="naam")
        self.assertEqual((r["total"], r["shared"], r["solo"]), (5672, 3720, 1952))
        self.assertEqual(r["ang_bins"], [451, 430, 407, 326, 397, 439, 440, 347, 310, 385, 372, 495, 381, 369, 123])

    def test_companions_cover_every_co_theme_with_the_corpus_bond(self):
        r = self._c(concept="naam")
        bonds = {x["target"]: x for x in serve.api("/api/themes/network", {"concept": ["naam"], "limit": ["2000"]})["edges"]}
        for c in r["companions"]:
            self.assertGreater(c["n"], 0)
            b = bonds.get(c["co"])
            if b:
                self.assertEqual((c["ppmi"], c["jaccard"]), (b["ppmi"], b["jaccard"]))
        top_ppmi = [c["co"] for c in sorted(r["companions"], key=lambda c: -c["ppmi"])][:5]
        self.assertEqual(top_ppmi, ["bani", "amrit", "bhavjal", "manmukh", "haumai"])
        ns = [c["n"] for c in r["companions"]]
        self.assertEqual(ns, sorted(ns, reverse=True))
        self.assertEqual([c["co"] for c in r["clusters"]], [c["co"] for c in r["companions"]][:len(r["clusters"])])

    def test_lenses_only_narrow(self):
        full = self._c(concept="naam")["total"]
        for lens in ({"rahao": 1}, {"min_themes": 3}, {"raags": "ਗਉੜੀ,ਆਸਾ"}, {"ang_min": 1, "ang_max": 100},
                     {"author": "Bhagat Kabir Ji"}, {"raag": "ਆਸਾ"}):
            r = self._c(concept="naam", **lens)
            self.assertLessEqual(r["total"], full, lens)
            self.assertEqual(r["total"], r["solo"] + r["shared"], lens)
            self.assertEqual(sum(r["ang_bins"]), r["total"], lens)
        self.assertEqual(self._c(concept="naam", rahao=1)["total"], 350)
        self.assertEqual(self._c(concept="naam", min_themes=2)["solo"], 0)
        self.assertEqual(self._c(concept="naam", ang_min=1, ang_max=100)["ang_bins"][1:], [0] * 14)
        two = self._c(concept="naam", raags="ਗਉੜੀ,ਆਸਾ")["total"]
        self.assertEqual(two, self._c(concept="naam", raag="ਗਉੜੀ")["total"] + self._c(concept="naam", raag="ਆਸਾ")["total"])

    def test_pair_verses_carry_both_words_and_page(self):
        db = serve.db()
        terms = {}
        for con in ("naam", "haumai"):
            import json
            terms[con] = set(json.loads(db.execute("SELECT gurmukhi_terms FROM concepts WHERE concept=?", (con,)).fetchone()[0]))
        q = {"concept": ["naam"], "with": ["haumai"], "limit": ["20"]}
        r = serve.api("/api/analytics/pair", q)
        self.assertEqual(r["total"], next(c["n"] for c in self._c(concept="naam")["companions"] if c["co"] == "haumai"))
        seen = []
        for sh in r["shabads"]:
            for v in sh["verses"]:
                a, b = v["terms"]
                self.assertIn(a, terms["naam"]); self.assertIn(b, terms["haumai"])
                self.assertIn(a, v["gurmukhi"]); self.assertIn(b, v["gurmukhi"])
                seen.append(v["id"])
        self.assertEqual(len(seen), 20)
        r2 = serve.api("/api/analytics/pair", dict(q, offset=["20"]))
        nxt = [v["id"] for sh in r2["shabads"] for v in sh["verses"]]
        self.assertGreater(nxt[0], seen[-1])
        self.assertEqual(r["bond"]["shabad_count"], 358)
        alone = serve.api("/api/analytics/pair", {"concept": ["naam"], "alone": ["1"], "limit": ["200"]})
        self.assertEqual(alone["total"], self._c(concept="naam")["solo"])
        for sh in alone["shabads"]:
            for v in sh["verses"]:
                self.assertEqual(len(v["terms"]), 1)
                self.assertEqual(serve.db().execute("SELECT COUNT(*) FROM concept_lines WHERE line_id=?", (v["id"],)).fetchone()[0], 1)
        for bad in ({"concept": ["naam"]}, {"concept": ["naam"], "with": ["naam"]},
                    {"concept": ["naam"], "with": ["haumai"], "alone": ["1"]}):
            with self.assertRaises(ValueError):
                serve.api("/api/analytics/pair", bad)

    def test_sky_and_theme_card(self):
        sky = serve.api("/api/analytics/sky", {})
        self.assertEqual(len(sky["nodes"]), 54)
        self.assertTrue(all(e["ppmi"] >= 0.7 and e["source"] < e["target"] for e in sky["edges"]))
        self.assertIn(("kaam", "krodh"), {(e["source"], e["target"]) for e in sky["edges"]})
        for weird in ("nan", "inf", "banana"):
            self.assertEqual(len(serve.api("/api/analytics/sky", {"min_ppmi": [weird]})["edges"]), len(sky["edges"]))
        card = serve.api("/api/analytics/theme", {"concept": ["naam"]})
        self.assertEqual((card["n_verses"], card["n_rahao"]), (5672, 350))
        self.assertIn("ਨਾਮੁ", card["terms"])
        for row in card["raags"] + card["authors"]:
            self.assertGreater(row["lift"], 1)
        with self.assertRaises(serve.ApiError):
            serve.api("/api/analytics/theme", {"concept": ["no_such_theme"]})
        with self.assertRaises(ValueError):
            serve.api("/api/analytics/theme", {})


@skip_no_db
class HttpBehaviour(unittest.TestCase):
    """The wire-level guarantees: caching, the idle-socket timeout, the worker ceiling."""

    @classmethod
    def setUpClass(cls):
        import threading
        serve._ACCESS_LOG = False
        cls._old_timeout = serve.H.timeout
        serve.H.timeout = 1
        cls.srv = serve.BoundedThreadingHTTPServer(("127.0.0.1", 0), serve.H, max_workers=2)
        cls.port = cls.srv.server_address[1]
        cls.thread = threading.Thread(target=cls.srv.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown(); cls.srv.server_close()
        serve.H.timeout = cls._old_timeout

    def get(self, path, headers=None):
        import http.client
        con = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        con.request("GET", path, headers=headers or {})
        res = con.getresponse(); body = res.read(); con.close()
        return res, body

    def test_scripture_is_cacheable_with_an_etag(self):
        res, body = self.get("/api/ang/1")
        self.assertEqual(res.status, 200)
        self.assertIn("s-maxage", res.getheader("Cache-Control"))
        etag = res.getheader("ETag")
        self.assertTrue(etag)
        again, empty = self.get("/api/ang/1", {"If-None-Match": etag})
        self.assertEqual(again.status, 304)
        self.assertEqual(empty, b"")

    def test_live_endpoints_are_never_cached(self):
        for path in ("/api/health", "/api/meta", "/api/random", "/api/search?q=waheguru"):
            res, _ = self.get(path)
            self.assertEqual(res.getheader("Cache-Control"), "no-store", path)
            self.assertIsNone(res.getheader("ETag"), path)

    def test_errors_are_never_cached(self):
        res, _ = self.get("/api/ang/abc")
        self.assertEqual(res.status, 400)
        self.assertEqual(res.getheader("Cache-Control"), "no-store")

    def test_security_headers(self):
        res, _ = self.get("/api/meta")
        self.assertEqual(res.getheader("X-Content-Type-Options"), "nosniff")
        self.assertEqual(res.getheader("X-Frame-Options"), "DENY")
        self.assertIn("max-age", res.getheader("Strict-Transport-Security"))

    def test_idle_connection_is_dropped(self):
        import socket, time
        s = socket.create_connection(("127.0.0.1", self.port), timeout=5)
        t0 = time.monotonic()
        self.assertEqual(s.recv(1), b"")                  # server closes; a slow-loris gets no thread forever
        self.assertLess(time.monotonic() - t0, 4)
        s.close()

    def test_worker_slots_are_released(self):
        # 2 slots, 12 sequential requests, plus idle sockets that time out: no slot may leak.
        import socket, time
        idle = [socket.create_connection(("127.0.0.1", self.port), timeout=5) for _ in range(2)]
        time.sleep(1.6)                                    # both idle sockets time out and free their slots
        for _ in range(12):
            res, _ = self.get("/api/meta")
            self.assertEqual(res.status, 200)
        for s in idle: s.close()


class StaticRoutes(unittest.TestCase):
    """serve.py's static resolver + pinned content types (PR1 web-foundations).

    _resolve_static is a plain method (it uses only STATIC_ROOT + os), so it can be called on the
    class with a dummy self. Skips the route-mapping check if webapp/static is not built.
    """

    import mimetypes as _mimetypes

    def _resolve(self, url_path):
        return serve.H._resolve_static(None, url_path)

    def test_nested_route_maps_to_index_html(self):
        if not os.path.exists(os.path.join(serve.STATIC_ROOT, "index.html")):
            self.skipTest("webapp/static not built")
        # A built KB route (a nested path) must resolve to its <dir>/index.html.
        full = self._resolve("/search")
        self.assertIsNotNone(full, "/search did not resolve")
        self.assertEqual(full, os.path.join(serve.STATIC_ROOT, "search", "index.html"))
        # Root resolves to index.html.
        self.assertEqual(self._resolve("/"), os.path.join(serve.STATIC_ROOT, "index.html"))

    def test_path_traversal_is_rejected(self):
        for evil in ("/../../etc/passwd", "/../serve.py", "/../../../../etc/hosts"):
            self.assertIsNone(self._resolve(evil), f"traversal not rejected: {evil}")

    def test_content_types_are_pinned(self):
        # serve.py pins these on import (mimetypes.add_type); assert the shapes StaticRoutes serves.
        self.assertEqual(self._mimetypes.guess_type("x.png")[0], "image/png")
        self.assertEqual(self._mimetypes.guess_type("x.webmanifest")[0], "application/manifest+json")
        xml_ct = self._mimetypes.guess_type("x.xml")[0]
        self.assertIsNotNone(xml_ct)
        self.assertIn("xml", xml_ct)
