"""Durable state (SQLite, WAL, synchronous=FULL). The scripture DB is never written; this is a
separate file holding only decisions, observations, alerts and the audit trail."""
from __future__ import annotations

import hashlib
import json
import random
import sqlite3
import threading
from contextlib import contextmanager
from dataclasses import asdict
from datetime import date, datetime, timedelta, timezone

from .corpus import Resolution

SCHEMA = """
CREATE TABLE IF NOT EXISTS hukamnamas (
  amritsar_date TEXT PRIMARY KEY,
  status TEXT NOT NULL CHECK (status IN ('published','held')),
  resolution TEXT,                 -- JSON of corpus.Resolution (published only)
  scripture_sha256 TEXT,
  decided_at TEXT NOT NULL,
  decided_by TEXT NOT NULL,        -- 'auto' or the owner's name
  reason TEXT
);
CREATE TABLE IF NOT EXISTS observations (
  id INTEGER PRIMARY KEY,
  amritsar_date TEXT NOT NULL,
  source TEXT NOT NULL,
  observed_at TEXT NOT NULL,
  status TEXT NOT NULL,            -- candidate | parse_error | not_today | no_match | fetch_error
  cand_key TEXT, res_key TEXT, structure TEXT, detail TEXT
);
CREATE INDEX IF NOT EXISTS obs_day ON observations(amritsar_date, source, id);
CREATE TABLE IF NOT EXISTS alerts (
  id INTEGER PRIMARY KEY, at TEXT NOT NULL, amritsar_date TEXT NOT NULL, kind TEXT NOT NULL,
  detail TEXT, UNIQUE (amritsar_date, kind)
);
CREATE TABLE IF NOT EXISTS audit (
  id INTEGER PRIMARY KEY, at TEXT NOT NULL, actor TEXT NOT NULL, action TEXT NOT NULL,
  amritsar_date TEXT, detail TEXT
);
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
-- Push: one row per opted-in device. Only what sending needs: no account, zone name or IP.
CREATE TABLE IF NOT EXISTS devices (
  token TEXT PRIMARY KEY,          -- APNs device token (lowercase hex)
  env TEXT NOT NULL CHECK (env IN ('production','development')),
  mode TEXT NOT NULL CHECK (mode IN ('asap','scheduled')),
  schedule TEXT,                   -- JSON [{from_utc, slot_utc_min}] (scheduled only)
  scripture_sha256 TEXT,
  created_at TEXT NOT NULL,        -- first registration (a new device never gets an old push)
  registered_at TEXT NOT NULL,     -- last PUT or delivered push (a 410 older than this does not
                                   -- delete; 180 days without either prunes the row)
  suspect_days TEXT                -- JSON list of distinct Amritsar dates with BadDeviceToken
);
CREATE TABLE IF NOT EXISTS sends (
  token TEXT NOT NULL,             -- a registered device's token, or once the device is gone a
                                   -- stand-in: off:<one-way day mark>, then anon:<random> (_forget)
  amritsar_date TEXT NOT NULL,
  state TEXT NOT NULL CHECK (state IN ('queued','inflight','sent','failed','suspect','gone')),
  attempts INTEGER NOT NULL DEFAULT 0,
  last_status TEXT,
  next_at TEXT NOT NULL,           -- not before (backoff)
  updated_at TEXT NOT NULL,
  PRIMARY KEY (token, amritsar_date)
);
CREATE INDEX IF NOT EXISTS sends_due ON sends(state, next_at);
"""


CORRECTION = "correction:"          # meta key prefix: correction:<date> -> when, and the hashes before
PAUSED = "paused"                   # meta key: present while the owner has paused serving and sending
HELD_RANGE = "held_range:"          # meta key prefix: held_range:<date> -> the exact run a veto hold
                                    # had resolved (approve.py); never served, never a decision

OFF, ANON = "off:", "anon:"         # sends.token stand-ins for a device we no longer hold (_forget)
MARK_DAYS = 2                       # how long a day mark can still be recognised by its own token


