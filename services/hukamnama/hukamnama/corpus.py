"""The fidelity gate: map a source candidate onto corpus lines, exactly, by the narrow variant tier, or not at all.

A match means the candidate's verse words equal, word for word under the locate key, a run of
consecutive corpus lines that ends on a line boundary. It starts on a verse, or on a printed
label line (ਸਲੋਕ ਮਃ ੪ ॥, ਪਉੜੀ ॥) when the source prints the label among the verses.
The served range then gains the shabad's printed heading run from the corpus, when it opens one.
Anything less than exact is ``NoMatch``. One narrow tier follows it (``resolve_variant``): a page that
equals one corpus run but for one or two vowel signs, unambiguously; anything else the engine holds
for the owner. The served text is the corpus lines themselves, hashed so the phone can prove it holds
the same bytes (``range_sha256``) from the same corpus (``scripture_sha256``).
"""
from __future__ import annotations

import hashlib
import re
import sqlite3
from dataclasses import dataclass

from .locate import words
from .sources import Candidate

ANG_SLACK_BEFORE = 1    # SGPC's Ang may name the page a shabad ends on…
ANG_SLACK_AFTER = 1     # …or our pagination may start it a page later
SPAN_AFTER = 3          # a long shabad or a Vaar unit may run on for pages
NEAR_MAX_DIFFS = 3      # a hold names the nearest run only when it differs in this few words


@dataclass(frozen=True)
class Line:
    id: int
    ang: int
    comp_id: int
    is_header: bool
    gurmukhi: str
    translit: str
    is_rahao: bool = False


@dataclass(frozen=True)
class Resolution:
    ang: int                    # the Ang of the first verse, as printed in our corpus (the citation)
    first_line_id: int          # includes the printed heading run when the shabad opens its composition
    last_line_id: int
    comp_id: int
    opening_line_id: int
    opening_gurmukhi: str       # verbatim corpus text of the first verse
    opening_translit: str
    range_sha256: str
    line_count: int
    heading_included: bool
    # The shabad's ਰਹਾਉ couplet, verbatim corpus lines (display only: the widget's refrain). Empty
    # when the range has no rahao or more than one, or for decisions stored before it existed.
    rahao_gurmukhi: tuple[str, ...] = ()

    def key(self) -> str:
        return f"{self.first_line_id}-{self.last_line_id}-{self.range_sha256}"


@dataclass(frozen=True)
class NearMatch:
    """Diagnosis only, never a decision: the corpus run that comes closest to an unmatched page.

    It has the same number of words as the page and differs at ``diffs`` (word index, page word,
    corpus word). The owner reads it in the hold alert and decides; nothing publishes from it.
    """
    first_line_id: int
    last_line_id: int
    diffs: tuple[tuple[int, str, str], ...]

    def describe(self, total: int) -> str:
        n = len(self.diffs)
        words_ = "; ".join(f"word {i + 1}/{total} {a} (source) vs {b} (corpus)" for i, a, b in self.diffs)
        return (f"nearest run lines {self.first_line_id}-{self.last_line_id} "
                f"differs in {n} word{'s' if n != 1 else ''}: {words_}")


@dataclass(frozen=True)
class NoMatch:
    reason: str
    near: NearMatch | None = None


def open_ro(path: str) -> sqlite3.Connection:
    con = sqlite3.connect(f"file:{path}?mode=ro&immutable=1", uri=True, check_same_thread=False)
    con.execute("PRAGMA query_only = ON")
    return con


def scripture_sha256(con: sqlite3.Connection) -> str:
    """Byte-identical to gurbani-soul-ios ``pipeline/build_ios_db.py:scripture_checksum``: it binds
    every line id to its verbatim text, so equal values prove the same ids carry the same text."""
    h = hashlib.sha256()
    for lid, g in con.execute("SELECT id, gurmukhi FROM lines ORDER BY id"):
        h.update(str(lid).encode()); h.update(b"\x00"); h.update((g or "").encode("utf-8")); h.update(b"\n")
    return h.hexdigest()


def range_sha256(texts: list[str]) -> str:
    """sha256 of the range's verbatim lines joined by ``\\n`` (UTF-8; the corpus is already NFC).
    The same definition runs on the phone before it renders a range."""
    return hashlib.sha256("\n".join(texts).encode("utf-8")).hexdigest()


