import unittest
from datetime import date

from hukamnama.sources import ParseError, parse_hs, parse_mukhwak
from tests.helpers import fixture, home_2026_11_29

HS = fixture("hs-2026-11-09.html")
HOME = fixture("sgpc-home-2026-11-09.html")
HOME_FRIDAY = fixture("sgpc-home-2026-11-20.html")   # a Friday: weekday written with U+0A36
HS_29 = fixture("hs-2026-11-29.html")                 # SGPC's own text, with a stray legacy sihari


class HsParserTests(unittest.TestCase):
    def test_reads_the_live_page_shape(self):
        c = parse_hs(HS)
        self.assertEqual((c.source, c.amritsar_date, c.ang), ("hs", date(2026, 11, 9), 673))
        self.assertEqual(c.title, "ਧਨਾਸਰੀ ਮਹਲਾ ੫॥")
        self.assertEqual(c.body_words[:3], ("ਪਾਨੀ", "ਪਖਾ", "ਪੀਸਉ"))
        self.assertIn("ਸਮ੍ਹਾਰੈ", c.body_words)              # SGPC's ੑ read as ੍ਹ
        self.assertNotIn("੧", c.body_words)
        self.assertEqual(c.key(), parse_hs(HS).key())      # deterministic

    def assertRejects(self, html, msg):
        with self.assertRaises(ParseError, msg=msg):
            parse_hs(html)

    def test_mutations_never_yield_a_candidate(self):
        verses = HS.split('<p class="hukamnama-text">', 1)[1].split("</p>", 1)[0]
        self.assertRejects(HS.replace(verses, verses[:12]), "a stub of the page")
        self.assertRejects(HS.replace("09-11-2026", "date pending"), "no date stamp")
        self.assertRejects(HS.replace("(ਅੰਗ: ੬੭੩)", ""), "no Ang")
        self.assertRejects(HS.replace("(ਅੰਗ: ੬੭੩)", "(ਅੰਗ: ੬੭੩) (ਅੰਗ: ੬੭੪)"), "two Angs")
        self.assertRejects(HS.replace('class="hukamnama-card mt-4"', 'class="other"'), "card missing")
        card = HS.split('<div class="hukamnama-card mt-4">', 1)[1]
        self.assertRejects(HS + '<div class="hukamnama-card mt-4">' + card, "two Hukamnama cards")
        self.assertRejects(HS.replace(verses, "pwnI pKw pIsau sMq AwgY gux goivMd jsu gweI ] swis swis mnu nwmu"),
                           "legacy ASCII font")
        self.assertRejects(HS.replace("09-11-2026", "31-02-2026"), "impossible date")
        self.assertRejects(HS.replace("09-11-2026", "09-11-2026 05:30 AM 10-11-2026"), "two dates")
        self.assertRejects("", "empty body")
        self.assertRejects("<html><body>Service Unavailable</body></html>", "an error page")

    def test_reads_the_29_november_page_with_its_stray_legacy_sihari(self):
        # #475/#476: one ASCII i (ਸੰiਙਆ) made the whole day "not Unicode Gurmukhi"; nothing published
        self.assertIn("ਸੰiਙਆ", HS_29)
        c = parse_hs(HS_29)
        self.assertEqual((c.amritsar_date, c.ang, c.title), (date(2026, 11, 29), 609, "ਸੋਰਠਿ ਮਹਲਾ ੫ ॥"))
        self.assertEqual(c.body_words[:3], ("ਪੁਤ੍ਰ", "ਕਲਤ੍ਰ", "ਲੋਕ"))
        self.assertIn("ਸੰਙਿਆ", c.body_words)
        self.assertEqual(len(c.body_words), 80)
        self.assertFalse(any(ch.isascii() and ch.isalpha() for w in c.body_words for ch in w))

    def test_any_other_latin_letter_still_rejects_and_is_named(self):
        for residue in ("ਸੰIਙਆ", "ਸੰਙਆi", "ਸੰfਙਆ"):
            with self.assertRaises(ParseError) as e:
                parse_hs(HS_29.replace("ਸੰiਙਆ", residue))
            self.assertIn("non-Gurmukhi letter", str(e.exception))
            self.assertIn(residue, str(e.exception), "the error names where the letter is")

    def test_yesterdays_page_parses_with_its_own_date(self):
        self.assertEqual(parse_hs(HS.replace("09-11-2026", "08-11-2026")).amritsar_date, date(2026, 11, 8))