def _iso(t: datetime) -> str:
    return t.astimezone(timezone.utc).isoformat(timespec="seconds")


def _mark(token: str, day: str) -> str:
    """The stand-in for ``token`` on one day. APNs tokens are random and at least 32 bytes, so it
    cannot be reversed or guessed; hashing the day in keeps two days from being linked."""
    return OFF + hashlib.sha256(f"{day}:{token}".encode()).hexdigest()


def _mark_cutoff(now: datetime) -> date:
    return now.astimezone(timezone.utc).date() - timedelta(days=MARK_DAYS)


class Store:
    def __init__(self, path: str) -> None:
        self._con = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self._lock = threading.Lock()
        with self._lock:
            self._con.execute("PRAGMA journal_mode=WAL")
            self._con.execute("PRAGMA synchronous=FULL")
            self._con.execute("PRAGMA secure_delete=ON")     # zeroes a removed token in the main file; the -wal
                                                             # keeps older pages until it is overwritten
            self._con.executescript(SCHEMA)

    def _x(self, sql: str, args: tuple = ()) -> list[tuple]:
        with self._lock:
            return self._con.execute(sql, args).fetchall()

    @contextmanager
    def _tx(self):
        """One write transaction under the lock: all of it, or none."""
        with self._lock:
            self._con.execute("BEGIN IMMEDIATE")
            try:
                yield self._con
                self._con.execute("COMMIT")
            except BaseException:
                self._con.execute("ROLLBACK")
                raise

    # -- decisions ---------------------------------------------------------------------------
    def decision(self, day: date) -> dict | None:
        rows = self._x("SELECT status, resolution, scripture_sha256, decided_at, decided_by, reason "
                       "FROM hukamnamas WHERE amritsar_date = ?", (day.isoformat(),))
        if not rows:
            return None
        s, res, fp, at, by, reason = rows[0]
        return {"amritsar_date": day.isoformat(), "status": s, "resolution": json.loads(res) if res else None,
                "scripture_sha256": fp, "decided_at": at, "decided_by": by, "reason": reason}

    def recent(self, limit: int) -> list[dict]:
        days = [r[0] for r in self._x("SELECT amritsar_date FROM hukamnamas WHERE status='published' "
                                      "ORDER BY amritsar_date DESC LIMIT ?", (limit,))]
        return [d for d in (self.decision(date.fromisoformat(x)) for x in days) if d]

    def published(self) -> list[dict]:
        """Every published day, oldest first (the public snapshot is built from this)."""
        days = [r[0] for r in self._x("SELECT amritsar_date FROM hukamnamas WHERE status='published' "
                                      "ORDER BY amritsar_date")]
        return [d for d in (self.decision(date.fromisoformat(x)) for x in days) if d]

    def publish(self, day: date, res: Resolution, fingerprint: str, now: datetime, by: str, *,
                reason: str | None = None, overwrite: bool = False) -> bool:
        """Record a published Hukamnama. Returns False when the day is already decided and
        ``overwrite`` is not set (an automatic publish never replaces an owner decision)."""
        verb = "INSERT OR REPLACE" if overwrite else "INSERT OR IGNORE"
        with self._lock:
            cur = self._con.execute(
                f"{verb} INTO hukamnamas VALUES (?, 'published', ?, ?, ?, ?, ?)",
                (day.isoformat(), json.dumps(asdict(res), ensure_ascii=False), fingerprint, _iso(now), by, reason))
            changed = cur.rowcount > 0
            if changed:
                self._con.execute("INSERT INTO audit (at, actor, action, amritsar_date, detail) VALUES (?,?,?,?,?)",
                                  (_iso(now), by, "publish", day.isoformat(), res.key()))
        return changed

    def hold(self, day: date, now: datetime, by: str, reason: str, *, overwrite: bool = False) -> bool:
        verb = "INSERT OR REPLACE" if overwrite else "INSERT OR IGNORE"
        with self._lock:
            cur = self._con.execute(f"{verb} INTO hukamnamas VALUES (?, 'held', NULL, NULL, ?, ?, ?)",
                                    (day.isoformat(), _iso(now), by, reason))
            changed = cur.rowcount > 0
            if changed:
                self._con.execute("INSERT INTO audit (at, actor, action, amritsar_date, detail) VALUES (?,?,?,?,?)",
                                  (_iso(now), by, "hold", day.isoformat(), reason))
        return changed

    def set_held_range(self, day: date, res: Resolution) -> None:
        """Keep the exact run hs.sgpc.net resolved to when the veto held the day, so the owner can
        approve exactly it from the alert. It is kept apart from ``hukamnamas.resolution`` so no
        reader of a decision (public snapshot, push, the watch) can ever mistake it for published."""
        self.set_meta(HELD_RANGE + day.isoformat(), json.dumps(
            {"first_line_id": res.first_line_id, "last_line_id": res.last_line_id, "range_sha256": res.range_sha256}))

    def held_range(self, day: date) -> dict | None:
        raw = self.get_meta(HELD_RANGE + day.isoformat())
        return json.loads(raw) if raw else None

    def publish_if_held(self, day: date, res: Resolution, fingerprint: str, now: datetime, by: str,
                        reason: str) -> bool:
        """Publish a day only while it is still an automatic hold (checked and written under one
        lock, so a concurrent ``approve`` or ``hold`` from the shell wins and this returns False)."""
        with self._lock:
            row = self._con.execute("SELECT status, decided_by FROM hukamnamas WHERE amritsar_date = ?",
                                    (day.isoformat(),)).fetchone()
            if row != ("held", "auto"):
                return False
            self._con.execute("INSERT OR REPLACE INTO hukamnamas VALUES (?, 'published', ?, ?, ?, ?, ?)",
                              (day.isoformat(), json.dumps(asdict(res), ensure_ascii=False), fingerprint,
                               _iso(now), by, reason))
            self._con.execute("INSERT INTO audit (at, actor, action, amritsar_date, detail) VALUES (?,?,?,?,?)",
                              (_iso(now), by, "publish", day.isoformat(), res.key()))
        return True

    def correct(self, day: date, res: Resolution, fingerprint: str, now: datetime, by: str, reason: str) -> bool:
        """Replace a published day's range with the right one. Returns False when the day is not
        published (use ``approve`` for a held or undecided day).

        The day keeps the time it was first published; when it was corrected, and the hash it had
        before, are kept beside it (``correction``) and written to the audit table. A second
        correction keeps the first record's original hash, so the trail always starts at what
        readers first saw."""
        with self._lock:
            row = self._con.execute("SELECT resolution FROM hukamnamas WHERE amritsar_date = ? AND status = 'published'",
                                    (day.isoformat(),)).fetchone()
            if not row:
                return False
            before = json.loads(row[0])["range_sha256"]
            key = CORRECTION + day.isoformat()
            old = self._con.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
            first = json.loads(old[0])["first_range_sha256"] if old else before
            self._con.execute("UPDATE hukamnamas SET resolution = ?, scripture_sha256 = ?, reason = ? WHERE amritsar_date = ?",
                              (json.dumps(asdict(res), ensure_ascii=False), fingerprint, reason, day.isoformat()))
            self._con.execute("INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)",
                              (key, json.dumps({"at": _iso(now), "first_range_sha256": first,
                                                "previous_range_sha256": before})))
            self._con.execute("INSERT INTO audit (at, actor, action, amritsar_date, detail) VALUES (?,?,?,?,?)",
                              (_iso(now), by, "correct", day.isoformat(), f"{before[:12]} -> {res.key()}: {reason}"))
        return True

    def repin(self, resolutions: dict[str, Resolution], fingerprint: str, now: datetime, was: str) -> None:
        """Move published days to a new corpus, all at once. The caller has proved that each day's
        lines are byte-identical there; only then may the fingerprint they are served under change."""
        with self._lock:
            for day, res in resolutions.items():
                self._con.execute("UPDATE hukamnamas SET resolution = ?, scripture_sha256 = ? "
                                  "WHERE amritsar_date = ? AND status = 'published'",
                                  (json.dumps(asdict(res), ensure_ascii=False), fingerprint, day))
            self._con.execute("INSERT OR REPLACE INTO meta (key, value) VALUES ('scripture_sha256', ?)", (fingerprint,))
            self._con.execute("INSERT INTO audit (at, actor, action, amritsar_date, detail) VALUES (?,?,?,?,?)",
                              (_iso(now), "service", "repin", None,
                               f"{was[:12]} -> {fingerprint[:12]}: {len(resolutions)} published day(s) proved unchanged"))

    def correction(self, day: date) -> dict | None:
        """When a published day was corrected and what it replaced, or None."""
        raw = self.get_meta(CORRECTION + day.isoformat())
        return json.loads(raw) if raw else None

    # -- the pause switch ----------------------------------------------------------------------
    def pause(self, now: datetime, by: str, reason: str) -> None:
        """Stop serving and sending, without a deploy. The poller keeps deciding days, so ``resume``
        restores everything at once."""
        self.set_meta(PAUSED, json.dumps({"at": _iso(now), "by": by, "reason": reason}))
        self.audit(now, by, "pause", None, reason)

    def resume(self, now: datetime, by: str, reason: str) -> bool:
        was = self.del_meta(PAUSED)
        if was:
            self.audit(now, by, "resume", None, reason)
        return was

    def paused(self) -> dict | None:
        raw = self.get_meta(PAUSED)
        return json.loads(raw) if raw else None

    # -- observations --------------------------------------------------------------------------
    def observe(self, day: date, source: str, now: datetime, status: str, *, cand_key: str | None = None,
                res_key: str | None = None, structure: str | None = None, detail: str | None = None) -> None:
        self._x("INSERT INTO observations (amritsar_date, source, observed_at, status, cand_key, res_key, structure, "
                "detail) VALUES (?,?,?,?,?,?,?,?)",
                (day.isoformat(), source, _iso(now), status, cand_key, res_key, structure, detail))

    def observations(self, day: date, source: str) -> list[dict]:
        rows = self._x("SELECT observed_at, status, cand_key, res_key, structure, detail FROM observations "
                       "WHERE amritsar_date = ? AND source = ? ORDER BY id", (day.isoformat(), source))
        return [{"at": datetime.fromisoformat(a), "status": s, "cand_key": c, "res_key": r, "structure": st,
                 "detail": d} for a, s, c, r, st, d in rows]

    def last_structure(self, source: str) -> str | None:
        rows = self._x("SELECT structure FROM observations WHERE source = ? AND structure IS NOT NULL "
                       "ORDER BY id DESC LIMIT 1", (source,))
        return rows[0][0] if rows else None

    # -- alerts / meta -------------------------------------------------------------------------
    def alert(self, day: date, kind: str, detail: str, now: datetime) -> bool:
        """One alert per (day, kind); returns True when it is new."""
        with self._lock:
            cur = self._con.execute("INSERT OR IGNORE INTO alerts (at, amritsar_date, kind, detail) VALUES (?,?,?,?)",
                                    (_iso(now), day.isoformat(), kind, detail))
            return cur.rowcount > 0

    def alerts(self, day: date) -> list[dict]:
        return [{"at": a, "kind": k, "detail": d} for a, k, d in
                self._x("SELECT at, kind, detail FROM alerts WHERE amritsar_date = ? ORDER BY id", (day.isoformat(),))]

    def audit(self, now: datetime, actor: str, action: str, day: date | None, detail: str) -> None:
        self._x("INSERT INTO audit (at, actor, action, amritsar_date, detail) VALUES (?,?,?,?,?)",
                (_iso(now), actor, action, day.isoformat() if day else None, detail))

    def set_meta(self, key: str, value: str) -> None:
        self._x("INSERT OR REPLACE INTO meta VALUES (?, ?)", (key, value))

    def get_meta(self, key: str) -> str | None:
        rows = self._x("SELECT value FROM meta WHERE key = ?", (key,))
        return rows[0][0] if rows else None

    def meta_keys(self, prefix: str) -> list[str]:
        return [r[0] for r in self._x("SELECT key FROM meta WHERE substr(key, 1, ?) = ? ORDER BY key",
                                      (len(prefix), prefix))]

    def del_meta(self, key: str) -> bool:
        with self._lock:
            return self._con.execute("DELETE FROM meta WHERE key = ?", (key,)).rowcount > 0

    # -- devices (push) ------------------------------------------------------------------------
    def put_device(self, token: str, env: str, mode: str, schedule: list | None, scripture: str | None,
                   now: datetime, replaces: str | None = None) -> bool:
        """Insert or update one device; ``replaces`` (the token the OS rotated away) is deleted in
        the same transaction. Returns True when the row is new.

        A rotated token is the same phone: it keeps the old row's ``created_at`` (so it is not
        treated as a device registered after today's publish) and its finished sends (so a day
        it already had is not pushed twice)."""
        t = _iso(now)
        sched = json.dumps(schedule, separators=(",", ":")) if schedule is not None else None
        with self._tx() as con:
            created = t
            new = con.execute("SELECT 1 FROM devices WHERE token = ?", (token,)).fetchone() is None
            if new:
                self._recall(con, token, now)
            if replaces and replaces != token:
                old = con.execute("SELECT created_at FROM devices WHERE token = ?", (replaces,)).fetchone()
                if old is not None:
                    created = min(old[0], t)
                else:
                    self._recall(con, replaces, now)
                con.execute("DELETE FROM devices WHERE token = ?", (replaces,))
                # A day the old token had is not sent again to the new one, even if already queued.
                con.execute("DELETE FROM sends WHERE token = ? AND +state = 'queued' AND amritsar_date IN "
                            "(SELECT amritsar_date FROM sends WHERE token = ? AND +state = 'sent')", (token, replaces))
                con.execute("UPDATE OR IGNORE sends SET token = ? WHERE token = ? "
                            "AND state NOT IN ('queued','inflight')", (token, replaces))
                self._forget(con, replaces, now)             # in flight, or a day the new token already has
            con.execute(
                "INSERT INTO devices (token, env, mode, schedule, scripture_sha256, created_at, registered_at) "
                "VALUES (?,?,?,?,?,?,?) ON CONFLICT(token) DO UPDATE SET env=excluded.env, mode=excluded.mode, "
                "schedule=excluded.schedule, scripture_sha256=excluded.scripture_sha256, "
                "registered_at=excluded.registered_at", (token, env, mode, sched, scripture, created, t))
        return new

    @staticmethod
    def _forget(con: sqlite3.Connection, token: str, now: datetime) -> None:
        """Take ``token`` out of ``sends``, keeping each finished row (the day's counts and the
        circuit breaker read them) under a stand-in.

        For ``MARK_DAYS`` the stand-in is a one-way mark of token and day, so a reader who turns
        the notification off and on again is not sent the same day twice (``_recall``). Older rows
        get a random one that nothing can match. A row not sent yet is deleted. One being sent
        right now is closed; ``finish_send`` writes the real result on its mark. ``+state`` keeps
        SQLite on the primary key: by the state index it would read every queued row."""
        con.execute("DELETE FROM sends WHERE token = ? AND +state = 'queued'", (token,))
        con.execute("UPDATE sends SET state='failed', last_status='device removed' "
                    "WHERE token = ? AND +state = 'inflight'", (token,))
        for (d,) in con.execute("SELECT amritsar_date FROM sends WHERE token = ? AND amritsar_date >= ?",
                                (token, _mark_cutoff(now).isoformat())).fetchall():
            con.execute("UPDATE OR IGNORE sends SET token = ? WHERE token = ? AND amritsar_date = ?",
                        (_mark(token, d), token, d))
        con.execute(f"UPDATE sends SET token = '{ANON}' || lower(hex(randomblob(16))) WHERE token = ?", (token,))

    @staticmethod
    def _recall(con: sqlite3.Connection, token: str, now: datetime) -> None:
        """A device is back: give it the recent days it already had. A ``gone`` day comes back as
        ``failed`` (still not retried); ``delete_gone`` protects the new registration as well."""
        first = _mark_cutoff(now)
        for i in range(MARK_DAYS + 2):                       # up to tomorrow in UTC: Amritsar is ahead
            d = (first + timedelta(days=i)).isoformat()
            con.execute("UPDATE OR IGNORE sends SET token = ?, state = CASE state WHEN 'gone' THEN 'failed' "
                        "ELSE state END WHERE token = ? AND amritsar_date = ?", (token, _mark(token, d), d))

    def forget_removed_devices(self, now: datetime) -> int:
        """Take the token of every device no longer registered out of ``sends`` (rows written before
        tokens were removed with their device), and turn day marks past ``MARK_DAYS`` into random
        stand-ins. Runs at every start and daily; a second run changes nothing. Returns how many
        tokens it removed."""
        with self._tx() as con:
            return self._sweep(con, now)

    def _sweep(self, con: sqlite3.Connection, now: datetime) -> int:
        tokens = [r[0] for r in con.execute(
            "SELECT DISTINCT token FROM sends WHERE token NOT GLOB ? AND token NOT GLOB ? "
            "AND token NOT IN (SELECT token FROM devices)", (OFF + "*", ANON + "*"))]
        for tok in tokens:
            self._forget(con, tok, now)
        con.execute(f"UPDATE sends SET token = '{ANON}' || lower(hex(randomblob(16))) "
                    "WHERE token GLOB ? AND amritsar_date < ?", (OFF + "*", _mark_cutoff(now).isoformat()))
        return len(tokens)

    def set_env(self, token: str, env: str, was: str) -> bool:
        """Correct one device's APNs environment, only if it is still ``was``: a targeted write, so
        a PUT that landed meanwhile (mode, schedule) is never undone by the sender's older copy."""
        return self._x_count("UPDATE devices SET env = ? WHERE token = ? AND env = ?", (env, token, was)) > 0

    def mark_seen(self, token: str, now: datetime) -> None:
        """A delivered push proves the token is alive: it counts as a registration for pruning
        (the app re-registers only when opened, so a reader who only reads notifications would
        otherwise be dropped)."""
        self._x("UPDATE devices SET registered_at = max(registered_at, ?) WHERE token = ?", (_iso(now), token))

    def _x_count(self, sql: str, args: tuple = ()) -> int:
        with self._lock:
            return self._con.execute(sql, args).rowcount

    def delete_device(self, token: str, now: datetime) -> bool:
        """Delete the device and every copy of its token (``_forget``)."""
        if token.startswith((OFF, ANON)):
            return False                                     # a stand-in: that device is already gone
        with self._tx() as con:
            n = con.execute("DELETE FROM devices WHERE token = ?", (token,)).rowcount
            self._forget(con, token, now)
        return n > 0

    def delete_gone(self, day: date, now: datetime) -> int:
        """Delete the devices Apple reported gone on ``day``, except one registered since that
        answer: the row may have come from a token this one replaced, or from before the reader
        turned the notification off and on again. Checked and deleted in one transaction."""
        with self._tx() as con:
            gone = [r[0] for r in con.execute(
                "SELECT s.token FROM sends s JOIN devices d ON d.token = s.token "
                "WHERE s.amritsar_date = ? AND s.state = 'gone' AND d.registered_at <= s.updated_at",
                (day.isoformat(),))]
            for tok in gone:
                con.execute("DELETE FROM devices WHERE token = ?", (tok,))
                self._forget(con, tok, now)
        return len(gone)

    def device(self, token: str) -> dict | None:
        rows = self._x("SELECT token, env, mode, schedule, scripture_sha256, created_at, registered_at, suspect_days "
                       "FROM devices WHERE token = ?", (token,))
        return _device(rows[0]) if rows else None

    def devices(self, mode: str | None = None) -> list[dict]:
        sql = "SELECT token, env, mode, schedule, scripture_sha256, created_at, registered_at, suspect_days FROM devices"
        rows = self._x(sql + (" WHERE mode = ?" if mode else "") + " ORDER BY token", (mode,) if mode else ())
        return [_device(r) for r in rows]

    def device_count(self) -> dict:
        return {m: n for m, n in self._x("SELECT mode, count(*) FROM devices GROUP BY mode")}

    def mark_suspect_day(self, token: str, day: date) -> int:
        """Record a BadDeviceToken day; returns how many distinct days the token has failed on."""
        with self._lock:
            row = self._con.execute("SELECT suspect_days FROM devices WHERE token = ?", (token,)).fetchone()
            if row is None:
                return 0
            days = sorted(set(json.loads(row[0] or "[]")) | {day.isoformat()})
            self._con.execute("UPDATE devices SET suspect_days = ? WHERE token = ?", (json.dumps(days), token))
        return len(days)

    def prune_devices(self, older_than: datetime, now: datetime) -> int:
        """Drop devices neither re-registered nor delivered to since ``older_than`` (the app re-PUTs
        when opened; a delivered push counts too, see ``mark_seen``), and their tokens in ``sends``."""
        with self._tx() as con:
            n = con.execute("DELETE FROM devices WHERE registered_at < ?", (_iso(older_than),)).rowcount
            self._sweep(con, now)
        return n

    # -- sends (push) --------------------------------------------------------------------------
    def enqueue(self, day: date, tokens: list[str], now: datetime) -> int:
        """Queue ``day`` for each token in ONE transaction; a token already queued or sent for the
        day is left alone (at-least-once, never twice by design), and one whose device was removed
        since the caller listed it is not written back. Written in random order: row order outlives
        the token (``_forget``), and token order would let one phone's days be matched up."""
        t = _iso(now)
        tokens = random.sample(tokens, len(tokens))
        with self._lock:
            con = self._con
            con.execute("BEGIN IMMEDIATE")
            try:
                n = 0
                for tok in tokens:
                    n += con.execute("INSERT OR IGNORE INTO sends (token, amritsar_date, state, next_at, updated_at) "
                                     "SELECT token, ?, 'queued', ?, ? FROM devices WHERE token = ?",
                                     (day.isoformat(), t, t, tok)).rowcount
                con.execute("COMMIT")
            except Exception:
                con.execute("ROLLBACK")
                raise
        return n

    def requeue_day(self, day: date, now: datetime, by: str = "owner") -> int:
        """Owner ``resend``: queue the day again for every device that already had it. A tripped
        circuit breaker for the day is cleared (and audited): otherwise every re-queued row would
        be skipped again."""
        t, d = _iso(now), day.isoformat()
        with self._lock:
            con = self._con
            con.execute("BEGIN IMMEDIATE")
            try:
                n = con.execute("UPDATE sends SET state='queued', attempts=0, next_at=?, updated_at=? "
                                "WHERE amritsar_date=? AND state IN ('sent','failed') "
                                "AND token IN (SELECT token FROM devices)", (t, t, d)).rowcount
                if con.execute("DELETE FROM meta WHERE key = ?", (f"push_breaker:{d}",)).rowcount:
                    con.execute("INSERT INTO audit (at, actor, action, amritsar_date, detail) VALUES (?,?,?,?,?)",
                                (t, by, "breaker_cleared", d, "cleared by resend"))
                con.execute("COMMIT")
            except Exception:
                con.execute("ROLLBACK")
                raise
        return n

    def claim_due(self, now: datetime, limit: int, stale: datetime) -> list[dict]:
        """Mark up to ``limit`` due rows inflight and return them. A row left inflight before
        ``stale`` (the process died mid-request) is due again."""
        t = _iso(now)
        with self._lock:
            con = self._con
            con.execute("BEGIN IMMEDIATE")
            try:
                rows = con.execute(
                    "SELECT token, amritsar_date, attempts FROM sends WHERE (state='queued' AND next_at <= ?) "
                    "OR (state='inflight' AND updated_at < ?) ORDER BY next_at, token LIMIT ?",
                    (t, _iso(stale), limit)).fetchall()
                for tok, d, _ in rows:
                    con.execute("UPDATE sends SET state='inflight', attempts=attempts+1, updated_at=? "
                                "WHERE token=? AND amritsar_date=?", (t, tok, d))
                con.execute("COMMIT")
            except Exception:
                con.execute("ROLLBACK")
                raise
        return [{"token": tok, "amritsar_date": d, "attempts": a + 1} for tok, d, a in rows]

    def finish_send(self, token: str, day: str, state: str, status: str, now: datetime,
                    next_at: datetime | None = None) -> None:
        """Record a claimed row's outcome. If the device was removed while its push was in flight,
        the outcome goes on its day mark, so the day still counts it; a retry, or a push never tried, is dropped instead."""
        t = _iso(now)
        sql = "UPDATE sends SET state=?, last_status=?, next_at=?, updated_at=? WHERE token=? AND amritsar_date=?"
        args = (state, status, _iso(next_at) if next_at else t, t)
        with self._tx() as con:
            if con.execute(sql, (*args, token, day)).rowcount == 0:
                if state == "queued" or status == "skipped":
                    self._drop_mark(con, token, day)
                else:
                    con.execute(sql, (*args, _mark(token, day), day))

    @staticmethod
    def _drop_mark(con: sqlite3.Connection, token: str, day: str) -> None:
        """The removed device never got this day, so nothing is kept: as for a row still queued."""
        con.execute("DELETE FROM sends WHERE token=? AND amritsar_date=?", (_mark(token, day), day))

    def defer_send(self, token: str, day: str, status: str, now: datetime, next_at: datetime) -> None:
        """Put a claimed row back in the queue untried (the run is paused): the claim's attempt is
        given back, so a pause never uses up a device's retries."""
        t = _iso(now)
        with self._tx() as con:
            if con.execute("UPDATE sends SET state='queued', attempts=max(0, attempts-1), last_status=?, next_at=?, "
                           "updated_at=? WHERE token=? AND amritsar_date=?",
                           (status, _iso(next_at), t, token, day)).rowcount == 0:
                self._drop_mark(con, token, day)

    def send(self, token: str, day: date) -> dict | None:
        rows = self._x("SELECT state, last_status, updated_at FROM sends WHERE token=? AND amritsar_date=?",
                       (token, day.isoformat()))
        if not rows:
            return None
        st, last, at = rows[0]
        return {"state": st, "last_status": last, "updated_at": datetime.fromisoformat(at)}

    def has_send(self, token: str, day: date) -> bool:
        return bool(self._x("SELECT 1 FROM sends WHERE token=? AND amritsar_date=?", (token, day.isoformat())))

    def send_stats(self, day: date) -> dict:
        return {s: n for s, n in self._x("SELECT state, count(*) FROM sends WHERE amritsar_date=? GROUP BY state",
                                         (day.isoformat(),))}

    def send_states(self, day: date) -> list[tuple[str, str, str | None]]:
        return self._x("SELECT token, state, last_status FROM sends WHERE amritsar_date=? ORDER BY updated_at",
                       (day.isoformat(),))

    def latest_published(self) -> dict | None:
        rows = self._x("SELECT amritsar_date FROM hukamnamas WHERE status='published' ORDER BY amritsar_date DESC LIMIT 1")
        return self.decision(date.fromisoformat(rows[0][0])) if rows else None


def _device(r: tuple) -> dict:
    tok, env, mode, sched, fp, created, registered, suspect = r
    return {"token": tok, "env": env, "mode": mode, "schedule": json.loads(sched) if sched else None,
            "scripture_sha256": fp, "created_at": datetime.fromisoformat(created),
            "registered_at": datetime.fromisoformat(registered), "suspect_days": json.loads(suspect or "[]")}
