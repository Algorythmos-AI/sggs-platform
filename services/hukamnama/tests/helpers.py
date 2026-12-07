import os
import pathlib
import unittest
from datetime import datetime, timezone

from hukamnama.sources import Fetched

HERE = pathlib.Path(__file__).parent
FIX = HERE / "fixtures"
REPO = HERE.parents[2]
DB = os.environ.get("HUKAMNAMA_TEST_DB") or str(REPO / "db" / "sggs.sqlite")
HAS_DB = pathlib.Path(DB).is_file()
needs_db = unittest.skipUnless(HAS_DB, f"scripture DB not installed ({DB}); run `make dataset`")


def fixture(name: str) -> str:
    return (FIX / name).read_text(encoding="utf-8")


def utc(*a) -> datetime:
    return datetime(*a, tzinfo=timezone.utc)


class FakeFetcher:
    """Serves scripted page bodies per URL; ``pages[url]`` may be swapped mid-test."""
    def __init__(self, pages: dict):
        self.pages = dict(pages)
        self.calls: list[str] = []

    def __call__(self, url, etag=None):
        self.calls.append(url)
        body = self.pages.get(url)
        if isinstance(body, Exception):
            raise body
        if body is None:
            return Fetched(503, None, None, utc(2026, 1, 1))
        return Fetched(200, body, None, utc(2026, 1, 1))


def home_2026_11_29() -> str:
    """The sgpc.net marquee for Sunday 29 Nov 2026, rebuilt on the 9 Nov page from SGPC's own archive
    record for the day (heading, the first verse up to ॥੧॥, footer, Ang 609). SGPC's page for that
    morning is only in the service's archive (#475/#476)."""
    home = fixture("sgpc-home-2026-11-09.html")
    s = home.index("ਧਨਾਸਰੀ ਮਹਲਾ ੫॥")
    e = home.index("(ਅੰਗ: ੬੭੩)") + len("(ਅੰਗ: ੬੭੩)")
    return (home[:s] + "ਸੋਰਠਿ ਮਹਲਾ ੫ ॥\n"
            "ਪੁਤ੍ਰ ਕਲਤ੍ਰ ਲੋਕ ਗ੍ਰਿਹ ਬਨਿਤਾ ਮਾਇਆ ਸਨਬੰਧੇਹੀ ॥ ਅੰਤ ਕੀ ਬਾਰ ਕੋ ਖਰਾ ਨ ਹੋਸੀ ਸਭ ਮਿਥਿਆ ਅਸਨੇਹੀ ॥੧॥\n"
            "ਐਤਵਾਰ, ੧੪ ਮੱਘਰ (ਸੰਮਤ ੫੫੮ ਨਾਨਕਸ਼ਾਹੀ) ੨੯ ਨਵੰਬਰ, ੨੦੨੬ (ਅੰਗ: ੬੦੯)" + home[e:])


def home_2026_12_06() -> str:
    """The sgpc.net marquee for Sunday 6 Dec 2026 (Ang 722), rebuilt the same way: heading, the first
    verse up to ॥੧॥ (corpus lines 31073-31077), footer. The archive keeps hs.sgpc.net pages only."""
    home = fixture("sgpc-home-2026-11-09.html")
    s = home.index("ਧਨਾਸਰੀ ਮਹਲਾ ੫॥")
    e = home.index("(ਅੰਗ: ੬੭੩)") + len("(ਅੰਗ: ੬੭੩)")
    return (home[:s] + "ਤਿਲੰਗ ਮਃ ੧ ॥\n"
            "ਇਆਨੜੀਏ ਮਾਨੜਾ ਕਾਇ ਕਰੇਹਿ ॥ ਆਪਨੜੈ ਘਰਿ ਹਰਿ ਰੰਗੋ ਕੀ ਨ ਮਾਣੇਹਿ ॥ ਸਹੁ ਨੇੜੈ ਧਨ ਕੰਮਲੀਏ ਬਾਹਰੁ ਕਿਆ ਢੂਢੇਹਿ ॥ "
            "ਭੈ ਕੀਆ ਦੇਹਿ ਸਲਾਈਆ ਨੈਣੀ ਭਾਵ ਕਾ ਕਰਿ ਸੀਗਾਰੋ ॥ ਤਾ ਸੋਹਾਗਣਿ ਜਾਣੀਐ ਲਾਗੀ ਜਾ ਸਹੁ ਧਰੇ ਪਿਆਰੋ ॥੧॥\n"
            "ਐਤਵਾਰ, ੨੧ ਮੱਘਰ (ਸੰਮਤ ੫੫੮ ਨਾਨਕਸ਼ਾਹੀ) ੬ ਦਸੰਬਰ, ੨੦੨੬ (ਅੰਗ: ੭੨੨)" + home[e:])