def _lines(con: sqlite3.Connection, sql: str, args: tuple) -> list[Line]:
    return [Line(r[0], r[1], r[2], bool(r[3]), r[4] or "", r[5] or "", bool(r[6]))
            for r in con.execute(f"SELECT id, ang, comp_id, is_header, gurmukhi, translit, is_rahao FROM lines {sql}", args)]


_VERSE_END = re.compile(r"॥[੦-੯]+॥$")
# ॥੨॥੩॥, ॥੪॥੧॥੧੨॥ — a closing run with two or more numbers ends a numbered shabad (verse count,
# then the shabad's own number); a single ॥੨॥ ends a verse only.
_SHABAD_END = re.compile(r"॥\s*[੦-੯]+\s*॥(?:\s*[੦-੯]+\s*॥)+\s*$")


def closes_shabad(line: str) -> bool:
    """Does this verse line close a numbered shabad? Bhagat bani (and a few other runs) keep several
    shabads under one heading, so one ``comp_id`` can hold many; this marker is where each ends."""
    return bool(_SHABAD_END.search(line))   # ॥੧॥ — closes a numbered verse, so a refrain starts after it
RAHAO_MAX_LINES = 3


def rahao_block(rng: list[Line]) -> tuple[str, ...]:
    """The range's one ਰਹਾਉ couplet: the line marked rahao plus the verse lines just before it, back
    to the previous numbered verse end or heading (at most ``RAHAO_MAX_LINES``). Nothing is guessed:
    no rahao, or more than one, gives ``()``."""
    idx = [i for i, x in enumerate(rng) if x.is_rahao]
    if len(idx) != 1:
        return ()
    start = end = idx[0]
    while start > 0 and not rng[start - 1].is_header and not _VERSE_END.search(rng[start - 1].gurmukhi):
        start -= 1
    if end - start + 1 > RAHAO_MAX_LINES:
        return ()
    return tuple(x.gurmukhi for x in rng[start:end + 1])


def lines_in_range(con: sqlite3.Connection, first: int, last: int) -> list[Line]:
    if first > last or last - first > 400:
        raise ValueError("bad range")
    got = _lines(con, "WHERE id BETWEEN ? AND ? ORDER BY id", (first, last))
    if [x.id for x in got] != list(range(first, last + 1)):
        raise ValueError("range has gaps or ids missing from this corpus")
    return got


def resolution_for_range(con: sqlite3.Connection, first: int, last: int) -> Resolution:
    """Build the served record for an explicit range (owner approval, or after a match)."""
    rng = lines_in_range(con, first, last)
    verses = [x for x in rng if not x.is_header]
    if not verses:
        raise ValueError("range holds no verse")
    o = verses[0]
    return Resolution(ang=o.ang, first_line_id=first, last_line_id=last, comp_id=o.comp_id,
                      opening_line_id=o.id, opening_gurmukhi=o.gurmukhi, opening_translit=o.translit,
                      range_sha256=range_sha256([x.gurmukhi for x in rng]), line_count=len(rng),
                      heading_included=rng[0].is_header, rahao_gurmukhi=rahao_block(rng))


def _window(con: sqlite3.Connection, cand: Candidate) -> tuple[list[Line], list[list[str]]]:
    window = _lines(con, "WHERE ang BETWEEN ? AND ? ORDER BY id",
                    (cand.ang - ANG_SLACK_BEFORE, cand.ang + ANG_SLACK_AFTER + SPAN_AFTER))
    return window, [words(x.gurmukhi) for x in window]


def _run(window: list[Line], lw: list[list[str]], i: int, n: int) -> tuple[int, list[str], list[int]]:
    """Whole consecutive lines from ``i`` until at least ``n`` words: (last index, words, each word's line id).
    Never bridges an id gap."""
    acc: list[str] = []
    ids: list[int] = []
    j = i
    while j < len(window) and len(acc) < n:
        if j > i and window[j].id != window[j - 1].id + 1:
            break                                        # never bridge an id gap
        acc.extend(lw[j])
        ids.extend([window[j].id] * len(lw[j]))
        j += 1
    return j - 1, acc, ids


def _in_ang_slack(cand: Candidate, line: Line) -> bool:
    return cand.ang - ANG_SLACK_BEFORE <= line.ang <= cand.ang + ANG_SLACK_AFTER


