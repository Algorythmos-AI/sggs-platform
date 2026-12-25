"""tools/data_canary.py — the scheduled proof that production serves the pinned scripture.

Offline: a tiny database stands in for the pin and a fake fetcher for the origins.
"""
import importlib.util
import io
import sqlite3
import tempfile
import unittest
import urllib.error
from email.message import Message
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("data_canary", ROOT / "tools/data_canary.py")
dc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dc)

ROWS = [  # id, ang, comp_id, gurmukhi, translit, is_header, line_no
    (1, 1, 2, "ੴ ਸਤਿ ਨਾਮੁ", "ik oankaar", 1, 1),
    (2, 1, 2, "ਸੋਚੈ ਸੋਚਿ ਨ ਹੋਵਈ", "sochai soch", 0, 2),
    (3, 712, 9, "ਟੋਡੀ ਮਹਲਾ ੫", "toddee", 1, 1),
    (4, 1430, 12, "ਰਾਗਮਾਲਾ", "raagamaalaa", 0, 1),
]


def _db(path):
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE lines (id INTEGER PRIMARY KEY, ang INT, comp_id INT, gurmukhi TEXT,"
                " translit TEXT, is_header INT, line_no INT)")
    con.executemany("INSERT INTO lines VALUES (?,?,?,?,?,?,?)", ROWS)
    con.commit()
    con.close()


def _server(rows, drop=(), alter=None):
    """A fake origin serving `rows`, optionally dropping ids or altering one field."""
    served = {r[0]: dict(zip(("id", "ang", "comp_id", "gurmukhi", "translit", "is_header", "line_no"), r))
              for r in rows if r[0] not in drop}
    if alter:
        lid, field, value = alter
        served[lid][field] = value

    def fetch(url):
        if "/api/lines?ids=" in url:
            ids = [int(x) for x in url.split("ids=")[1].split(",")]
            return {"lines": [served[i] for i in sorted(ids) if i in served]}
        if "/api/ang/" in url:
            ang = int(url.rsplit("/", 1)[1])
            return {"lines": [r for r in sorted(served.values(), key=lambda r: r["id"]) if r["ang"] == ang]}
        raise AssertionError(url)
    return fetch


class DataCanary(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "pin.sqlite"
        _db(self.db)

    def tearDown(self):
        self.tmp.cleanup()

    def run_canary(self, fetch):
        return dc.run(self.db, ["https://origin.test"], sample=10, n_angs=0, seed=7, fetch=fetch)

    def test_identical_origin_passes(self):
        self.assertEqual(self.run_canary(_server(ROWS)), [])

    def test_one_changed_character_fails(self):
        problems = self.run_canary(_server(ROWS, alter=(2, "gurmukhi", "ਸੋਚੈ ਸੋਚਿ ਨ ਹੋਵਈ ")))
        self.assertTrue(any("line 2: gurmukhi differs" in p for p in problems), problems)

    def test_structure_change_fails(self):
        problems = self.run_canary(_server(ROWS, alter=(3, "comp_id", 10)))
        self.assertTrue(any("comp_id differs" in p for p in problems), problems)

    def test_missing_line_fails_in_both_routes(self):
        problems = self.run_canary(_server(ROWS, drop=(4,)))
        self.assertTrue(any("line 4: not served" in p for p in problems), problems)
        self.assertTrue(any("Ang 1430: served 0 lines, pinned 1" in p for p in problems), problems)

    def test_unreachable_origin_fails(self):
        def down(url):
            raise RuntimeError("connection refused")
        problems = self.run_canary(down)
        self.assertEqual(problems, ["https://origin.test: connection refused"])

    # --- a bot challenge is not a difference (issue #527: four false P1s, 19-23 Dec 2026) ---

    def run_with_standby(self, site, standby):
        unchecked = []

        def fetch(url):
            return (standby if url.startswith("https://standby.test") else site)(url)
        problems = dc.run(self.db, ["https://site.test"], sample=10, n_angs=0, seed=7, fetch=fetch,
                          standbys=["https://standby.test"], unchecked=unchecked)
        return problems, unchecked

    @staticmethod
    def challenged(url):
        raise dc.Challenged("bot challenge (HTTP 429)")

    def test_a_challenged_standby_is_unchecked_not_a_problem(self):
        problems, unchecked = self.run_with_standby(_server(ROWS), self.challenged)
        self.assertEqual(problems, [])
        self.assertEqual(len(unchecked), 1)

    def test_a_challenged_public_site_still_fails(self):
        problems, unchecked = self.run_with_standby(self.challenged, _server(ROWS))
        self.assertTrue(any("site.test: could not be checked" in p for p in problems), problems)
        self.assertEqual(unchecked, [])

    def test_a_standby_that_differs_or_is_down_still_fails(self):
        problems, _ = self.run_with_standby(_server(ROWS), _server(ROWS, alter=(2, "gurmukhi", "ਸੋਚੈ")))
        self.assertTrue(any("standby.test line 2: gurmukhi differs" in p for p in problems), problems)

        def down(url):
            raise RuntimeError("connection refused")
        problems, unchecked = self.run_with_standby(_server(ROWS), down)
        self.assertEqual((problems, unchecked), (["https://standby.test: connection refused"], []))

    def http_error(self, code, **headers):
        h = Message()
        for k, v in headers.items():
            h[k.replace("_", "-")] = v
        return urllib.error.HTTPError("https://x.test/api/lines?ids=1", code, "no", h, io.BytesIO(b""))

    def test_only_a_named_challenge_counts_as_one(self):
        for headers in ({"cf_mitigated": "challenge"}, {"x_vercel_mitigated": "challenge"}):
            with self.subTest(headers), mock.patch.object(dc.urllib.request, "urlopen", side_effect=self.http_error(429, **headers)), \
                    mock.patch.object(dc.time, "sleep") as sleep:
                with self.assertRaises(dc.Challenged):
                    dc.get_json("https://x.test/api/lines?ids=1")
                sleep.assert_not_called()
        # an ordinary rate limit is retried, then is a failure like any other
        with mock.patch.object(dc.urllib.request, "urlopen", side_effect=self.http_error(429)) as call, \
                mock.patch.object(dc.time, "sleep"):
            with self.assertRaises(RuntimeError) as e:
                dc.get_json("https://x.test/api/lines?ids=1")
        self.assertNotIsInstance(e.exception, dc.Challenged)
        self.assertEqual(call.call_count, dc.RETRIES)

    def test_anchor_angs_are_always_checked(self):
        seen = []

        def spy(url):
            seen.append(url)
            return _server(ROWS)(url)
        self.run_canary(spy)
        for ang in (1, 712, 1430):
            self.assertIn(f"https://origin.test/api/ang/{ang}", seen)


if __name__ == "__main__":
    unittest.main()
