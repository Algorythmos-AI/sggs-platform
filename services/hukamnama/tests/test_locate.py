import unicodedata
import unittest

import re

from hukamnama.locate import _CONS, gurmukhi_int, is_gurmukhi_text, locate_text, non_gurmukhi_letters, words
from tests.helpers import DB, needs_db


class LocateTests(unittest.TestCase):
    def test_udaat_is_read_as_subjoined_ha(self):
        self.assertEqual(words("ਸਮ\u0a51ਾਰੈ"), ["ਸਮ੍ਹਾਰੈ"])

    def test_zero_width_and_nfc(self):
        nfd = unicodedata.normalize("NFD", "ਸ਼ਬਦ")
        self.assertEqual(locate_text("ਸ\u200dਬ\u200cਦ"), "ਸਬਦ")
        self.assertEqual(locate_text(nfd), unicodedata.normalize("NFC", nfd))

    def test_dandas_and_verse_numbers_are_not_words(self):
        self.assertEqual(words("ਗਾਈ ॥੧॥ ਰਹਾਉ ॥"), ["ਗਾਈ", "ਰਹਾਉ"])
        self.assertEqual(words("ਗਾਈ || 1 ||"), ["ਗਾਈ"])
        self.assertEqual(words("ਗਾਈ।।੨।।"), ["ਗਾਈ"])

    def test_heading_numbers_are_kept_when_asked(self):
        self.assertEqual(words("ਧਨਾਸਰੀ ਮਹਲਾ ੫॥", keep_numbers=True), ["ਧਨਾਸਰੀ", "ਮਹਲਾ", "੫"])
        self.assertNotEqual(words("ਮਹਲਾ ੫ ॥", keep_numbers=True), words("ਮਹਲਾ ੪ ॥", keep_numbers=True))

    def test_idempotent(self):
        s = "ਤੁਮ\u0a51 ਕਰਹੁ ਦਇਆ ॥੧॥"
        self.assertEqual(words(" ".join(words(s))), words(s))
        self.assertEqual(locate_text(locate_text(s)), locate_text(s))

    def test_numbers_and_script(self):
        self.assertEqual(gurmukhi_int("੬੭੩"), 673)
        self.assertTrue(is_gurmukhi_text("ਪਾਨੀ ਪਖਾ ॥੧॥"))
        self.assertFalse(is_gurmukhi_text("pwnI pKw pIsau"))      # a legacy ASCII Gurmukhi font

    def test_a_stray_legacy_sihari_is_read_in_logical_order(self):
        # 29 Nov 2026 (#475/#476): SGPC's page wrote ਸੰiਙਆ, a legacy-font sihari its converter missed
        self.assertEqual(words("ਤੀਨਿ ਸੰiਙਆ ਕਰਿ ਦੇਹੀ ਕੀਨੀ"), ["ਤੀਨਿ", "ਸੰਙਿਆ", "ਕਰਿ", "ਦੇਹੀ", "ਕੀਨੀ"])
        self.assertEqual(locate_text("iਕ੍ਰਪਾ"), "ਕ੍ਰਿਪਾ")              # after the subjoined letter
        self.assertEqual(locate_text("iਜ਼ੰਦ"), locate_text("ਜ਼ਿੰਦ"))      # after the nukta (both forms)
        self.assertEqual(locate_text("iਜ\u0a3cੰਦ"), locate_text("ਜ਼ਿੰਦ"))
        self.assertTrue(is_gurmukhi_text(locate_text("ਤੀਨਿ ਸੰiਙਆ ॥")))
        s = "ਸੰiਙਆ iਕ੍ਰਪਾ"
        self.assertEqual(locate_text(locate_text(s)), locate_text(s))

    def test_nothing_else_latin_is_repaired(self):
        # only i, and only straight before a Gurmukhi consonant: anything else stays and is rejected
        for s in ("ਸੰਙਆi", "ਸੰ i ਙਆ", "ਸੰiਆ", "ia ਕਰਿ", "ਸੰIਙਆ", "ਸੰfਙਆ", "pwnI pKw pIsau", "iksY"):
            self.assertFalse(is_gurmukhi_text(locate_text(s)), s)
        self.assertEqual(non_gurmukhi_letters("ਸੰIਙਆ"), ["'I' in 'ਸੰIਙਆ'"])
        self.assertEqual(non_gurmukhi_letters("ਸੰਙਿਆ"), [])

    @needs_db
    def test_every_corpus_sihari_comes_back_from_its_legacy_order(self):
        # Write each corpus word with its sihari in legacy (visual) order, before the cluster, and the
        # locate key must give the corpus word back. One word stores the sihari before a virama, as the
        # source prints it (ਭਿ੍ਗਤ, Ang 1403); a stray i there reads differently and the day holds.
        import sqlite3
        con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
        found = {w for (g,) in con.execute("SELECT gurmukhi FROM lines") for w in g.split() if "\u0a3f" in w}
        visual = re.compile(f"([{_CONS}]\u0a3c?(?:\u0a4d[{_CONS}]\u0a3c?)?)\u0a3f")
        self.assertGreater(len(found), 8000)
        missed = sorted(w for w in found if locate_text(visual.sub(r"i\1", w)) != w)
        self.assertEqual(missed, ["ਭਿ੍ਗਤ"])

    @needs_db
    def test_corpus_has_none_of_the_mapped_or_stripped_characters(self):
        # if the corpus ever held one of these, the locate key could merge two different words
        import sqlite3
        con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
        text = "".join(g for (g,) in con.execute("SELECT gurmukhi FROM lines"))
        for ch in "\u0a51\u200b\u200c\u200d\u2060\ufeff":
            self.assertNotIn(ch, text, f"U+{ord(ch):04X} appeared in the corpus: review locate.py")
        self.assertEqual(unicodedata.normalize("NFC", text), text)
        # the legacy-sihari repair reads an ASCII i: the corpus must hold no Latin letter at all
        self.assertEqual([c for c in set(text) if c.isascii() and c.isalpha()], [])


if __name__ == "__main__":
    unittest.main()