def resolve(con: sqlite3.Connection, cand: Candidate) -> Resolution | NoMatch:
    target = list(cand.body_words)
    if not target:
        return NoMatch("candidate has no verse words")
    window, lw = _window(con, cand)
    matches: list[tuple[int, int]] = []
    for i, start in enumerate(window):
        if not _in_ang_slack(cand, start):
            continue
        if not lw[i] or lw[i][0] != target[0]:
            continue
        # A run may open on a printed label line when the source prints it inside the verses: a
        # Vaar unit on hs.sgpc.net reads ਸਲੋਕ ਮਃ ੪ ॥ … ਮਃ ੩ ॥ … ਪਉੜੀ ॥ … (19 Nov 2026, Ang 849),
        # and the corpus files each label as a heading line. Every word still has to match.
        j, acc, _ = _run(window, lw, i, len(target))
        if acc == target:
            matches.append((i, j))
    if not matches:
        reason = f"no exact run of corpus lines near Ang {cand.ang} equals the source verses"
        near = _nearest(cand, window, lw, target)
        return NoMatch(f"{reason}; {near.describe(len(target))}" if near else reason, near)
    if len(matches) > 1:
        return NoMatch(f"{len(matches)} exact runs match (ambiguous)")
    return _served(con, cand, window, *matches[0])


def _served(con: sqlite3.Connection, cand: Candidate, window: list[Line], i: int, j: int) -> Resolution | NoMatch:
    """The served record for the matched run ``window[i..j]``: it must end a composition, and it
    gains the shabad's printed heading run from the corpus. Shared by the exact and variant tiers."""
    last = window[j]
    nxt = _lines(con, "WHERE id = ?", (last.id + 1,))
    if nxt and not (nxt[0].is_header or nxt[0].comp_id != last.comp_id or closes_shabad(last.gurmukhi)):
        # a page saved half-way can end exactly on a verse; a Hukamnama ends where a composition
        # (shabad, or a Vaar's pauri) ends, so the next corpus line must open something new — or
        # the last line closes a numbered shabad inside a longer composition (॥੨॥੩॥: 14 Nov 2026,
        # Bhagat Kabir on Ang 692, comp 2743 holds several shabads under one heading)
        return NoMatch(f"source ends mid-composition at line {last.id} (incomplete page?)")
    first = heading_run_start(con, window[i])
    if first == window[i].id and cand.title and i > 0 and window[i - 1].is_header \
            and window[i - 1].id == first - 1 \
            and words(window[i - 1].gurmukhi, keep_numbers=True) == words(cand.title, keep_numbers=True):
        first = window[i - 1].id      # a heading filed under another composition id, named by the source
    return resolution_for_range(con, first, window[j].id)


# -- the variant tier (C1, approved by the owner 2026-12-07) ------------------------------------
# SGPC's page sometimes differs from the printed Granth by a vowel sign: ਐਸੇ for ਐਸੈ (6 Dec 2026,
# Ang 722), ਨਾਨਕੁ for ਨਾਨਕ (10 Nov 2026, Ang 678). The page is still only a locator: what is served
# is the corpus run, never SGPC's spelling. Every rule below must hold, or the day is held as before.
VOWEL_SIGNS = frozenset("\u0a3e\u0a3f\u0a40\u0a41\u0a42\u0a47\u0a48\u0a4b\u0a4c")  # ਾ ਿ ੀ ੁ ੂ ੇ ੈ ੋ ੌ
VARIANT_MIN_WORDS = 20          # a shorter page never takes the variant tier
VARIANT_TWO_FROM = 40           # 2 differing words from this many page words, else 1
VARIANT_MAX_DIFFS = 2


def matra_skeleton(w: str) -> str:
    """``w`` without the nine vowel signs. Deliberately narrower than the website's search skeleton:
    virama (ਪ੍ਰ ≠ ਪਰ), nukta, tippi, bindi, addak, udaat and independent vowels all stay."""
    return "".join(c for c in w if c not in VOWEL_SIGNS)


@dataclass(frozen=True)
class Variant:
    """A page that equals one corpus run except for a few vowel signs. ``resolution`` is the corpus
    run as served (heading included, like any day); ``diffs`` is (word index, source word, corpus
    word, corpus line id) — the audit trail, for the owner only."""
    resolution: Resolution
    diffs: tuple[tuple[int, str, str, int], ...]
    total: int

    def reason(self) -> str:
        words_ = "; ".join(f"word {k + 1}/{self.total} {a} (source) vs {b} (corpus), line {lid}"
                           for k, a, b, lid in self.diffs)
        return f"SGPC page variant, published from the corpus: {words_}"


