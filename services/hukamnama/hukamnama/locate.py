"""The locate key: how a source's Gurmukhi is compared with the corpus.

This is used ONLY to find where a Hukamnama sits in the corpus. It never produces text anyone
reads; what is served is always the corpus line itself. The table is deliberately tiny and every
entry is justified against the corpus (``tests/test_locate.py`` proves the corpus contains none
of the mapped-from characters, so a mapping can never merge two different corpus words):

* NFC, then drop zero-width characters (ZWJ, ZWNJ, ZWSP, BOM).
* U+0A51 GURMUKHI SIGN UDAAT -> U+0A4D U+0A39 (virama + ha, the subjoined "pairin haha").
  SGPC's pages write ``ਸਮ\u0a51ਾਰੈ`` where the printed Granth (and our corpus) has ``ਸਮ੍ਹਾਰੈ``:
  a legacy-font conversion that used the udaat code point for the subjoined-ha glyph.
* A stray ASCII ``i`` written before a Gurmukhi consonant (cluster) -> that cluster + U+0A3F SIHARI.
  In the legacy ASCII Gurmukhi fonts (GurbaniAkhar, AnmolLipi) ``i`` is the sihari, typed before
  the consonant it is drawn before. SGPC's converter left one behind on 29 Nov 2026 (#475/#476):
  ``ਤੀਨਿ ਸੰiਙਆ`` for the corpus's ``ਤੀਨਿ ਸੰਙਿਆ`` (Ang 609), and the day was never published. This
  is the same visual-to-logical sihari reorder the corpus pipeline makes from the PDF. The sihari
  goes after the whole cluster: a nukta and a subjoined letter (``iਕ੍ਰਪਾ`` -> ``ਕ੍ਰਿਪਾ``).
  Only ``i`` is repaired, and only before a consonant; any other Latin letter is left in place, so
  ``is_gurmukhi_text`` still rejects a page that is really in a legacy font.
* Danda forms (``॥`` ``।`` ``|``) are separators, not words.
* Verse numbers (Gurmukhi or ASCII digits) are markers, not words, in verse bodies. In headings
  (``ਮਹਲਾ ੫``) they are kept, because there they carry meaning.
"""
from __future__ import annotations

import re
import unicodedata

_ZERO_WIDTH = dict.fromkeys(map(ord, "\u200b\u200c\u200d\u2060\ufeff"))
_MAPPINGS = (("\u0a51", "\u0a4d\u0a39"),)
_CONS = "\u0a15-\u0a39\u0a59-\u0a5e"
# i + consonant [+ nukta] [+ virama + consonant [+ nukta]]: the cluster a legacy sihari precedes
_LEGACY_SIHARI = re.compile(f"i([{_CONS}]\u0a3c?(?:\u0a4d[{_CONS}]\u0a3c?)?)")
_SEPARATORS = re.compile(r"[\s।॥|]+")
_DIGITS = re.compile(r"^[੦-੯0-9]+$")

GURMUKHI_DIGITS = str.maketrans("੦੧੨੩੪੫੬੭੮੯", "0123456789")


def locate_text(s: str) -> str:
    s = unicodedata.normalize("NFC", s).translate(_ZERO_WIDTH)
    for a, b in _MAPPINGS:
        s = s.replace(a, b)
    s = _LEGACY_SIHARI.sub("\\1\u0a3f", s)
    return unicodedata.normalize("NFC", s)


def words(s: str, *, keep_numbers: bool = False) -> list[str]:
    """The locate-key word sequence of ``s``."""
    out = [w for w in _SEPARATORS.split(locate_text(s)) if w]
    if not keep_numbers:
        out = [w for w in out if not _DIGITS.match(w)]
    return out


def gurmukhi_int(s: str) -> int:
    """``"੬੭੩"`` → 673 (ASCII digits pass through)."""
    t = s.strip().translate(GURMUKHI_DIGITS)
    if not t.isdigit():
        raise ValueError(f"not a number: {s!r}")
    return int(t)


def non_gurmukhi_letters(s: str, context: int = 4) -> list[str]:
    """Each letter of ``s`` that is not Gurmukhi, with a little context: what a parse error names
    (29 Nov 2026 said only "legacy font?" for one stray ``i`` in a Unicode page)."""
    return [f"{c!r} in {s[max(0, i - context):i + context + 1]!r}"
            for i, c in enumerate(s) if c.isalpha() and not 0x0A00 <= ord(c) <= 0x0A7F]


def is_gurmukhi_text(s: str) -> bool:
    """True when the letters in ``s`` are Gurmukhi (a legacy ASCII font would fail this)."""
    letters = [c for c in s if c.isalpha()]
    return bool(letters) and all(0x0A00 <= ord(c) <= 0x0A7F for c in letters)
