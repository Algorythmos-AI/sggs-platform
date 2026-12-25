"""CLI.

  python -m hukamnama serve   --db DB --state STATE [--port 8080] [--no-poll] [--archive DIR]
  python -m hukamnama tick    --db DB --state STATE [--force]
  python -m hukamnama approve YYYY-MM-DD --first-line ID --last-line ID --by NAME --reason TEXT
  python -m hukamnama hold    YYYY-MM-DD --by NAME --reason TEXT
  python -m hukamnama show    YYYY-MM-DD
  python -m hukamnama resend  YYYY-MM-DD --by NAME --reason TEXT
  python -m hukamnama repin
  python -m hukamnama correct YYYY-MM-DD --first-line ID --last-line ID --by NAME --reason TEXT
  python -m hukamnama pause   --by NAME --reason TEXT
  python -m hukamnama resume  --by NAME --reason TEXT
  python -m hukamnama export-public --out DIR

Public snapshot (``serve --public-dir DIR`` or ``HUKAMNAMA_PUBLIC_DIR``): every published day is
written as a file for the public API (see ``public.py``), in full at start and after each poll, so
an ``approve`` or ``hold`` run from another shell reaches the files within one poll interval.
``HUKAMNAMA_MEANING=on`` adds the labelled English translation layer; off removes it on the next sync.
With ``HUKAMNAMA_PUBLIC_BUCKET`` (and its endpoint and keys, see ``r2.py``) the same files are
written to an R2 bucket, which the edge Worker serves; a half-configured bucket refuses to start.
``export-public`` writes the same files once and exits.

Push (``serve``): sending is OFF unless ``HUKAMNAMA_SEND=on``. It then needs the APNs Auth Key,
read from ``HUKAMNAMA_APNS_KEY_FILE`` (a Render secret file, PEM), ``HUKAMNAMA_APNS_KEY_ID`` and
``HUKAMNAMA_APNS_TEAM_ID``; without all three the service refuses to start rather than run with
sending silently off.

``approve`` and ``hold`` are the owner's tools for a day the gate held (or got wrong). They
overwrite the day's decision and are written to the audit table.

``correct`` replaces the range of a day that is already published and was wrong. The day keeps its
first publication time and gains ``corrected_at``; the public files, the feeds and the pages follow
within one poll interval. It sends no push: run ``resend`` as well if the phones should be told.

A dataset bump changes the corpus fingerprint. At the next start every published day is proved
in the new corpus (same line ids, same ``range_sha256``); if all prove they are re-pinned to it
and the service carries on. If any does not, nothing is served, decided or published until it is
fixed with ``correct`` or ``hold``; ``repin`` runs the same proof and reports.

``HUKAMNAMA_AUDIO=on`` keeps SGPC's recording of each published day in the public bucket (audio.py,
ADR-0016). It is off unless set. ``audio status`` reports it, ``audio hide <date>`` withdraws one day
and deletes its files, ``audio delete-all`` (with the switch off) deletes every recording.

``pause`` is the kill switch: within one poll interval nothing is served (every day reads as
pending, the public files are removed) and nothing is sent. The poller keeps deciding days, so
``resume`` restores everything. Both are written to the audit table.
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import signal
import sys
import threading

from . import clock
from .alerts import from_env as alerts_from_env
from .api import State, day_record, serve, tick_loop
from .archive import Archive
from .audio import from_env as audio_from_env
from .corpus import open_ro, resolution_for_range, scripture_sha256
from .engine import Engine
from .peer import from_env as peer_from_env
from .peer import loop as peer_loop
from .sources import fetch
from .store import Store


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="hukamnama")
    p.add_argument("--db", default=os.environ.get("HUKAMNAMA_DB", "db/sggs.sqlite"))
    p.add_argument("--state", default=os.environ.get("HUKAMNAMA_STATE", "hukamnama-state.sqlite"))
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("serve")
    s.add_argument("--host", default="0.0.0.0")
    s.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8080")))
    s.add_argument("--no-poll", action="store_true")
    s.add_argument("--archive", default=os.environ.get("HUKAMNAMA_ARCHIVE") or None,
                   help="keep every distinct page fetched, gzip, under DIR/<amritsar date>/ (the soak's replay corpus)")
    s.add_argument("--public-dir", default=os.environ.get("HUKAMNAMA_PUBLIC_DIR") or None,
                   help="write the public snapshot (one file per published day) under DIR")
    ex = sub.add_parser("export-public")
    ex.add_argument("--out", required=True)
    t = sub.add_parser("tick")
    t.add_argument("--force", action="store_true")
    a = sub.add_parser("approve")
    a.add_argument("date"); a.add_argument("--first-line", type=int, required=True)
    a.add_argument("--last-line", type=int, required=True)
    a.add_argument("--by", required=True); a.add_argument("--reason", required=True)
    h = sub.add_parser("hold")
    h.add_argument("date"); h.add_argument("--by", required=True); h.add_argument("--reason", required=True)
    sh = sub.add_parser("show")
    sh.add_argument("date")
    co = sub.add_parser("correct")
    co.add_argument("date"); co.add_argument("--first-line", type=int, required=True)
    co.add_argument("--last-line", type=int, required=True)
    co.add_argument("--by", required=True); co.add_argument("--reason", required=True)
    for name in ("pause", "resume"):
        sw = sub.add_parser(name)
        sw.add_argument("--by", required=True); sw.add_argument("--reason", required=True)
    sub.add_parser("repin")
    rs = sub.add_parser("resend")
    rs.add_argument("date"); rs.add_argument("--by", required=True); rs.add_argument("--reason", required=True)
    au = sub.add_parser("audio")
    au.add_argument("action", choices=("status", "hide", "show", "delete-all"))
    au.add_argument("date", nargs="?"); au.add_argument("--by"); au.add_argument("--reason")
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    # httpx logs every request URL at INFO, and an APNs URL ends in the device token.
    logging.getLogger("httpx").setLevel(logging.WARNING)

    con = open_ro(args.db)
    fingerprint = scripture_sha256(con)
    store = Store(args.state)
    known = store.get_meta("scripture_sha256")
    now = clock.utcnow()
    if known and known != fingerprint:
        # Published ranges are pinned to the corpus they were resolved in. After a dataset bump
        # they move to the new corpus only when every one of them is byte-identical there.
        failed = repin(store, con, fingerprint, now, known)
        if failed:
            print(f"corpus changed ({known[:12]} -> {fingerprint[:12]}) and {len(failed)} published day(s) "
                  "no longer prove in it:", file=sys.stderr)
            for line in failed:
                print(f"  {line}", file=sys.stderr)
            print("fix each with `correct` (or `hold`), then start again", file=sys.stderr)
            if args.cmd in ("serve", "tick", "export-public", "repin"):
                return 2                      # never serve, decide or publish over days that do not prove
        else:
            logging.getLogger("hukamnama").warning("corpus changed (%s -> %s): every published day proved "
                                                   "unchanged and was re-pinned", known[:12], fingerprint[:12])
    else:
        store.set_meta("scripture_sha256", fingerprint)
    if args.cmd == "repin":
        print(json.dumps({"scripture_sha256": fingerprint, "published": len(store.published())}))
        return 0

    if args.cmd == "serve":
        forgotten = store.forget_removed_devices(now)
        if forgotten:
            logging.info("removed the tokens of %d device(s) no longer registered", forgotten)
        try:
            alerts = alerts_from_env(os.environ)
        except ValueError as e:
            print(f"phone alerts: {e}", file=sys.stderr)          # half-configured: refuse, as for backups
            return 2
        state = State(store, fingerprint)
        state.alert_hook = alerts
        state.con = con
        stop = threading.Event()
        try:
            publisher = _publisher(store, con, fingerprint, args.public_dir)
        except ValueError as e:
            print(f"public snapshot: {e}", file=sys.stderr)      # half-configured: refuse, as for backups
            return 2
        if publisher and args.no_poll:
            publisher.sync_safely()        # with polling, the poll loop's first pass does this
        if not args.no_poll:
            fetcher = Archive(args.archive).wrap(fetch) if args.archive else fetch
            engine = Engine(store, con, fingerprint, fetcher=fetcher, alert_hook=alerts)
            threading.Thread(target=tick_loop, args=(state, engine, stop, publisher.sync_safely if publisher else None),
                             daemon=True).start()
        try:
            audio = audio_from_env(os.environ, store, publisher.sink if publisher else None, alerts)
        except ValueError as e:
            print(f"audio: {e}", file=sys.stderr)                 # refuse, as for backups
            return 2
        if audio and not args.no_poll:                            # off too: it is what withdraws the recordings
            threading.Thread(target=audio.loop, args=(stop,), daemon=True).start()
        try:
            watch = peer_from_env(os.environ, store, alerts)
        except ValueError as e:
            print(f"peer watch: {e}", file=sys.stderr)            # half-configured: refuse, as for backups
            return 2
        if watch:
            threading.Thread(target=peer_loop, args=(watch, stop), daemon=True).start()
        if os.environ.get("HUKAMNAMA_SEND", "off") == "on":
            apns = _apns_from_env()
            if apns is None:
                return 2
            from .push import Sender, send_loop
            threading.Thread(target=send_loop, args=(Sender(store, apns, alert=alerts), stop), daemon=True).start()
            state.sending = True
        httpd = serve(state, args.host, args.port)
        signal.signal(signal.SIGTERM, lambda *_: (stop.set(), threading.Thread(target=httpd.shutdown).start()))
        logging.info("hukamnama %s serving on %s:%s (scripture %s; phone alerts %s; watching %s)",
                     "poll" if not args.no_poll else "read-only", args.host, args.port, fingerprint[:12],
                     "on" if alerts else "off", watch.url if watch else "no peer")
        httpd.serve_forever()
        return 0
    if args.cmd == "tick":
        r = Engine(store, con, fingerprint).tick(now, force=args.force)
        print(json.dumps({"action": r.action, "detail": r.detail}, ensure_ascii=False))
        return 0
    if args.cmd == "export-public":
        r = _publisher(store, con, fingerprint, args.out, env={}).sync(force=True)
        print(json.dumps({"written": len(r["written"]), "deleted": len(r["deleted"]), "skipped": r["skipped"]}))
        return 1 if r["skipped"] else 0
    if args.cmd in ("pause", "resume"):
        if args.cmd == "pause":
            store.pause(now, args.by, args.reason)
        else:
            store.resume(now, args.by, args.reason)
        print(json.dumps({"paused": store.paused()}, ensure_ascii=False))
        return 0
    if args.cmd == "audio":
        return _audio(args, store, con, fingerprint, now)
    day = clock.parse_day(args.date)
    if args.cmd == "correct":
        res = resolution_for_range(con, args.first_line, args.last_line)
        if not store.correct(day, res, fingerprint, now, args.by, args.reason):
            print(f"{day} is not published: use `approve` for a held or undecided day", file=sys.stderr)
            return 1
    elif args.cmd == "approve":
        res = resolution_for_range(con, args.first_line, args.last_line)
        store.publish(day, res, fingerprint, now, args.by, reason=args.reason, overwrite=True)
    elif args.cmd == "hold":
        store.hold(day, now, args.by, args.reason, overwrite=True)
    elif args.cmd == "resend":
        n = store.requeue_day(day, now, args.by)
        store.audit(now, args.by, "resend", day, f"{n} devices: {args.reason}")
        print(json.dumps({"requeued": n}))
        return 0
    print(json.dumps({"decision": store.decision(day), "served": day_record(store, day, fingerprint, now)},
                     ensure_ascii=False, indent=1))
    return 0


def repin(store, con, fingerprint: str, now, was: str) -> list[str]:
    """After a corpus change: prove every published day in the new corpus and, if all prove,
    re-pin them to it. Returns what did not prove (then nothing is changed).

    A day proves when its line-id range still exists and its lines hash to the ``range_sha256`` it
    was published with: the text readers were given is byte-identical. Its other facts (Ang,
    composition, opening line) are then read again from the new corpus."""
    failed, moved = [], {}
    for d in store.published():
        if d["scripture_sha256"] == fingerprint:
            continue
        r = d["resolution"]
        try:
            res = resolution_for_range(con, r["first_line_id"], r["last_line_id"])
        except ValueError as e:
            failed.append(f"{d['amritsar_date']}: lines {r['first_line_id']}-{r['last_line_id']}: {e}")
            continue
        if res.range_sha256 != r["range_sha256"]:
            failed.append(f"{d['amritsar_date']}: lines {r['first_line_id']}-{r['last_line_id']} hash to "
                          f"{res.range_sha256[:12]}, published as {r['range_sha256'][:12]}")
            continue
        moved[d["amritsar_date"]] = res
    if not failed:
        store.repin(moved, fingerprint, now, was)
    return failed


def _publisher(store, con, fingerprint: str, out: str | None, env=os.environ):
    """The publisher for the configured sinks (a directory, the R2 bucket, or both), or None when
    neither is configured. Raises ValueError when the bucket is only half configured."""
    from .public import DirSink, Publisher
    from .r2 import MultiSink, from_env
    sinks = [DirSink(out)] if out else []
    r2 = from_env(env)
    if r2:
        sinks.append(r2)
    if not sinks:
        return None
    sink = sinks[0] if len(sinks) == 1 else MultiSink(*sinks)
    from .purge import from_env as purge_from_env
    return Publisher(store, con, fingerprint, sink, meaning=os.environ.get("HUKAMNAMA_MEANING", "off") == "on",
                     purge=purge_from_env(env))


def _audio(args, store, con, fingerprint: str, now) -> int:
    """``audio status | hide <date> | show <date> | delete-all`` (audio.py)."""
    try:
        publisher = _publisher(store, con, fingerprint, os.environ.get("HUKAMNAMA_PUBLIC_DIR") or None)
        audio = audio_from_env(os.environ, store, publisher.sink if publisher else None)
        if audio is None:
            raise ValueError("no public snapshot sink is configured here")
        if args.action == "status":
            print(json.dumps(audio.status(), indent=1))
            return 0
        if not args.by or not args.reason:
            raise ValueError(f"audio {args.action} needs --by and --reason")
        if args.action == "delete-all":
            out = {"deleted": audio.delete_all(now, args.by, args.reason)}
        else:
            day = clock.parse_day(args.date or "")
            out = {"day": day.isoformat()}
            if args.action == "hide":
                out["deleted"] = audio.hide(day, now, args.by, args.reason)
            else:
                audio.show(day, now, args.by, args.reason)
    except ValueError as e:
        print(f"audio: {e}", file=sys.stderr)
        return 2
    print(json.dumps(out))
    return 0


def _apns_from_env():
    path = os.environ.get("HUKAMNAMA_APNS_KEY_FILE", "")
    kid = os.environ.get("HUKAMNAMA_APNS_KEY_ID", "")
    team = os.environ.get("HUKAMNAMA_APNS_TEAM_ID", "")
    if not (path and kid and team):
        print("HUKAMNAMA_SEND=on needs HUKAMNAMA_APNS_KEY_FILE, HUKAMNAMA_APNS_KEY_ID and HUKAMNAMA_APNS_TEAM_ID",
              file=sys.stderr)
        return None
    try:
        with open(path, encoding="ascii") as f:
            pem = f.read()
    except OSError as e:
        print(f"cannot read the APNs key file: {type(e).__name__}", file=sys.stderr)   # never the path's content
        return None
    from .push import APNs, TOPIC
    apns = APNs(pem, kid, team, os.environ.get("HUKAMNAMA_APNS_TOPIC", TOPIC))
    try:
        apns.provider_token()                     # fail now, not at 05:30 IST, if the key is unusable
    except Exception as e:
        print(f"the APNs key cannot sign a provider token: {type(e).__name__}", file=sys.stderr)
        return None
    return apns


if __name__ == "__main__":
    sys.exit(main())
