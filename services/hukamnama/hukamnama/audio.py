"""The day's recording: SGPC's Hukamnama MP3, checked, kept in our bucket and described to the edge.

Off unless ``HUKAMNAMA_AUDIO=on`` (ADR-0016). It runs in its own thread, after publishing: nothing
here can delay, change or stop a publish, a public file or a push. For each *published* day::

    v1/hukamnama-audio/<YYYY-MM-DD>-<first 16 hex of its SHA-256>.mp3   the recording, byte for byte
    v1/hukamnama-audio/index.json                                      which file belongs to which day

The edge Worker joins the index to a day as its optional ``audio`` block and serves the file. The
day files (``public.py``) are never touched, so a recording never looks like a correction.

Which file. The address is built from the day itself (``audio_url``), so it can only be the
Hukamnama recording SGPC names for that date: never the katha beside it, never another day's.
SGPC adds the recording some minutes after the text, and sometimes replaces it, so it is asked
for every few minutes in the first hours, hourly for the rest of the day, and once a day for two
more days. Older published days without a recording are filled in one a minute.

What is refused: a redirect, anything over the size limit, a short read, a file that is still
being uploaded (it must be ten minutes old, or unchanged two minutes apart), a body that is not
MPEG audio from end to end, an implausible length, and a recording identical to another day's
(found while filling in an older day, neither day keeps it: either may be the wrong one).
A refused or missing recording leaves the day without audio; the text is unaffected.

Withdrawal. The index is the switch readers see. Off, or while the service is paused, it says so
and names no file, and the edge then serves no block and no recording. ``hide`` withdraws one day and deletes
its files; ``delete_all`` (only while off) deletes every file ever written, from the record kept
in ``audio_objects`` because the sink cannot list a bucket.
"""
from __future__ import annotations

import hashlib
import json
import logging
import threading
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

from . import USER_AGENT, clock
from .r2 import _NoRedirect
from .store import Store

log = logging.getLogger("hukamnama")

SOURCE = "https://hs.sgpc.net/hukamnamaaudio/SGPCNET{:%d%m%y}.mp3"
PREFIX = "v1/hukamnama-audio/"
INDEX = PREFIX + "index.json"
INDEX_META = "audio_index_sha256"       # not under "public:": Publisher.sync deletes what it does not know there
CONTENT_TYPE = "audio/mpeg"
TIMEOUT = 30                            # seconds without a byte
DEADLINE = timedelta(minutes=4)         # the whole download

EAGER = timedelta(hours=3, minutes=30)  # after 05:30 IST
RETRY_EAGER, RECHECK_EAGER = timedelta(minutes=3), timedelta(minutes=15)
HOURLY, DAILY = timedelta(hours=1), timedelta(days=1)
RECHECK_DAYS = 2                        # daily rechecks after the day itself
OLD_TRIES = 5                           # an older day without a recording is given up after this many
REFUSED = "refused:"                    # audio_days.seen_tag prefix: this very file did not pass
OLD_ENOUGH, SETTLE = timedelta(minutes=10), timedelta(minutes=2)

SCHEMA = (
    "CREATE TABLE IF NOT EXISTS audio_days (day TEXT PRIMARY KEY, file TEXT, sha256 TEXT, bytes INTEGER, "
    "seconds INTEGER, tag TEXT, stored_at TEXT, seen_tag TEXT, seen_at TEXT, tries INTEGER NOT NULL DEFAULT 0, "
    "next_at TEXT, note TEXT, hidden INTEGER NOT NULL DEFAULT 0)",
    # every object ever written, superseded ones too: what delete_all works from
    "CREATE TABLE IF NOT EXISTS audio_objects (key TEXT PRIMARY KEY, day TEXT NOT NULL, sha256 TEXT NOT NULL, "
    "bytes INTEGER NOT NULL, written_at TEXT NOT NULL, deleted_at TEXT)",
)


class Refused(Exception):
    """The file is not a recording that may be served for this day."""


@dataclass(frozen=True)
class Limits:
    min_bytes: int = 300_000
    max_bytes: int = 25_000_000
    min_seconds: int = 60
    max_seconds: int = 1800