class MukhwakParserTests(unittest.TestCase):
    def test_reads_the_marquee(self):
        c = parse_mukhwak(HOME)
        self.assertEqual((c.source, c.amritsar_date, c.ang), ("mukhwak", date(2026, 11, 9), 673))
        self.assertEqual(c.body_words[0], "ਪਾਨੀ")
        self.assertEqual(c.body_words[-1], "ਪਾਈ")

    def test_cuts_every_weekday_in_every_spelling(self):
        # The weekday is cut by position (after the last danda, before the first comma), so every
        # spelling goes: with or without addak, ਸ਼ precomposed (U+0A36) or ਸ + nukta, long forms.
        sha = ("\u0a36", "\u0a38\u0a3c")
        days = ["ਐਤਵਾਰ", "ਸੋਮਵਾਰ", "ਮੰਗਲਵਾਰ", "ਬੁੱਧਵਾਰ", "ਬੁਧਵਾਰ", "ਵੀਰਵਾਰ", "ਬ੍ਰਹਸਪਤਿਵਾਰ", "ਬ੍ਰਹਸਪਤੀਵਾਰ",
                "ਸਨਿੱਚਰਵਾਰ", "ਸਨਿਚਰਵਾਰ", "ਛਨਿੱਚਰਵਾਰ"]
        for s in sha:
            days += [s + "ੁੱਕਰਵਾਰ", s + "ੁਕਰਵਾਰ", s + "ਨਿੱਚਰਵਾਰ", s + "ਨਿਚਰਵਾਰ", s + "ਨੀਚਰਵਾਰ", s + "ਨੀਵਾਰ"]
        for day in days:
            for joiner in (" ", "", "\u200d "):          # a space, none, or a zero-width joiner
                text = HOME.replace("॥੧॥\nਸੋਮਵਾਰ,", f"॥੧॥{joiner}{day},")
                self.assertNotEqual(text, HOME)
                c = parse_mukhwak(text)
                self.assertEqual(c.body_words[-1], "ਪਾਈ", msg=f"weekday {day!r} left in the opening")
                self.assertEqual(len(c.body_words), len(parse_mukhwak(HOME).body_words))

    def test_reads_the_21_november_saturday_marquee(self):
        # #445: sgpc.net wrote Saturday ਸ਼ਨਿਚਰਵਾਰ, without the addak, and the veto held Ang 706.
        # The marquee text is rebuilt from the alert and corpus lines 30485-30487 (SGPC's page
        # itself is only in the service's archive): the weekday must go, all 15 verse words stay.
        opening = ("ਸਲੋਕ ॥ ਮਨ ਇਛਾ ਦਾਨ ਕਰਣੰ ਸਰਬਤ੍ਰ ਆਸਾ ਪੂਰਨਹ ॥ "
                   "ਖੰਡਣੰ ਕਲਿ ਕਲੇਸਹ ਪ੍ਰਭ ਸਿਮਰਿ ਨਾਨਕ ਨਹ ਦੂਰਣਹ ॥੧॥ ")
        friday = parse_mukhwak(HOME_FRIDAY)
        html = HOME_FRIDAY
        s = html.index("ਜੈਤਸਰੀ ਮਹਲਾ ੪ ਘਰੁ ੧")
        e = html.index("(ਅੰਗ: ੬੯੬)")
        self.assertGreater(e, s)
        html = (html[:s] + opening + "\u0a36ਨਿਚਰਵਾਰ, ੬ ਮੱਘਰ (ਸੰਮਤ ੫੫੮ ਨਾਨਕਸ਼ਾਹੀ) ੨੧ ਨਵੰਬਰ, ੨੦੨੬ (ਅੰਗ: ੭੦੬)"
                + html[e + len("(ਅੰਗ: ੬੯੬)"):])
        c = parse_mukhwak(html)
        self.assertEqual((c.amritsar_date, c.ang), (date(2026, 11, 21), 706))
        self.assertEqual(c.body_words, tuple("ਮਨ ਇਛਾ ਦਾਨ ਕਰਣੰ ਸਰਬਤ੍ਰ ਆਸਾ ਪੂਰਨਹ ਖੰਡਣੰ ਕਲਿ ਕਲੇਸਹ ਪ੍ਰਭ ਸਿਮਰਿ "
                                                "ਨਾਨਕ ਨਹ ਦੂਰਣਹ".split()))
        self.assertNotEqual(c.body_words, friday.body_words)

    def test_never_cuts_a_gurbani_word(self):
        # Only one ਵਾਰ-word straight after a danda is the weekday. A verse word left before the date
        # line (no danda after it, or two words) stays in the opening, so the veto compares it and
        # holds the day rather than silently shortening what is compared.
        for tail, kept in (("ਪਾਈ ਸੋਮਵਾਰ", "ਸੋਮਵਾਰ"),           # no danda after the verse word
                           ("॥੧॥ ਗੁਰ ਸੋਮਵਾਰ", "ਸੋਮਵਾਰ"),       # two words after the danda
                           ("॥੧॥ ਗਾਈ", "ਗਾਈ")):               # one word, not a weekday
            text = HOME.replace("ਪਾਈ ॥੧॥\nਸੋਮਵਾਰ,", f"{tail},")
            self.assertNotEqual(text, HOME)
            c = parse_mukhwak(text)
            self.assertEqual(c.body_words[-1], kept, msg=tail)

    def test_reads_the_13_december_marquee_that_ends_on_a_bare_refrain_label(self):
        # Ang 634 was held: sgpc.net left out the danda after ਰਹਾਉ, so the weekday stayed in the opening.
        c = parse_mukhwak(fixture("sgpc-home-2026-12-13.html"))
        self.assertEqual((c.amritsar_date, c.ang), (date(2026, 12, 13), 634))
        self.assertEqual(c.body_words[-3:], ("ਕੋ", "ਨਾਹੀ", "ਰਹਾਉ"))      # the weekday goes, ਰਹਾਉ stays
        self.assertEqual(len(c.body_words), 16)

    def test_only_the_refrain_label_may_stand_before_the_weekday(self):
        page = fixture("sgpc-home-2026-12-13.html")
        for tail in ("ਰਹਾਉ ਗੁਰ ਐਤਵਾਰ", "ਗੁਰ ਐਤਵਾਰ", "ਗੁਰ ਰਹਾਉ ਐਤਵਾਰ"):
            text = page.replace("ਰਹਾਉ\nਐਤਵਾਰ", tail)
            self.assertNotEqual(text, page)
            self.assertEqual(parse_mukhwak(text).body_words[-1], "ਐਤਵਾਰ", msg=tail)
        self.assertEqual(parse_mukhwak(page.replace("ਰਹਾਉ\nਐਤਵਾਰ", "ਰਹਾਉ")).body_words[-1], "ਰਹਾਉ")

    def test_reads_the_29_november_marquee(self):
        c = parse_mukhwak(home_2026_11_29())
        self.assertEqual((c.amritsar_date, c.ang), (date(2026, 11, 29), 609))
        self.assertEqual((c.body_words[0], c.body_words[-1]), ("ਪੁਤ੍ਰ", "ਅਸਨੇਹੀ"))

    def test_the_marquee_gets_the_same_legacy_sihari_repair(self):
        # deliberate: the veto compares on the same locate key, so a stray i on sgpc.net is read the
        # same way as on hs.sgpc.net, and any other Latin letter is still refused
        self.assertEqual(parse_mukhwak(HOME.replace("ਸਾਸਿ ਸਾਸਿ", "ਸਾiਸ ਸਾਸਿ")).body_words,
                         parse_mukhwak(HOME).body_words)
        with self.assertRaises(ParseError):
            parse_mukhwak(HOME.replace("ਸਾਸਿ ਸਾਸਿ", "ਸਾIਸ ਸਾਸਿ"))

    def test_reads_a_friday_marquee(self):
        c = parse_mukhwak(HOME_FRIDAY)
        self.assertEqual((c.amritsar_date, c.ang), (date(2026, 11, 20), 696))
        self.assertEqual(c.body_words[-1], "ਲਾਥਾ")
        self.assertFalse(any("ਵਾਰ" == w[-3:] and w.startswith(("ਸ਼", "ਸ਼")) for w in c.body_words))

    def test_marquee_mutations(self):
        for bad, why in ((HOME.replace("(ਅੰਗ: ੬੭੩)", ""), "no Ang"),
                         (HOME.replace("੯ ਨਵੰਬਰ, ੨੦੨੬", ""), "no date"),
                         (HOME.replace("ਮੁੱਖਵਾਕ", "ਖ਼ਬਰ"), "not the Mukhwak")):
            with self.assertRaises(ParseError, msg=why):
                parse_mukhwak(bad)


if __name__ == "__main__":
    unittest.main()
