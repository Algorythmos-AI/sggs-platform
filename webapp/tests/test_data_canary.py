"""tools/data_canary.py — the scheduled proof that production serves the pinned scripture.

Offline: a tiny database stands in for the pin and a fake fetcher for the origins.
"""
import contextlib
import email.message
import importlib.util
import io
import sqlite3
import tempfile
import unittest
import urllib.error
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
        problems, unchecked = dc.run(self.db, ["https://origin.test"], sample=10, n_angs=0, seed=7, fetch=fetch)
        self.assertEqual(unchecked, [])
        return problems

    def exit_code(self, *results):
        with mock.patch.object(dc, "run", return_value=results), contextlib.redirect_stdout(io.StringIO()):
            return dc.main(["--origin", "https://origin.test", "--seed", "7"])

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

    def test_unreachable_origin_is_unchecked_not_different(self):
        def down(url):
            raise dc.Unreachable("connection refused")
        problems, unchecked = dc.run(self.db, ["https://origin.test"], sample=10, n_angs=0, seed=7, fetch=down)
        self.assertEqual(problems, [])
        self.assertEqual(unchecked, ["https://origin.test: could not be checked: connection refused"])

    def test_a_difference_survives_a_later_rate_limit(self):
        serve = _server(ROWS, alter=(2, "gurmukhi", "x"))

        def flaky(url):
            if "/api/ang/" in url:
                raise dc.Unreachable("429")
            return serve(url)
        problems, unchecked = dc.run(self.db, ["https://origin.test"], sample=10, n_angs=0, seed=7, fetch=flaky)
        self.assertEqual((len(problems), len(unchecked)), (1, 1))

    def test_any_other_error_is_a_difference(self):
        def gone(url):
            raise urllib.error.HTTPError(url, 404, "Not Found", None, None)
        self.assertEqual(len(self.run_canary(gone)), 1)

    def test_exit_codes(self):
        self.assertEqual(self.exit_code([], []), 0)
        self.assertEqual(self.exit_code(["differs"], []), 1)
        self.assertEqual(self.exit_code(["differs"], ["429"]), 1)   # a difference always wins
        self.assertEqual(self.exit_code([], ["429"]), 3)

    def test_anchor_angs_are_always_checked(self):
        seen = []

        def spy(url):
            seen.append(url)
            return _server(ROWS)(url)
        self.run_canary(spy)
        for ang in (1, 712, 1430):
            self.assertIn(f"https://origin.test/api/ang/{ang}", seen)


class Retries(unittest.TestCase):
    """get_json against a fake network: how long it waits, and how it gives up."""

    def get(self, *answers):
        with mock.patch.object(dc.urllib.request, "urlopen", side_effect=answers), \
                mock.patch.object(dc.time, "sleep") as sleep:
            try:
                result = dc.get_json("https://origin.test/api/lines?ids=1")
            except Exception as e:
                result = e
        return result, [c.args[0] for c in sleep.call_args_list]

    @staticmethod
    def http(code, retry_after=None):
        headers = email.message.Message()
        if retry_after:
            headers["Retry-After"] = retry_after
        return urllib.error.HTTPError("https://origin.test", code, "no", headers, None)

    def test_a_rate_limit_is_waited_out(self):
        result, waits = self.get(self.http(429), self.http(429), io.BytesIO(b'{"lines": []}'))
        self.assertEqual((result, waits), ({"lines": []}, [20, 40]))

    def test_retry_after_is_honoured_and_capped(self):
        ok = io.BytesIO(b"{}")
        self.assertEqual(self.get(self.http(429, "60"), self.http(429, "9999"), ok)[1], [60, 120])

    def test_giving_up_says_why(self):
        result, waits = self.get(*[self.http(429)] * dc.RETRIES)
        self.assertIsInstance(result, dc.Unreachable)
        self.assertIn("429", str(result))
        self.assertEqual(waits, [20, 40, 80])                       # no wait after the last attempt

    def test_a_server_error_is_retried_quickly(self):
        self.assertEqual(self.get(self.http(503), io.BytesIO(b"{}")), ({}, [3]))

    def test_a_client_error_is_not_retried(self):
        result, waits = self.get(self.http(404))
        self.assertEqual((result.code, waits), (404, []))


if __name__ == "__main__":
    unittest.main()
