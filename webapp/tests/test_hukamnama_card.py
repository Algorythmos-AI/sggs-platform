"""The home page's Hukamnama card (webapp/hukamnama_card.py): what it answers, how long it is cached."""
import http.client
import json
import os
import re
import shutil
import sys
import tempfile
import threading
import unittest
from datetime import datetime, timezone
from http.server import ThreadingHTTPServer
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import hukamnama_card as hc  # noqa: E402
import hukamnama_page as hp  # noqa: E402
import serve  # noqa: E402
from test_hukamnama_page import AFTER, AFTERNOON, API, BEFORE, DB, FIXTURE, FakeApi, R673, R680, corpus_lines, record  # noqa: E402

GURMUKHI = re.compile('[਀-੿]')


def first_verse(rng):
    """The first line of a range that is not a heading, straight from the corpus."""
    import sqlite3
    con = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
    try:
        return con.execute('SELECT gurmukhi FROM lines WHERE id BETWEEN ? AND ? AND NOT is_header ORDER BY id LIMIT 1',
                           rng).fetchone()[0]
    finally:
        con.close()


@unittest.skipUnless(os.path.isfile(DB), 'scripture DB not installed; run `make dataset`')
class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        with open(FIXTURE, encoding='utf-8') as f:
            shell = f.read()
        for lang in ('en', 'pa'):
            with open(os.path.join(self.tmp, f'{lang}.html'), 'w', encoding='utf-8') as f:
                f.write(shell.replace('<html lang="en">', f'<html lang="{lang}">'))
        for p in (mock.patch.object(hp, 'SHELL_DIR', self.tmp), mock.patch.dict(os.environ, {'HUKAMNAMA_API': API})):
            p.start(); self.addCleanup(p.stop)
        hp.reset()
        self.addCleanup(hp.reset)

    def api(self, **kw):
        fake = FakeApi(**kw)
        p = mock.patch.object(hp, 'FETCH', fake)
        p.start(); self.addCleanup(p.stop)
        return fake

    def card(self, query='', now=AFTER):
        return hc.card_for(query, now)


class Answers(Base):
    def test_today_is_the_proven_corpus_verse_never_the_apis_text(self):
        self.api(days={'2026-11-11': record('2026-11-11')})
        status, body, cache = self.card()
        self.assertEqual(status, 200)
        self.assertEqual(body['status'], 'today')
        self.assertEqual(body['date'], '2026-11-11')
        self.assertEqual(body['date_label'], '11 November 2026')
        self.assertEqual(body['url'], '/en/hukamnama/2026-11-11')
        self.assertEqual(body['opening_gurmukhi'], first_verse(R680))
        self.assertIn(body['opening_gurmukhi'], [g for _, g, _ in corpus_lines(*R680)])
        self.assertEqual(body['citation'], f"Sri Guru Granth Sahib Ji · Ang {body['ang']}")
        self.assertNotIn('NOT FROM THE CORPUS', json.dumps(body, ensure_ascii=False))
        self.assertNotIn('<', json.dumps(body, ensure_ascii=False))
        self.assertTrue(cache.startswith('public, max-age=') and int(cache.rsplit('=', 1)[1]) <= 60)

    def test_the_opening_line_is_never_a_heading(self):
        # R673 opens with heading lines; the card must skip them, as the page's first verse does.
        self.api(days={'2026-11-11': record('2026-11-11', R673)})
        _, body, _ = self.card()
        self.assertEqual(body['opening_gurmukhi'], first_verse(R673))

    def test_before_publication_the_latest_day_under_its_own_date_briefly_cached(self):
        self.api(days={'2026-11-10': record('2026-11-10', R673)}, latest='2026-11-10')
        status, body, cache = self.card(now=BEFORE)
        self.assertEqual((status, body['status'], body['date']), (200, 'latest', '2026-11-10'))
        self.assertEqual(body['url'], '/en/hukamnama/2026-11-10')
        self.assertEqual(cache, 'public, max-age=20, s-maxage=20')     # never the dated day's 86400
        self.assertEqual(self.card(now=AFTERNOON)[1]['status'], 'latest')

    def test_nothing_published_yet(self):
        self.api()
        self.assertEqual(self.card()[:2], (200, {'status': 'none'}))

    def test_a_mismatched_range_or_an_unreachable_api_answers_503_with_no_text(self):
        self.api(days={'2026-11-11': record('2026-11-11', range_sha256='0' * 64)})
        self.assertEqual(self.card(), (503, {}, 'no-store'))
        hp.reset()
        self.api(days={'2026-11-11': record('2026-11-11')}).down = True
        self.assertEqual(self.card(), (503, {}, 'no-store'))

    def test_todays_card_is_never_cached_past_amritsar_midnight(self):
        self.api(days={'2026-11-11': record('2026-11-11')})
        late = datetime(2026, 11, 11, 18, 29, 50, tzinfo=timezone.utc)      # 23:59:50 IST
        self.assertEqual(self.card(now=late)[2], 'public, max-age=10, s-maxage=10')

    def test_language(self):
        self.api(days={'2026-11-11': record('2026-11-11')})
        self.assertEqual(self.card('lang=pa')[1]['url'], '/pa/hukamnama/2026-11-11')
        self.assertEqual(self.card('lang=xx')[:2], (400, {}))
        self.assertEqual(self.card('lang=' + 'e' * 200)[:2], (400, {}))
        self.assertEqual(self.card('lang=<b>')[:2], (400, {}))

    def test_off_without_the_api_or_any_shell(self):
        self.api(days={'2026-11-11': record('2026-11-11')})
        with mock.patch.dict(os.environ, {'HUKAMNAMA_API': ''}):
            self.assertIsNone(self.card())
        for lang in ('en', 'pa'):
            os.remove(os.path.join(self.tmp, f'{lang}.html'))
        hp.reset()
        self.assertIsNone(self.card())