@dataclass(frozen=True)
class Head:
    """What the source says about its file. ``tag`` changes whenever the file does."""
    length: int | None
    modified: datetime | None
    etag: str | None

    @property
    def tag(self) -> str:
        return f"{self.etag or ''}|{self.modified.isoformat() if self.modified else ''}|{self.length}"


def audio_url(day: date) -> str:
    return SOURCE.format(day)


# -- MPEG audio ---------------------------------------------------------------------------------
_BITRATE = {1: (0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320),      # MPEG-1 layer III, kbit/s
            2: (0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160)}          # MPEG-2 and 2.5
_RATE = {3: (44100, 48000, 32000), 2: (22050, 24000, 16000), 0: (11025, 12000, 8000)}   # by version bits


def _frame(b: bytes, i: int) -> tuple[int, float] | None:
    """(bytes, seconds) of the layer III frame whose header is at ``i``, or None."""
    if i + 4 > len(b) or b[i] != 0xFF or b[i + 1] & 0xE0 != 0xE0:
        return None
    version, layer = b[i + 1] >> 3 & 3, b[i + 1] >> 1 & 3
    rate_i, freq_i, pad = b[i + 2] >> 4, b[i + 2] >> 2 & 3, b[i + 2] >> 1 & 1
    if version == 1 or layer != 1 or rate_i in (0, 15) or freq_i == 3:
        return None
    freq, one = _RATE[version][freq_i], version == 3
    samples = 1152 if one else 576
    return samples // 8 * _BITRATE[1 if one else 2][rate_i] * 1000 // freq + pad, samples / freq


def mp3_seconds(b: bytes) -> float:
    """The playing time, read by walking every frame. Raises ``Refused`` unless the body is layer III
    audio from end to end (tags aside), so an error page or a damaged file never passes."""
    i, end = 0, len(b)
    if b[:3] == b"ID3" and end > 10:
        i = 10 + (b[6] << 21 | b[7] << 14 | b[8] << 7 | b[9]) + (10 if b[5] & 0x10 else 0)
    if b[-128:-125] == b"TAG":
        end -= 128
    start, seconds, junk = i, 0.0, 0
    while i < end - 4:
        f = _frame(b, i)
        if f is None:
            junk += 1
            i += 1
            if junk > 4096 + (end - start) // 100:
                raise Refused("not MPEG audio from end to end")
            continue
        i += f[0]
        seconds += f[1]
    if not seconds:
        raise Refused("no MPEG audio frame")
    return seconds


def check(body: bytes, limits: Limits) -> int:
    """The recording's length in whole seconds, or ``Refused``."""
    if not limits.min_bytes <= len(body) <= limits.max_bytes:
        raise Refused(f"{len(body)} bytes is outside {limits.min_bytes}-{limits.max_bytes}")
    seconds = round(mp3_seconds(body))
    if not limits.min_seconds <= seconds <= limits.max_seconds:
        raise Refused(f"{seconds} s is outside {limits.min_seconds}-{limits.max_seconds} s")
    return seconds


# -- the source ---------------------------------------------------------------------------------
class Source:
    """Polite reads of one fixed host: honest User-Agent, no redirects, a hard size cap."""
    def __init__(self, opener=None) -> None:
        self._open = (opener or urllib.request.build_opener(_NoRedirect)).open

    def _request(self, method: str, url: str):
        return self._open(urllib.request.Request(url, method=method, headers={
            "User-Agent": USER_AGENT, "Accept": CONTENT_TYPE, "Accept-Encoding": "identity"}), timeout=TIMEOUT)

    @staticmethod
    def _head(r) -> Head:
        ctype = (r.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        if r.status != 200 or ctype not in ("audio/mpeg", "audio/mp3"):
            raise Refused(f"HTTP {r.status}, {ctype[:40] or 'no content type'}")
        length, modified = r.headers.get("Content-Length") or "", None
        try:
            modified = parsedate_to_datetime(r.headers.get("Last-Modified") or "")
            modified = modified if modified.tzinfo else modified.replace(tzinfo=timezone.utc)
        except (TypeError, ValueError):
            pass
        return Head(int(length) if length.isdigit() else None, modified, r.headers.get("ETag"))

    def head(self, url: str) -> Head | None:
        """None when there is no such file (yet)."""
        try:
            with self._request("HEAD", url) as r:
                return self._head(r)
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):
                return None
            raise OSError(f"HTTP {e.code}") from None

    def get(self, url: str, max_bytes: int, now=clock.utcnow) -> tuple[Head, bytes]:
        until = now() + DEADLINE
        try:
            with self._request("GET", url) as r:
                head, parts, n = self._head(r), [], 0
                while chunk := r.read(65536):
                    n += len(chunk)
                    if n > max_bytes:
                        raise Refused(f"larger than {max_bytes} bytes")
                    if now() > until:
                        raise OSError("download took too long")
                    parts.append(chunk)
        except urllib.error.HTTPError as e:
            raise OSError(f"HTTP {e.code}") from None
        if head.length is not None and n != head.length:
            raise OSError(f"short read: {n} of {head.length} bytes")
        return head, b"".join(parts)