def resolve_variant(con: sqlite3.Connection, cand: Candidate) -> Variant | NoMatch:
    """The variant tier, used only for a page ``resolve`` cannot match exactly. Publishes when:

    1. a run of whole consecutive corpus lines starting on a verse in the Ang window has exactly
       the page's word count;
    2. at most 2 words differ (1 when the page has fewer than 40 words; never under 20 words);
    3. each differing pair is identical once the nine vowel signs are removed;
    4. exactly one run of that word count in the window comes within ``NEAR_MAX_DIFFS`` words of
       the page (any kind of difference), and it is that run;
    5. it ends a composition and gains its printed heading run, exactly as an exact match does.
    The timing and the sgpc.net veto (rule 6) are the engine's.
    """
    target = list(cand.body_words)
    n = len(target)
    if n < VARIANT_MIN_WORDS:
        return NoMatch(f"variant tier: page has {n} words (< {VARIANT_MIN_WORDS})")
    allowed = VARIANT_MAX_DIFFS if n >= VARIANT_TWO_FROM else 1
    window, lw = _window(con, cand)
    close: list[tuple[int, int, tuple]] = []
    for i, start in enumerate(window):
        if not lw[i] or not _in_ang_slack(cand, start):
            continue
        j, acc, ids = _run(window, lw, i, n)
        if len(acc) != n:
            continue
        diffs = tuple((k, a, b, ids[k]) for k, (a, b) in enumerate(zip(target, acc)) if a != b)
        if len(diffs) <= NEAR_MAX_DIFFS:
            close.append((i, j, diffs))
    if len(close) != 1:
        return NoMatch(f"variant tier: {len(close)} runs within {NEAR_MAX_DIFFS} words (need exactly 1)")
    i, j, diffs = close[0]
    if window[i].is_header:
        return NoMatch("variant tier: the nearest run starts on a heading line")
    if not 0 < len(diffs) <= allowed:
        return NoMatch(f"variant tier: {len(diffs)} differing words (allowed {allowed} for {n} words)")
    if any(matra_skeleton(a) != matra_skeleton(b) for _, a, b, _ in diffs):
        return NoMatch("variant tier: a differing word differs beyond vowel signs")
    served = _served(con, cand, window, i, j)
    if isinstance(served, NoMatch):
        return NoMatch(f"variant tier: {served.reason}")
    return Variant(served, diffs, n)


HEADING_RUN_MAX = 4     # the longest printed heading run: raag/title, ghar, ੴ invocation, a label


def heading_run_start(con: sqlite3.Connection, verse: Line) -> int:
    """Where the printed heading of the shabad that ``verse`` opens starts: the run of heading lines
    directly before it that share its ``comp_id`` (the corpus files a composition's heading run under
    the composition it opens). A verse that does not open its composition, such as a later shabad
    under one Bhagat heading, has no such run and keeps its own id. The heading comes from the corpus,
    never from the source's title: 17 Nov 2026, Ang 604, the run is ਸੋਰਠਿ ਮਹਲਾ ੪ ਘਰੁ ੧ + ੴ."""
    before = _lines(con, "WHERE id BETWEEN ? AND ? ORDER BY id DESC",
                    (verse.id - HEADING_RUN_MAX, verse.id - 1))
    first, want = verse.id, verse.id - 1
    for x in before:
        if x.id != want or not x.is_header or x.comp_id != verse.comp_id:
            break
        first, want = x.id, x.id - 1
    return first


def _nearest(cand: Candidate, window: list[Line], lw: list[list[str]], target: list[str]) -> NearMatch | None:
    """The single run of whole corpus lines, starting on a verse in the Ang window, with exactly
    the page's word count and the fewest differing words (at most ``NEAR_MAX_DIFFS``). A tie, or
    nothing that close, gives None: a diagnosis must never point at the wrong shabad either."""
    best: list[tuple[int, int, int, tuple]] = []
    for i, start in enumerate(window):
        if not lw[i] or not (cand.ang - ANG_SLACK_BEFORE <= start.ang <= cand.ang + ANG_SLACK_AFTER):
            continue
        acc: list[str] = []
        j = i
        while j < len(window) and len(acc) < len(target):
            if j > i and window[j].id != window[j - 1].id + 1:
                break
            acc.extend(lw[j])
            j += 1
        if len(acc) != len(target):
            continue
        diffs = tuple((k, a, b) for k, (a, b) in enumerate(zip(target, acc)) if a != b)
        if len(diffs) <= NEAR_MAX_DIFFS:
            best.append((len(diffs), window[i].id, window[j - 1].id, diffs))
    if not best:
        return None
    best.sort(key=lambda b: b[0])
    if len(best) > 1 and best[1][0] == best[0][0]:
        return None
    _, first, last, diffs = best[0]
    return NearMatch(first, last, diffs)


