"""The day's recording (audio.py). No test contacts SGPC and no SGPC audio is in the repository:
every file is synthesised here, frame by frame."""
import io
import json
import os
import tempfile
import threading
import unittest
import urllib.error
from datetime import date, timedelta
from email.message import Message
from unittest import mock

from hukamnama import __main__ as cli
from hukamnama import audio as mod
from hukamnama.audio import (INDEX, PREFIX, Audio, Head, Limits, Refused, Source, audio_url, check, from_env,
                             mp3_seconds)
from hukamnama.alerts import NtfyAlerts
from hukamnama.corpus import Resolution, open_ro, resolution_for_range, scripture_sha256
from hukamnama.public import DirSink, Publisher
from hukamnama.r2 import CONTENT_TYPE as JSON_TYPE
from hukamnama.r2 import FILE_TIMEOUT, TIMEOUT, MultiSink
from hukamnama.store import Store
from tests.helpers import DB, needs_db, utc
from tests.test_r2 import Opener, sink

DAY, PREV = date(2026, 12, 24), date(2026, 12, 23)
T = utc(2026, 12, 24, 0, 25)                                    # 05:55 IST, just after publication
SMALL = Limits(min_bytes=1000, max_bytes=200_000, min_seconds=1, max_seconds=20)
RES = Resolution(ang=733, first_line_id=1, last_line_id=2, comp_id=1, opening_line_id=1, opening_gurmukhi="x",
                 opening_translit="x", range_sha256="0" * 64, line_count=2, heading_included=False)


def mp3(frames=100, fill=0x55, header=b"\xff\xfb\x70\x00"):
    """``frames`` MPEG-1 layer III frames of 96 kbit/s at 44.1 kHz (313 bytes, 26.1 ms each)."""
    return (header + bytes([fill]) * 309) * frames


class FakeSource:
    def __init__(self):
        self.files, self.calls, self.fail = {}, [], None

    def put(self, day, body, modified=None, etag=None):
        self.files[audio_url(day)] = (body, modified, etag)

    def _head(self, url):
        body, modified, etag = self.files[url]
        return Head(len(body), modified, etag)

    def head(self, url):
        self.calls.append(("HEAD", url))
        if self.fail:
            raise self.fail
        return self._head(url) if url in self.files else None

    def get(self, url, max_bytes):
        self.calls.append(("GET", url))
        return self._head(url), self.files[url][0]


class Mp3Tests(unittest.TestCase):
    def test_the_length_is_counted_from_the_frames(self):
        self.assertAlmostEqual(mp3_seconds(mp3(1000)), 1000 * 1152 / 44100, places=6)
        self.assertAlmostEqual(mp3_seconds(b"\xff\xf3\x40\x00" * 1 + b"\0" * 204), 576 / 22050, places=6)     # MPEG-2

    def test_tags_are_skipped(self):
        id3 = b"ID3\x04\x00\x00\x00\x00\x02\x00" + b"\xff" * 256
        self.assertAlmostEqual(mp3_seconds(id3 + mp3(100) + b"TAG" + b"\0" * 125), mp3_seconds(mp3(100)))

    def test_what_is_not_audio_is_refused(self):
        page = b"<!doctype html><html><body>Not found</body></html>" * 400
        for bad in (b"", page, b"\0" * 50_000, mp3(20) + page, b"\xff" * 50_000):
            with self.assertRaises(Refused):
                mp3_seconds(bad)

    def test_size_and_length_limits(self):
        self.assertEqual(check(mp3(100), SMALL), 3)
        for bad in (mp3(2), mp3(700), mp3(10)):                 # too small, too large, under a second
            with self.assertRaises(Refused):
                check(bad, SMALL)

    def test_todays_real_file_would_be_inside_the_limits(self):
        lim = Limits()                                           # 24 Dec 2026: 3,551,921 bytes, 296 s
        self.assertTrue(lim.min_bytes < 2_500_000 and 9_400_000 < lim.max_bytes)
        self.assertTrue(lim.min_seconds < 296 < lim.max_seconds)