# -- the keeper ---------------------------------------------------------------------------------
class Audio:
    def __init__(self, store: Store, sink, enabled: bool, *, source=None, alert=None, limits: Limits = Limits()) -> None:
        self.store, self.sink, self.enabled = store, sink, enabled
        self.source, self.alert_hook, self.limits = source or Source(), alert, limits
        self._full_sync_due = True          # the first index write is unconditional (an emptied bucket is refilled)
        for sql in SCHEMA:
            store._x(sql)

    # -- reading the record
    def _row(self, day: str) -> dict:
        cols = ("day", "file", "sha256", "bytes", "seconds", "tag", "stored_at", "seen_tag", "seen_at", "tries",
                "next_at", "note", "hidden")
        rows = self.store._x(f"SELECT {', '.join(cols)} FROM audio_days WHERE day = ?", (day,))
        return dict(zip(cols, rows[0])) if rows else dict.fromkeys(cols) | {"day": day, "tries": 0, "hidden": 0}

    def _set(self, day: str, **v) -> None:
        self.store._x("INSERT OR IGNORE INTO audio_days (day) VALUES (?)", (day,))
        self.store._x(f"UPDATE audio_days SET {', '.join(k + ' = ?' for k in v)} WHERE day = ?", (*v.values(), day))

    def _objects(self, day: str | None = None) -> list[tuple[str, str, int]]:
        """(key, sha256, bytes) of the objects still in the bucket, newest first."""
        where, args = ("AND day = ?", (day,)) if day else ("", ())
        return self.store._x("SELECT key, sha256, bytes FROM audio_objects WHERE deleted_at IS NULL "
                             f"{where} ORDER BY written_at DESC, key", args)

    def status(self) -> dict:
        rows = [self._row(r[0]) for r in self.store._x("SELECT day FROM audio_days ORDER BY day DESC")]
        return {"enabled": self.enabled, "objects": len(self._objects()), "days": rows}

    # -- one step
    def tick(self, now: datetime) -> str:
        """At most one day is asked for, then the index is brought up to date."""
        did = "off"
        if self.enabled and self.store.paused() is None:
            day = self._due(now)
            did = self._check(day, now) if day else "idle"
        self.sync_index()
        return did

    def _due(self, now: datetime) -> date | None:
        today = clock.amritsar_date(now)
        for d in reversed(self.store.published()):              # newest first: today before any older day
            day = date.fromisoformat(d["amritsar_date"])
            row = self._row(day.isoformat())
            if day > today or row["hidden"]:
                continue
            if row["tries"] == 0 or (row["next_at"] and datetime.fromisoformat(row["next_at"]) <= now):
                return day
        return None

    def _next(self, day: date, now: datetime, stored: bool, tries: int) -> datetime | None:
        if now < clock.at_ist(day, clock.EXPECTED_BY) + EAGER:
            return now + (RECHECK_EAGER if stored else RETRY_EAGER)
        age = (clock.amritsar_date(now) - day).days
        if age <= 0:
            return now + HOURLY
        if age <= RECHECK_DAYS or (not stored and tries < OLD_TRIES):
            return now + DAILY
        return None

    def _check(self, day: date, now: datetime) -> str:
        key = day.isoformat()
        row = self._row(key)
        tries, stored = row["tries"] + 1, row["file"] is not None
        did, note, soon = "error", None, None
        try:
            did, note = self._fetch(day, row, now)
            stored = stored or did == "stored"
            soon = now + RETRY_EAGER if did == "settling" else None
        except Refused as e:
            did, note = "refused", str(e)
        except (OSError, ValueError) as e:              # network, storage, a malformed answer
            note = f"{type(e).__name__}: {e}"
        after = soon or self._next(day, now, stored, tries)
        self._set(key, tries=tries, next_at=after.isoformat() if after else None, note=note and note[:200])
        if did not in ("unchanged", "settling"):
            log.info("audio %s: %s%s", key, did, f" ({note})" if note else "")
        if day == clock.amritsar_date(now) and not stored:      # today only: a backfill never rings the phone
            if did == "refused":
                self._alert(day, "audio_refused", note or "", now)
            if clock.amritsar_now(now).time() >= clock.SLOW_WINDOW[1]:
                self._alert(day, "audio_missing", note or "SGPC has no recording for today", now)
        return did

    def _alert(self, day: date, kind: str, detail: str, now: datetime) -> None:
        if self.store.alert(day, kind, detail[:200], now) and self.alert_hook:
            try:
                self.alert_hook(day.isoformat(), kind, detail[:200])
            except Exception:
                log.exception("alert hook failed")

    def _fetch(self, day: date, row: dict, now: datetime) -> tuple[str, str | None]:
        url, key = audio_url(day), day.isoformat()
        head = self.source.head(url)
        if head is None:
            return "missing", None
        if row["file"] and head.tag == row["tag"]:
            return "unchanged", None
        if head.length is not None and head.length > self.limits.max_bytes:
            raise Refused(f"{head.length} bytes is over {self.limits.max_bytes}")
        if row["seen_tag"] == REFUSED + head.tag:       # the same bad file: do not download it again
            raise Refused(row["note"] or "refused before")
        old = head.modified is not None and now - head.modified >= OLD_ENOUGH
        same = row["seen_tag"] == head.tag and now - datetime.fromisoformat(row["seen_at"]) >= SETTLE
        if not (old or same):                           # it may still be uploading
            if row["seen_tag"] != head.tag:
                self._set(key, seen_tag=head.tag, seen_at=now.isoformat())
            return "settling", None
        got, body = self.source.get(url, self.limits.max_bytes)
        if got.tag != head.tag:
            self._set(key, seen_tag=got.tag, seen_at=now.isoformat())
            return "settling", None
        sha = hashlib.sha256(body).hexdigest()
        if sha == row["sha256"]:
            self._set(key, tag=head.tag)
            return "unchanged", None
        self._set(key, seen_tag=REFUSED + head.tag)     # until it has passed every check
        seconds = check(body, self.limits)
        twin = self.store._x("SELECT day, tag FROM audio_days WHERE sha256 = ? AND day != ?", (sha, key))
        for other, tag in twin:
            if other > key:                             # an older day filled in later: either may be the wrong one
                self._set(other, file=None, sha256=None, tag=None, seen_tag=REFUSED + tag,
                          note=f"identical to the recording of {key}")
                log.warning("audio %s: withdrawn, identical to the recording of %s", other, key)
            raise Refused(f"identical to the recording of {other}")
        self._set(key, seen_tag=None)
        file = f"{key}-{sha[:16]}.mp3"
        # recorded before it is written: whatever happens next, delete_all knows about it
        self.store._x("INSERT INTO audio_objects VALUES (?, ?, ?, ?, ?, NULL) ON CONFLICT(key) DO UPDATE SET "
                      "deleted_at = NULL, written_at = excluded.written_at",
                      (PREFIX + file, key, sha, len(body), now.isoformat()))
        self.sink.put_file(PREFIX + file, body, CONTENT_TYPE)
        if self._row(key)["hidden"]:                    # withdrawn by the owner while it downloaded
            self._delete(key, now)
            return "hidden", None
        self._set(key, file=file, sha256=sha, bytes=len(body), seconds=seconds, tag=head.tag, stored_at=now.isoformat())
        return "stored", None

    # -- what the edge reads
    def index(self) -> dict:
        on = self.enabled and self.store.paused() is None
        days = {}
        for d in (self.store.published() if on else []):
            row = self._row(d["amritsar_date"])
            if row["file"] is None or row["hidden"]:
                continue
            days[row["day"]] = {
                "file": row["file"], "bytes": row["bytes"], "seconds": row["seconds"], "sha256": row["sha256"],
                "source_url": audio_url(date.fromisoformat(row["day"])),
                # a replaced recording stays playable for whoever is listening to it
                "previous": [{"file": k[len(PREFIX):], "bytes": n, "sha256": s} for k, s, n in self._objects(row["day"])
                             if k != PREFIX + row["file"]]}
        return {"enabled": on, "days": days}

    def sync_index(self, *, force: bool = False) -> bool:
        """Write the index when it changed. A service that never kept a recording writes nothing."""
        was = self.store.get_meta(INDEX_META)
        if not self.enabled and was is None:
            return False
        body = (json.dumps(self.index(), sort_keys=True) + "\n").encode("utf-8")
        digest = hashlib.sha256(body).hexdigest()
        if digest == was and not force and not self._full_sync_due:
            return False
        # Marked as unknown first: if the write fails, the next tick writes again whatever it says.
        self.store.set_meta(INDEX_META, "")
        self.sink.put(INDEX, body)
        self.store.set_meta(INDEX_META, digest)
        self._full_sync_due = False
        return True

    # -- the owner's tools
    def _delete(self, day: str | None, now: datetime) -> int:
        n = 0
        for key, _, _ in self._objects(day):
            self.sink.delete(key)
            self.store._x("UPDATE audio_objects SET deleted_at = ? WHERE key = ?", (now.isoformat(), key))
            n += 1
        return n

    def hide(self, day: date, now: datetime, by: str, reason: str) -> int:
        """Withdraw one day's recording and delete its files. It is not fetched again until ``show``."""
        key = day.isoformat()
        self._set(key, hidden=1, file=None, sha256=None, tag=None, seen_tag=None)
        self.store.audit(now, by, "audio-hide", day, reason)
        self.sync_index(force=True)             # readers first, then the files
        return self._delete(key, now)

    def show(self, day: date, now: datetime, by: str, reason: str) -> None:
        self._set(day.isoformat(), hidden=0, tries=0, next_at=None, seen_tag=None)
        self.store.audit(now, by, "audio-show", day, reason)

    def delete_all(self, now: datetime, by: str, reason: str) -> int:
        if self.enabled:
            raise ValueError("set HUKAMNAMA_AUDIO=off first: while it is on, deleted recordings are fetched again")
        self.store.audit(now, by, "audio-delete-all", None, reason)
        self.sync_index(force=True)
        n = self._delete(None, now)
        # keep what the owner hid; everything else starts afresh if the switch is ever turned on again
        self.store._x("DELETE FROM audio_days WHERE hidden = 0")
        return n

    def loop(self, stop: threading.Event, now=clock.utcnow, every: float = 60.0) -> None:
        while not stop.is_set():
            try:
                self.tick(now())
            except Exception:                           # a recording must never take the service down
                log.exception("audio tick failed")
            stop.wait(every)


def from_env(env, store: Store, sink, alert=None) -> Audio | None:
    """The keeper for this service, or None when there is nowhere to write. Raises ``ValueError`` on a
    switch it does not understand, or one turned on with no public bucket."""
    switch = env.get("HUKAMNAMA_AUDIO") or "off"
    if switch not in ("on", "off"):
        raise ValueError("HUKAMNAMA_AUDIO must be on or off")
    if sink is None:
        if switch == "on":
            raise ValueError("HUKAMNAMA_AUDIO=on needs a public snapshot sink (HUKAMNAMA_PUBLIC_BUCKET)")
        return None
    return Audio(store, sink, switch == "on", alert=alert)
