"""AMA-64: text analyzers for lexical retrieval (Vietnamese and English).

An analyzer turns text into index terms. The index manifest records the analyzer it was built with, and search
uses the same one for the query, so index and query time never differ.

Spec = base [+fold] [+stop]:
- base `v1`: NFC, lower-case, \\w+ (the first build's tokenizer; kept as the baseline).
- base `syllable`: like v1, plus one Vietnamese tone-mark placement ("hoà" = "hòa") and technical tokens kept whole:
  "F-07", "WM-1234", "WW90T554DAW/SV" become one term without separators (f07, wm1234, ...), so "F07" matches "F-07".
- base `word`: `syllable`, but Vietnamese words are segmented with pyvi ("máy giặt" -> "máy_giặt").
- `+fold`: also index each term without diacritics ("vắt" -> "vắt", "vat"), so queries typed without diacritics match.
- `+stop`: drop a short list of Vietnamese and English function words. "không" is never dropped (it carries the symptom).
Which spec is the default is decided on the dev queries (AMA-62), not here.
"""
from __future__ import annotations

import re
import unicodedata
import warnings
from functools import lru_cache

BASES = ("v1", "syllable", "word")
WORD = re.compile(r"\w+")
# A run of letters/digits joined by - . / is one technical token if it mixes letters and digits (F-07, WM-1234).
JOINED = re.compile(r"\w+(?:[-./]\w+)+")
HAS_LETTER, HAS_DIGIT = re.compile(r"[^\W\d_]"), re.compile(r"\d")
# Old and new tone-mark placement: "hoà/hòa", "khoẻ/khỏe", "thuỷ/thủy" (only at the end of a syllable, not after q).
TONE_PLACEMENT = re.compile(r"(?<!q)([ou])([àáảãạèéẻẽẹỳýỷỹỵ])(?!\w)")
STOPWORDS = frozenset(
    "và là của thì mà các những cho với trong này đó khi để một nếu hay hoặc thế nào ạ nhé nha ơi vậy rồi đã sẽ "
    "the a an and or of to in on at for is are was be it this that with if your you my i".split())


def _move_tone(m: re.Match) -> str:
    first, second = m.group(1), unicodedata.normalize("NFD", m.group(2))
    if (first, second[0]) not in (("o", "a"), ("o", "e"), ("u", "y")):
        return m.group(0)
    return unicodedata.normalize("NFC", first + second[1:]) + second[0]


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFC", text).lower()
    return TONE_PLACEMENT.sub(_move_tone, text)


def fold(term: str) -> str:
    """Remove Vietnamese diacritics: "điều hoà" -> "dieu hoa"."""
    decomposed = unicodedata.normalize("NFD", term.replace("đ", "d"))
    return unicodedata.normalize("NFC", "".join(c for c in decomposed if not unicodedata.combining(c)))


# A Vietnamese syllable without its diacritics: optional onset, a vowel nucleus, optional coda.
VI_SYLLABLE = re.compile(
    r"(?:ngh|ng|nh|ch|gh|gi|kh|ph|qu|th|tr|[bcdghklmnpqrstvx])?"
    r"(?:uye|uya|uyu|uou|uoi|uay|uai|uao|oeo|oay|oao|oai|ieu|yeu|ai|ao|au|ay|eo|eu|ia|ie|iu|oa|oe|oi|oo|ua|ue|ui|uo|uu|uy"
    r"|ye|[aeiouy])(?:ch|ng|nh|[cmnpt])?")


def unaccented_vietnamese(text: str, share: float = 0.55, least: int = 3) -> bool:
    """True for Vietnamese typed without diacritics ("may giat khong vat"): no diacritic at all, and at least `least`
    words, `share` of the letter-only words, are possible Vietnamese syllables. English mostly fails the syllable
    shape ("washer", "leaking"); codes and model numbers are not counted. Q2 restores diacritics only on these."""
    if fold(text.lower()) != text.lower():
        return False
    words = [w for w in WORD.findall(text.lower()) if w.isalpha() and len(w) > 1]
    hits = sum(bool(VI_SYLLABLE.fullmatch(w)) for w in words)
    return hits >= least and hits >= share * len(words)


def is_code(term: str) -> bool:
    return bool(HAS_LETTER.search(term) and HAS_DIGIT.search(term))


def technical_terms(text: str) -> tuple[list[str], str]:
    """Pull joined technical tokens out of normalized text; return them and the text with them blanked."""
    terms = []

    def take(m: re.Match) -> str:
        raw = m.group(0)
        if not is_code(raw.replace("-", "").replace(".", "").replace("/", "")):
            return raw  # "2-3 phút": only runs that mix letters and digits are joined
        terms.append(re.sub(r"[-./]", "", raw))
        terms.extend(p for p in re.split(r"[-./]", raw) if len(p) > 1 and is_code(p))  # "ww90t554daw" of ".../sv"
        return " "
    return terms, JOINED.sub(take, text)


@lru_cache(maxsize=1)
def _segmenter():
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", SyntaxWarning)  # pyvi 0.1.1 has unescaped regexes
        from pyvi import ViTokenizer
    return ViTokenizer.tokenize


def parse(spec: str) -> tuple[str, bool, bool]:
    base, *flags = spec.split("+")
    if base not in BASES or set(flags) - {"fold", "stop"}:
        raise ValueError(f"unknown analyzer {spec!r}: use v1|syllable|word, optionally +fold and +stop")
    return base, "fold" in flags, "stop" in flags


def analyzer(spec: str):
    """Return a function text -> list of terms for an analyzer spec such as "syllable+fold"."""
    base, folding, stop = parse(spec)

    def analyze(text: str) -> list[str]:
        if base == "v1":
            terms = WORD.findall(unicodedata.normalize("NFC", text).lower())
        else:
            terms, rest = technical_terms(normalize(text))
            if base == "word":
                rest = _segmenter()(rest)
            terms += WORD.findall(rest)
        if stop:
            terms = [t for t in terms if t not in STOPWORDS]
        if folding:
            terms += [f for t in terms if (f := fold(t)) != t]
        return terms

    return analyze
