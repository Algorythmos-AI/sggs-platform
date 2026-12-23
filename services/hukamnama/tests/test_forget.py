"""Turning the notification off (or any other removal of a device) leaves no copy of its token,
keeps the day's counts, and never makes a day arrive twice. No scripture DB or push deps needed."""
import logging
import sqlite3
import tempfile
import unittest
from datetime import date, timedelta
from unittest import mock

from hukamnama import __main__ as cli
from hukamnama.store import Store
from tests.helpers import utc

DAY = date(2026, 11, 9)
NOW = utc(2026, 11, 9, 1, 0)
A, B, C = ("a1" * 32, "b2" * 32, "c3" * 32)


class ForgetTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = f"{self.tmp.name}/state.sqlite"
        self.store = Store(self.path)

    def put(self, tok, now=NOW, replaces=None):
        return self.store.put_device(tok, "production", "asap", None, None, now, replaces)

    def had(self, tok, day=DAY, state="sent", status="200"):
        self.store.enqueue(day, [tok], NOW)
        self.store.finish_send(tok, day.isoformat(), state, status, NOW)

    def dump(self):
        con = sqlite3.connect(self.path)
        try:
            return "\n".join(con.iterdump())
        finally:
            con.close()

    def rows(self):
        return self.store._x("SELECT token, amritsar_date, state, last_status FROM sends ORDER BY 1, 2")

    def orphan(self, tok, day, state="sent"):
        """A row as older versions left it: the token of a device that is gone."""
        self.store._x("INSERT INTO sends (token, amritsar_date, state, next_at, updated_at) VALUES (?,?,?,?,?)",
                      (tok, day.isoformat(), state, NOW.isoformat(), NOW.isoformat()))

    def test_opt_out_removes_every_copy_and_keeps_the_counts(self):
        self.put(A)
        self.put(B)
        for d in (DAY - timedelta(days=30), DAY - timedelta(days=1), DAY):
            self.had(A, d)
        self.had(B, state="failed", status="400 PayloadEmpty")
        before = self.store.send_stats(DAY)
        self.assertTrue(self.store.delete_device(A, NOW))
        self.assertNotIn(A, self.dump())
        self.assertIn(B, self.dump())
        self.assertEqual(self.store.send_stats(DAY), before)
        self.assertEqual(len({t for t, *_ in self.rows() if t != B}), 3)       # no two days share a stand-in
        self.assertFalse(self.store.delete_device(A, NOW))                    # again: already gone

    def test_every_state_is_forgotten(self):
        for state in ("queued", "inflight", "sent", "failed", "suspect", "gone"):
            with self.subTest(state):
                self.put(A)
                self.store._x("DELETE FROM sends")
                self.had(A, state=state)
                self.store.delete_device(A, NOW)
                self.assertNotIn(A, self.dump())

    def test_off_and_on_again_remembers_todays_push(self):
        self.put(A)
        self.had(A)
        self.store.delete_device(A, NOW)
        self.put(A, NOW + timedelta(hours=1))
        self.assertEqual(self.store.send(A, DAY)["state"], "sent")
        self.assertEqual(self.store.enqueue(DAY, [A], NOW), 0)
        self.assertEqual(self.store.send_stats(DAY), {"sent": 1})

    def test_a_different_phone_recalls_nothing(self):
        self.put(A)
        self.had(A)
        self.store.delete_device(A, NOW)
        self.put(B)
        self.assertIsNone(self.store.send(B, DAY))

    def test_a_gone_day_comes_back_as_failed(self):
        """Otherwise settling the day would delete the phone that has just registered again."""
        self.put(A)
        self.had(A, state="gone", status="410 Unregistered")
        self.store.delete_device(A, NOW)
        self.put(A)
        self.assertEqual(self.store.send(A, DAY)["state"], "failed")

    def test_rotation_leaves_no_old_token_even_when_both_had_the_day(self):
        self.put(A)
        self.put(B)
        self.had(A)
        self.had(B)
        self.had(A, DAY - timedelta(days=1))
        self.put(B, replaces=A)
        self.assertNotIn(A, self.dump())
        self.assertEqual(self.store.send(B, DAY - timedelta(days=1))["state"], "sent")
        self.assertEqual(self.store.send_stats(DAY), {"sent": 2})

    def test_rotation_while_off_remembers_todays_push(self):
        self.put(A)
        self.had(A)
        self.store.delete_device(A, NOW)
        self.put(B, replaces=A)
        self.assertEqual(self.store.send(B, DAY)["state"], "sent")
        self.assertNotIn(A, self.dump())

    def in_flight_then_off(self):
        self.put(A)
        self.store.enqueue(DAY, [A], NOW)
        self.assertEqual(len(self.store.claim_due(NOW, 10, NOW)), 1)
        self.store.delete_device(A, NOW)
        self.assertEqual(self.store.claim_due(NOW + timedelta(hours=1), 10, NOW + timedelta(hours=1)), [])

    def test_in_flight_when_turned_off(self):
        self.in_flight_then_off()
        self.store.finish_send(A, DAY.isoformat(), "sent", "200", NOW)
        self.assertNotIn(A, self.dump())
        self.assertEqual(self.store.send_stats(DAY), {"sent": 1})
        self.put(A)
        self.assertEqual(self.store.send(A, DAY)["state"], "sent")

    def test_in_flight_when_turned_off_is_never_retried(self):
        self.in_flight_then_off()
        self.store.finish_send(A, DAY.isoformat(), "queued", "503", NOW, NOW)
        self.assertEqual(self.rows(), [])

    def test_in_flight_when_turned_off_during_a_pause(self):
        self.in_flight_then_off()
        self.store.defer_send(A, DAY.isoformat(), "stopped", NOW, NOW)
        self.assertEqual(self.rows(), [])

    def test_in_flight_off_and_on_before_the_answer(self):
        self.in_flight_then_off()
        self.put(A)
        self.store.finish_send(A, DAY.isoformat(), "sent", "200", NOW)
        self.assertEqual(self.store.send(A, DAY)["state"], "sent")
        self.assertEqual(self.store.send_stats(DAY), {"sent": 1})

    def test_a_token_removed_after_it_was_listed_is_not_queued(self):
        self.put(A)
        self.put(B)
        self.store.delete_device(A, NOW)                                      # between due_tokens and enqueue
        self.assertEqual(self.store.enqueue(DAY, [A, B], NOW), 1)
        self.assertNotIn(A, self.dump())

    def test_pruning_forgets_the_token(self):
        self.put(A, NOW - timedelta(days=200))
        self.had(A, DAY - timedelta(days=199))
        self.put(B)
        self.assertEqual(self.store.prune_devices(NOW - timedelta(days=180), NOW), 1)
        self.assertNotIn(A, self.dump())
        self.assertIsNotNone(self.store.device(B))

    def test_resend_leaves_removed_devices_alone(self):
        self.put(A)
        self.put(B)
        self.had(A)
        self.had(B)
        self.store.delete_device(A, NOW)
        self.assertEqual(self.store.requeue_day(DAY, NOW), 1)
        self.assertEqual(self.store.send_stats(DAY), {"queued": 1, "sent": 1})

    def test_old_rows_are_cleaned_once_and_survive_a_restart(self):
        self.put(B)
        self.had(B)
        self.orphan(A, DAY - timedelta(days=60))
        self.orphan(A, DAY)
        self.orphan(C, DAY - timedelta(days=60), "inflight")
        self.orphan(C, DAY, "queued")
        store = Store(self.path)                                              # the restart
        self.assertEqual(store.forget_removed_devices(NOW), 2)
        after = self.rows()
        self.assertNotIn(A, self.dump())
        self.assertNotIn(C, self.dump())
        self.assertEqual(store.send(B, DAY)["state"], "sent")
        self.assertEqual(store.send_stats(DAY), {"sent": 2})
        self.assertEqual(store.forget_removed_devices(NOW), 0)
        self.assertEqual(self.rows(), after)

    def test_a_day_mark_becomes_random_after_two_days(self):
        self.put(A)
        self.had(A)
        self.store.delete_device(A, NOW)
        mark = self.rows()[0][0]
        self.store.forget_removed_devices(NOW + timedelta(days=2))
        self.assertEqual(self.rows()[0][0], mark)
        self.store.forget_removed_devices(NOW + timedelta(days=3))
        self.assertTrue(self.rows()[0][0].startswith("anon:"))
        self.assertEqual(self.store.send_stats(DAY), {"sent": 1})

    def test_a_failed_removal_changes_nothing(self):
        self.put(A)
        self.had(A)
        with mock.patch.object(Store, "_forget", side_effect=RuntimeError), self.assertRaises(RuntimeError):
            self.store.delete_device(A, NOW)
        self.assertIsNotNone(self.store.device(A))

    def test_the_http_client_never_logs_the_token_url(self):
        """httpx logs request URLs at INFO, and an APNs URL ends in the token."""
        log = logging.getLogger("httpx")
        self.addCleanup(log.setLevel, log.level)
        log.setLevel(logging.NOTSET)
        with mock.patch.object(logging, "basicConfig"), \
                mock.patch.object(cli, "open_ro", side_effect=InterruptedError), self.assertRaises(InterruptedError):
            cli.main(["--state", self.path, "repin"])
        self.assertFalse(log.isEnabledFor(logging.INFO))


if __name__ == "__main__":
    unittest.main()
