# -*- coding: utf-8 -*-
"""The Hukamnama card: /hukamnama-card.json, what the home page's hero card shows.

    GET /hukamnama-card.json?lang=en      →  {"status": "today", "date": "2026-12-05", ...}

The home page is a static file and its Content-Security-Policy only lets it fetch from this
site, so the card asks here (same origin) rather than the public API. The answer is the same
day, by the same rules, as ``/{lang}/hukamnama`` (``hukamnama_page.day_state``):

  * ``status`` is ``today`` when today's Hukamnama (the Amritsar date) is published, ``latest``
    before then (the most recent day, under its own date), or ``none`` when there is no day yet.
  * The opening line is the first verse line of the range — never a heading — read from this
    server's corpus after the whole range hashed to the published ``range_sha256``. Nothing of
    the API's own text is used, and the line is never shortened.
  * A day that cannot be proven answers 503 with no text; the card then keeps its static form.

Off (the path is left to the static site, i.e. 404) unless ``HUKAMNAMA_API`` is set and the
language has a page shell. Never indexed; cached as briefly as the page it stands for.
"""
import hashlib
import json
import sys
from datetime import datetime, timezone
from urllib.parse import parse_qs

import hukamnama_page as hp

PATH = '/hukamnama-card.json'


def _lang(query):
    """The ``lang`` asked for ('en' when none), or None when the query is malformed."""
    if len(query or '') > 100:
        return None
    q = parse_qs(query or '', keep_blank_values=False, max_num_fields=4)
    return (q.get('lang') or ['en'])[-1]


def _day_json(strings, lang, status, day):
    verse = next(x for x in day['lines'] if not x['heading'])     # _prove guarantees one exists
    d = day['date']
    return {'status': status, 'date': d.isoformat(), 'date_label': hp._date_text(strings, d),
            'ang': day['ang'], 'raag': day['raag'] or None, 'citation': hp._fmt(strings['citation'], ang=day['ang']),
            'opening_gurmukhi': verse['gurmukhi'], 'url': f'/{lang}/hukamnama/{d.isoformat()}'}


def card_for(query, now):
    """(status, payload dict, cache), or None when the card is not served by this server."""
    if not hp.api_base():
        return None
    lang = _lang(query)
    if lang is None:
        return 400, {}, 'no-store'
    loaded = hp.load_shell(lang)
    if loaded is None:
        return (400, {}, 'no-store') if hp.load_shell('en') else None
    strings = loaded[1]
    today = hp.amritsar_now(now).date()
    try:
        kind, value = hp.day_state(today, today)
        if kind == 'published':
            return 200, _day_json(strings, lang, 'today', value), hp._cache_for('today', now)
        if value is None or value >= today or value < hp.EARLIEST:
            return 200, {'status': 'none'}, hp._cache_for('none', now)
        kind, latest = hp.day_state(value, today)
        if kind != 'published':
            return 200, {'status': 'none'}, hp._cache_for('none', now)
        # "latest" stands in for today: cached as briefly as a pending page (never the dated day's
        # long s-maxage), so the card turns to today within seconds of the morning's publication.
        return 200, _day_json(strings, lang, 'latest', latest), hp._cache_for('latest', now)
    except hp.Unavailable:
        return 503, {}, 'no-store'


def respond(handler, url_path, query='', now=None):
    """Serve the request if it is the card and this server is configured for it. Returns True
    when a response was written; False leaves the path to the static site."""
    if url_path != PATH:
        return False
    try:
        result = card_for(query, now or datetime.now(timezone.utc))
    except Exception:
        import traceback
        traceback.print_exc(file=sys.stderr)
        result = (503, {}, 'no-store')
    if result is None:
        return False
    status, payload, cache = result
    raw = json.dumps(payload, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    etag = None
    if status == 200:
        etag = '"' + hashlib.sha256(raw).hexdigest()[:32] + '"'
        if handler.headers.get('If-None-Match') == etag:
            status, raw = 304, b''
    handler.send_response(status)
    handler.send_header('Content-Type', 'application/json; charset=utf-8')
    handler.send_header('Content-Length', str(len(raw)))
    handler.send_header('Cache-Control', cache)
    handler.send_header('Vercel-Cache-Tag', hp.CACHE_TAG)
    handler.send_header('X-Robots-Tag', 'noindex')
    if etag:
        handler.send_header('ETag', etag)
    if status == 503:
        handler.send_header('Retry-After', '30')
    handler._sec_headers()
    handler.end_headers()
    if handler.command != 'HEAD':
        handler.wfile.write(raw)
    return True