def _openings(res: Resolution, con: sqlite3.Connection, need: int,
              variant: Variant | None = None) -> list[tuple[int, list[str]]]:
    """(start line id, words) for every place the marquee's opening may begin: it drops its heading up
    to the first ॥ and keeps the rest, so that is any printed heading line of the range (ਸਲੋਕ ਮਃ ੪ ॥ in
    a Vaar) or the first verse. With ``variant``, the verse words read as hs.sgpc.net printed them."""
    rng = lines_in_range(con, res.first_line_id, res.last_line_id)
    lw = [words(x.gurmukhi) for x in rng]
    first = next(k for k, x in enumerate(rng) if x.id == res.opening_line_id)
    if variant is not None:                 # diffs count from the first verse, as the page does
        at = [(k, p) for k in range(first, len(rng)) for p in range(len(lw[k]))]
        for n, source, corpus, line_id in variant.diffs:
            k, p = at[n]
            if rng[k].id != line_id or lw[k][p] != corpus:
                raise ValueError("variant does not belong to this resolution")
            lw[k][p] = source
    out = []
    for k in range(first + 1):
        body: list[str] = []
        for line in lw[k:]:
            body.extend(line)
            if len(body) >= need:
                break
        out.append((rng[k].id, body))
    return out


def agrees(res: Resolution, veto: Candidate, con: sqlite3.Connection, variant: Variant | None = None) -> bool:
    """Does a veto source (the sgpc.net marquee: Ang + opening words) agree with a resolution?

    Word for word, against the corpus. On a variant day (``variant``) it also agrees when it equals
    the run exactly as hs.sgpc.net printed it: SGPC's two pages then say the same thing, and those
    spellings already passed every rule of the variant tier (16 Dec 2026, Ang 608: both pages have ਕਿਸ
    … ਕਿਸੁ for the corpus's ਕਿਸੁ … ਕਿਸ). No other difference is tolerated, not even a vowel sign."""
    if not (veto.ang - ANG_SLACK_BEFORE <= res.ang <= veto.ang + ANG_SLACK_AFTER):
        return False
    want = list(veto.body_words)
    readings = _openings(res, con, len(want))
    if variant is not None:
        readings += _openings(res, con, len(want), variant)
    return any(body[:len(want)] == want for _, body in readings)


def disagreement(res: Resolution, veto: Candidate, con: sqlite3.Connection,
                 variant: Variant | None = None) -> str:
    """Why a veto does not agree, in words the owner can check: the Ang, or the first word where
    the marquee's opening and the range's opening verse part (#406: 13 Nov 2026 held with both
    sources on Ang 682 and no words recorded)."""
    if not (veto.ang - ANG_SLACK_BEFORE <= res.ang <= veto.ang + ANG_SLACK_AFTER):
        return f"hs Ang {res.ang}, sgpc.net Ang {veto.ang}"
    want = list(veto.body_words)
    # the same readings agrees() tries; the one that agrees longest names the word that really differs
    readings = [(start, body, "corpus") for start, body in _openings(res, con, len(want))]
    if variant is not None:
        readings += [(start, body, "hs.sgpc.net's spelling of corpus")
                     for start, body in _openings(res, con, len(want), variant)]
    best: tuple[int, int, list[str], str] | None = None
    for start, body, reading in readings:
        n = next((i for i, (a, b) in enumerate(zip(want, body)) if a != b), min(len(want), len(body)))
        if best is None or n > best[0]:
            best = (n, start, body, reading)
    n, start, body, reading = best
    if n < min(len(want), len(body)):
        return (f"same Ang {veto.ang}; sgpc.net opening word {n + 1}/{len(want)} {want[n]} vs {body[n]} "
                f"({reading} line {start}+)")
    return f"same Ang {veto.ang}; sgpc.net opening has {len(want)} words, the range {len(body)}"