class Http(Base):
    def setUp(self):
        super().setUp()
        self.srv = ThreadingHTTPServer(('127.0.0.1', 0), serve.H)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)

    def get(self, path, headers=None, method='GET'):
        c = http.client.HTTPConnection('127.0.0.1', self.srv.server_address[1], timeout=10)
        self.addCleanup(c.close)
        c.request(method, path, headers=headers or {})
        r = c.getresponse()
        return r, r.read()

    def today(self):
        return datetime.now(timezone.utc).astimezone(hp.IST).date().isoformat()

    def test_json_headers_etag_head_and_unavailable(self):
        fake = self.api(days={self.today(): record(self.today())})
        r, body = self.get('/hukamnama-card.json?lang=en')
        self.assertEqual((r.status, r.getheader('Content-Type')), (200, 'application/json; charset=utf-8'))
        self.assertEqual(json.loads(body)['status'], 'today')
        self.assertEqual(r.getheader('Vercel-Cache-Tag'), 'hukamnama')
        self.assertEqual(r.getheader('X-Robots-Tag'), 'noindex')
        self.assertEqual(r.getheader('X-Frame-Options'), 'DENY')
        self.assertIsNone(r.getheader('Access-Control-Allow-Origin'))      # same-origin only
        r2, body2 = self.get('/hukamnama-card.json?lang=en', {'If-None-Match': r.getheader('ETag')})
        self.assertEqual((r2.status, body2), (304, b''))
        self.assertEqual(self.get('/hukamnama-card.json', method='HEAD')[1], b'')
        hp.reset()
        fake.down = True
        r3, body3 = self.get('/hukamnama-card.json')
        self.assertEqual((r3.status, r3.getheader('Retry-After'), r3.getheader('Cache-Control')), (503, '30', 'no-store'))
        self.assertIsNone(GURMUKHI.search(body3.decode('utf-8')))

    def test_an_unconfigured_server_leaves_it_to_the_static_site(self):
        with mock.patch.dict(os.environ, {'HUKAMNAMA_API': ''}):
            self.assertEqual(self.get('/hukamnama-card.json')[0].status, 404)


if __name__ == '__main__':
    unittest.main()