class Answer(io.BytesIO):
    def __init__(self, body=b"", status=200, **headers):
        super().__init__(body)
        self.status, self.headers = status, Message()
        for k, v in {"Content_Type": "audio/mpeg", "Content_Length": str(len(body)), **headers}.items():
            self.headers[k.replace("_", "-")] = v


class SourceTests(unittest.TestCase):
    def source(self, answer):
        self.requests = []

        class Open:
            def open(_, req, timeout=None):
                self.requests.append(req)
                if isinstance(answer, Exception):
                    raise answer
                return answer
        return Source(Open())

    def test_the_address_is_the_days_own_recording(self):
        self.assertEqual(audio_url(date(2026, 1, 5)), "https://hs.sgpc.net/hukamnamaaudio/SGPCNET050126.mp3")

    def test_it_says_who_it_is(self):
        s = self.source(Answer(mp3(5), Last_Modified="Thu, 24 Dec 2026 00:29:16 GMT", ETag='"a"'))
        h = s.head(audio_url(DAY))
        self.assertEqual((h.length, h.modified, h.etag), (5 * 313, utc(2026, 12, 24, 0, 29, 16), '"a"'))
        self.assertIn("GurbaniSoul-Hukamnama", self.requests[0].get_header("User-agent"))
        self.assertEqual(self.requests[0].get_method(), "HEAD")

    def test_not_there_yet_is_not_an_error(self):
        self.assertIsNone(self.source(urllib.error.HTTPError("u", 404, "", {}, None)).head("u://x"))
        for code in (302, 403, 500):                              # a redirect is refused, not followed
            with self.assertRaises(OSError):
                self.source(urllib.error.HTTPError("u", code, "", {}, None)).head("u://x")

    def test_a_page_a_short_read_and_an_endless_file_are_not_recordings(self):
        with self.assertRaises(Refused):
            self.source(Answer(b"<html>", Content_Type="text/html; charset=utf-8")).get("u://x", 1000)
        with self.assertRaises(OSError):
            self.source(Answer(mp3(5), Content_Length="99999")).get("u://x", 100_000)
        with self.assertRaises(Refused):
            self.source(Answer(mp3(700))).get("u://x", 100_000)
        times = iter([T, T + timedelta(minutes=5)])
        with self.assertRaises(OSError):
            self.source(Answer(mp3(5))).get("u://x", 100_000, now=lambda: next(times))


class KeeperTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = Store(f"{self.tmp.name}/state.sqlite")
        self.sink = DirSink(f"{self.tmp.name}/public")
        self.source, self.alerts = FakeSource(), []
        self.publish(DAY)

    def publish(self, day):
        self.store.publish(day, RES, "f" * 64, T, "auto")

    def keeper(self, enabled=True):
        return Audio(self.store, self.sink, enabled, source=self.source, limits=SMALL,
                     alert=lambda d, k, x: self.alerts.append((d, k)))

    def index(self):
        with open(f"{self.sink.root}/{INDEX}", encoding="utf-8") as f:
            return json.load(f)

    def files(self):
        d = f"{self.sink.root}/{PREFIX}"
        return sorted(x for x in os.listdir(d) if x.endswith(".mp3")) if os.path.isdir(d) else []

    def run_minutes(self, keeper, minutes, start=T):
        return [keeper.tick(start + timedelta(minutes=m)) for m in range(minutes)]

    def stored(self, body=None):
        self.source.put(DAY, body or mp3(), modified=T - timedelta(hours=1))
        k = self.keeper()
        self.assertEqual(k.tick(T), "stored")
        return k

    # -- the ordinary morning
    def test_the_recording_arrives_after_the_text(self):
        k = self.keeper()
        self.assertEqual(k.tick(T), "missing")
        self.assertEqual(k.tick(T + timedelta(minutes=1)), "idle")               # not asked again at once
        up = T + timedelta(minutes=4)
        self.source.put(DAY, mp3(), modified=up)
        did = self.run_minutes(k, 12, start=up)
        self.assertEqual([d for d in did if d != "idle"][:2], ["settling", "stored"])
        e = self.index()["days"][DAY.isoformat()]
        self.assertEqual((e["bytes"], e["seconds"], e["source_url"]), (31300, 3, audio_url(DAY)))
        self.assertEqual(self.files(), [e["file"]])
        self.assertRegex(e["file"], r"^2026-12-24-[0-9a-f]{16}\.mp3$")
        with open(f"{self.sink.root}/{PREFIX}{e['file']}", "rb") as f:
            self.assertEqual(f.read(), mp3())                                     # byte for byte
        self.assertEqual(self.alerts, [])

    def test_a_file_still_uploading_is_not_taken(self):
        k = self.keeper()
        for m in range(0, 12, 3):                                                 # it grows at every look
            now = T + timedelta(minutes=m)
            self.source.put(DAY, mp3(40 + m), modified=now)
            self.assertEqual(k.tick(now), "settling")
        self.assertEqual([c for c in self.source.calls if c[0] == "GET"], [])

    def test_a_kept_recording_is_only_looked_at_not_downloaded_again(self):
        k = self.stored()
        self.run_minutes(k, 60 * 24 * 4 // 5, start=T)                            # about 19 hours
        self.assertEqual(sum(c[0] == "GET" for c in self.source.calls), 1)
        self.assertLess(len(self.source.calls), 45)

    def test_the_looking_stops_after_two_more_days(self):
        k = self.stored()
        for h in range(24 * 6):
            k.tick(T + timedelta(hours=h))
        n = len(self.source.calls)
        for h in range(24 * 6, 24 * 12):
            k.tick(T + timedelta(hours=h))
        self.assertEqual(len(self.source.calls), n)

    def test_sgpc_replacing_the_file_replaces_ours_and_keeps_the_old_one_playable(self):
        k = self.stored()
        was = self.index()["days"][DAY.isoformat()]["file"]
        self.source.put(DAY, mp3(fill=0x66), modified=T + timedelta(minutes=20))
        self.run_minutes(k, 90, start=T + timedelta(minutes=20))
        e = self.index()["days"][DAY.isoformat()]
        self.assertNotEqual(e["file"], was)
        self.assertEqual([p["file"] for p in e["previous"]], [was])
        self.assertEqual(len(self.files()), 2)

    # -- what is refused
    def test_a_bad_file_is_refused_once_not_downloaded_every_time(self):
        self.source.put(DAY, b"<html>" * 5000, modified=T - timedelta(hours=1))
        k = self.keeper()
        self.assertEqual(k.tick(T), "refused")
        self.run_minutes(k, 60)
        self.assertEqual(sum(c[0] == "GET" for c in self.source.calls), 1)
        self.assertEqual(self.alerts, [(DAY.isoformat(), "audio_refused")])
        self.assertEqual((self.index()["days"], self.files()), ({}, []))
        self.source.put(DAY, mp3(), modified=T + timedelta(minutes=30))           # then SGPC fixes it
        self.assertIn("stored", self.run_minutes(k, 30, start=T + timedelta(minutes=61)))

    def test_yesterdays_recording_under_todays_name_is_refused(self):
        self.publish(PREV)
        for d in (PREV, DAY):
            self.source.put(d, mp3(), modified=T - timedelta(hours=2))
        k = self.keeper()
        self.assertEqual(k.tick(T), "stored")                                     # today's is asked for first …
        self.assertIn("refused", self.run_minutes(k, 3, start=T + timedelta(minutes=1)))     # … then its twin
        self.assertEqual(self.index()["days"], {})                                # and neither can be trusted
        self.run_minutes(k, 60, start=T + timedelta(minutes=5))
        self.assertEqual(sum(c[0] == "GET" for c in self.source.calls), 2)
        self.assertIn("identical to the recording of 2026-12-24", self.store._x(
            "SELECT note FROM audio_days WHERE day = ?", (PREV.isoformat(),))[0][0])
        self.assertEqual(self.alerts, [(DAY.isoformat(), "audio_refused")])       # today rings; an older day never

    def test_a_recording_first_filed_under_the_wrong_day_still_reaches_its_own(self):
        """Only what another day serves now counts as its recording, not a file since replaced or hidden."""
        for how in ("replaced", "hidden"):
            with self.subTest(how):
                self.setUp()
                self.publish(PREV)
                self.source.put(PREV, mp3(fill=7), modified=T - timedelta(days=1))
                k = self.keeper()
                self.run_minutes(k, 2)                                            # PREV holds DAY's recording
                if how == "replaced":
                    self.source.put(PREV, mp3(fill=8), modified=T - timedelta(hours=2))
                    k._set(PREV.isoformat(), next_at=T.isoformat())
                    self.run_minutes(k, 2, start=T + timedelta(minutes=2))
                else:
                    k.hide(PREV, T, "owner", "it is the next day's")
                self.source.put(DAY, mp3(fill=7), modified=T - timedelta(hours=1))
                self.run_minutes(k, 5, start=T + timedelta(minutes=5))
                self.assertIn(DAY.isoformat(), self.index()["days"])

    def test_a_stale_file_in_the_morning_does_not_cost_yesterday_its_own(self):
        self.store.hold(DAY, T, "owner", "later", overwrite=True)
        self.publish(PREV)
        self.source.put(PREV, mp3(), modified=T - timedelta(days=1))
        k = self.keeper()
        k.tick(T)
        self.store.publish(DAY, RES, "f" * 64, T, "owner", overwrite=True)
        self.source.put(DAY, mp3(), modified=T - timedelta(hours=1))
        self.assertEqual(k.tick(T + timedelta(minutes=1)), "refused")
        self.assertEqual(list(self.index()["days"]), [PREV.isoformat()])

    def test_errors_are_retried_and_a_day_with_none_says_so_once(self):
        k = self.keeper()
        self.source.fail = OSError("HTTP 500")
        self.assertEqual(k.tick(T), "error")
        self.source.fail = None
        for h in range(0, 18):
            k.tick(T + timedelta(hours=h))
        self.assertEqual(self.alerts, [(DAY.isoformat(), "audio_missing")])

    def test_a_failed_write_is_retried_and_never_listed(self):
        self.source.put(DAY, mp3(), modified=T - timedelta(hours=1))
        k = self.keeper()
        with mock.patch.object(self.sink, "put_file", side_effect=OSError("R2 PUT: HTTP 500")):
            self.assertEqual(k.tick(T), "error")
        self.assertEqual(self.index()["days"], {})
        self.assertIn("stored", self.run_minutes(k, 5, start=T + timedelta(minutes=1)))

    def test_a_failed_index_write_is_retried(self):
        self.source.put(DAY, mp3(), modified=T - timedelta(hours=1))
        k, put = self.keeper(), self.sink.put

        def no_index(key, body):
            if key == INDEX:
                raise OSError("R2 PUT: HTTP 500")
            put(key, body)
        with mock.patch.object(self.sink, "put", side_effect=no_index), self.assertRaises(OSError):
            k.tick(T)
        self.assertEqual(len(self.files()), 1)
        k.tick(T + timedelta(minutes=1))
        self.assertEqual(list(self.index()["days"]), [DAY.isoformat()])

    # -- which days
    def test_only_published_days_newest_first_one_per_tick(self):
        days = [DAY - timedelta(days=n) for n in range(5)]
        for n, d in enumerate(days):
            self.source.put(d, mp3(fill=n + 1), modified=T - timedelta(days=1))
            if n != 2:
                self.publish(d)
        self.store.hold(days[2], T, "auto", "held")
        self.run_minutes(self.keeper(), 6)
        got = [u for m, u in self.source.calls if m == "GET"]
        self.assertEqual(got, [audio_url(d) for d in days if d != days[2]])
        self.assertNotIn(days[2].isoformat(), self.index()["days"])

    def test_an_old_day_without_a_recording_is_given_up(self):
        old = DAY - timedelta(days=20)
        self.publish(old)
        k = self.keeper()
        for d in range(12):
            for m in range(3):
                k.tick(T + timedelta(days=d, minutes=m))
        self.assertEqual(sum(u == audio_url(old) for _, u in self.source.calls), mod.OLD_TRIES)

    def test_a_day_held_later_loses_its_recording(self):
        k = self.stored()
        self.store.hold(DAY, T, "owner", "wrong", overwrite=True)
        k.tick(T + timedelta(minutes=1))
        self.assertEqual(self.index()["days"], {})

    # -- off, paused, withdrawn
    def test_off_from_the_start_touches_nothing(self):
        self.assertEqual(self.keeper(enabled=False).tick(T), "off")
        self.assertEqual(self.source.calls, [])
        self.assertFalse(os.path.exists(f"{self.sink.root}/{INDEX}"))

    def test_turning_it_off_withdraws_every_recording(self):
        self.stored()
        off = self.keeper(enabled=False)                                          # the restarted service
        n = len(self.source.calls)
        off.tick(T + timedelta(minutes=5))
        self.assertEqual(self.index(), {"enabled": False, "days": {}})
        self.assertEqual(len(self.source.calls), n)
        self.keeper().tick(T + timedelta(minutes=6))                              # and on again, without a download
        self.assertEqual(list(self.index()["days"]), [DAY.isoformat()])

    def test_a_withdrawal_that_fails_to_write_is_tried_again(self):
        self.stored()
        off = self.keeper(enabled=False)
        with mock.patch.object(self.sink, "put", side_effect=OSError("down")), self.assertRaises(OSError):
            off.tick(T)
        off.tick(T)
        self.assertFalse(self.index()["enabled"])

    def test_a_pause_withdraws_and_a_resume_restores(self):
        k = self.stored()
        self.store.pause(T, "owner", "test")
        self.assertEqual(k.tick(T + timedelta(minutes=1)), "off")
        self.assertEqual(self.index(), {"enabled": False, "days": {}})
        self.store.resume(T, "owner", "test")
        k.tick(T + timedelta(minutes=2))
        self.assertTrue(self.index()["enabled"])

    def test_delete_all_removes_every_file_ever_written(self):
        k = self.stored()
        self.source.put(DAY, mp3(fill=0x66), modified=T + timedelta(minutes=20))
        self.run_minutes(k, 90, start=T + timedelta(minutes=20))
        self.assertEqual(len(self.files()), 2)
        with self.assertRaises(ValueError):
            k.delete_all(T, "owner", "test")                                      # refused while it is on
        self.assertEqual(self.keeper(enabled=False).delete_all(T, "owner", "asked to"), 2)
        self.assertEqual((self.files(), self.index()["enabled"]), ([], False))

    def test_hide_withdraws_one_day_until_it_is_shown(self):
        self.publish(PREV)
        self.source.put(PREV, mp3(fill=9), modified=T - timedelta(days=1))
        k = self.stored()
        self.run_minutes(k, 2, start=T + timedelta(minutes=1))
        self.assertEqual(len(self.files()), 2)
        self.assertEqual(self.keeper().hide(DAY, T, "owner", "wrong recording"), 1)      # the owner's own process
        self.assertEqual(list(self.index()["days"]), [PREV.isoformat()])
        self.run_minutes(k, 30, start=T + timedelta(minutes=5))
        self.assertEqual(list(self.index()["days"]), [PREV.isoformat()])
        k.show(DAY, T, "owner", "it was right")
        self.run_minutes(k, 3, start=T + timedelta(minutes=40))
        self.assertEqual(sorted(self.index()["days"]), [PREV.isoformat(), DAY.isoformat()])

    def test_a_day_hidden_while_it_downloads_is_not_served(self):
        self.source.put(DAY, mp3(), modified=T - timedelta(hours=1))
        k, get = self.keeper(), self.source.get

        def slow(url, n):
            self.keeper().hide(DAY, T, "owner", "no")
            return get(url, n)
        self.source.get = slow
        self.assertEqual(k.tick(T), "hidden")
        self.assertEqual((self.files(), self.index()["days"]), ([], {}))

    # -- it can never hurt the service
    def test_the_loop_survives_anything(self):
        k, stop, seen = self.keeper(), threading.Event(), []

        def boom(now):
            seen.append(now)
            if len(seen) == 3:
                stop.set()
            raise RuntimeError("bug")
        k.tick = boom
        with self.assertLogs("hukamnama", "ERROR"):
            k.loop(stop, every=0)
        self.assertEqual(len(seen), 3)

    @needs_db
    def test_it_shares_a_store_and_a_bucket_with_the_real_publisher(self):
        """Neither deletes, rewrites or purges the other's, through a pause and a resume."""
        con = open_ro(DB)
        self.addCleanup(con.close)
        fp = scripture_sha256(con)
        res = resolution_for_range(con, 29237, 29247)
        self.store.publish(DAY, res, fp, T, "owner", overwrite=True)
        publisher = Publisher(self.store, con, fp, self.sink)
        k = self.stored()
        publisher.sync()
        day_file = f"{self.sink.root}/v1/hukamnama/{DAY.isoformat()}.json"
        with open(day_file, "rb") as f:
            text = f.read()
        index, files, digest = self.index(), self.files(), self.store.get_meta(mod.INDEX_META)
        self.assertEqual(list(index["days"]), [DAY.isoformat()])
        publisher.sync(force=True)
        self.assertEqual((self.index(), self.files(), self.store.get_meta(mod.INDEX_META)), (index, files, digest))
        self.store.pause(T, "owner", "test")
        publisher.sync(); k.tick(T)
        self.assertFalse(os.path.exists(day_file))
        self.assertEqual((self.index()["days"], self.files()), ({}, files))
        self.store.resume(T, "owner", "test")
        publisher.sync(); k.tick(T)
        self.assertEqual(self.index(), index)
        with open(day_file, "rb") as f:
            self.assertEqual(f.read(), text)

    def test_the_owners_phone_gets_the_alert(self):
        sent = []

        class Ok(io.BytesIO):
            status = 200
        hook = NtfyAlerts("https://ntfy.sh/" + "-".join(["hk", "a1b2c3d4e5f6g7h8"]), "staging",
                          opener=lambda req, timeout: sent.append(json.loads(req.data)) or Ok())
        self.source.put(DAY, b"<html>" * 5000, modified=T - timedelta(hours=1))
        Audio(self.store, self.sink, True, source=self.source, limits=SMALL, alert=hook).tick(T)
        self.assertEqual(len(sent), 1)
        self.assertIn("today's recording was refused", sent[0]["title"])
        self.assertIn("The Hukamnama itself is published", sent[0]["message"])
        self.assertEqual(sent[0]["priority"], 3)


class WiringTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = Store(f"{self.tmp.name}/state.sqlite")

    def test_off_unless_it_says_on(self):
        s = DirSink(f"{self.tmp.name}/p")
        for env in ({}, {"HUKAMNAMA_AUDIO": ""}, {"HUKAMNAMA_AUDIO": "off"}):
            self.assertFalse(from_env(env, self.store, s).enabled)
        self.assertTrue(from_env({"HUKAMNAMA_AUDIO": "on"}, self.store, s).enabled)
        self.assertIsNone(from_env({}, self.store, None))
        for env, where in (({"HUKAMNAMA_AUDIO": "yes"}, s), ({"HUKAMNAMA_AUDIO": "on"}, None)):
            with self.assertRaises(ValueError):
                from_env(env, self.store, where)

    def test_the_bucket_gets_the_right_type_and_the_day_files_keep_theirs(self):
        o = Opener()
        MultiSink(sink(o)).put_file(PREFIX + "x.mp3", mp3(2), "audio/mpeg")
        sink(o).put("v1/hukamnama/index.json", b"{}")
        self.assertEqual([(r.get_header("Content-type"), t) for r, t in o.requests],
                         [("audio/mpeg", FILE_TIMEOUT), (JSON_TYPE, TIMEOUT)])

    def test_the_owner_commands_need_a_name_and_a_reason(self):
        args = mock.Mock(action="hide", date="2026-12-24", by=None, reason=None)
        with mock.patch.dict(os.environ, {"HUKAMNAMA_PUBLIC_DIR": f"{self.tmp.name}/p"}), \
                mock.patch("sys.stderr", io.StringIO()) as err:
            self.assertEqual(cli._audio(args, self.store, None, "f" * 64, T), 2)
            self.assertIn("--by and --reason", err.getvalue())
            args.by, args.reason = "owner", "test"
            with mock.patch("sys.stdout", io.StringIO()) as out:
                self.assertEqual(cli._audio(args, self.store, None, "f" * 64, T), 0)
            self.assertEqual(json.loads(out.getvalue()), {"day": "2026-12-24", "deleted": 0})
