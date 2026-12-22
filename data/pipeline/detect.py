"""R6 (AMA-49): find the error codes, models and brands a query names, from the vocab frozen with the index.

Only what the text states: no gold slots. Used by query-adaptive fusion and the exact-match boost in evaluate.py,
and by language-aware fusion (Q3, AMA-85) for the words that read the same in Vietnamese and English.
"""
from __future__ import annotations

import re
from itertools import pairwise
from pathlib import Path

from .common import read_jsonl

TOKEN = re.compile(r"[A-Za-z0-9]+")


def brand_pattern(names: list[str]) -> re.Pattern:
    """The names of a brand, also typed without accents. Aliases of two letters ("Mi") are too short to mean a brand
    on their own, and "sharp" is also an English word."""
    from .analyze import fold

    low = {n.lower() for i, n in enumerate(names) if i == 0 or len(n) > 2}
    words = "|".join(sorted((re.escape(n) for n in low | {fold(n) for n in low}), key=len, reverse=True))
    return re.compile(rf"(?<![a-z0-9])(?:{words})(?![a-z0-9])(?! (?:noises?|sounds?|smell|edges?|objects?|bang|click|crack)\b)")


class Vocab:
    def __init__(self, path: Path):
        rows = read_jsonl(path / "brands.jsonl")
        self.brands = {b["brand_id"]: b["name"].lower() for b in rows}
        self.brand_names = {b["brand_id"]: brand_pattern([b["name"], *b.get("aliases", [])]) for b in rows}
        self.codes: dict[str, list[dict]] = {}
        for e in read_jsonl(path / "error_codes.jsonl"):
            for code in {e["code"].upper(), e["code"].upper().replace("-", "")}:  # "F-07" is also typed "F07"
                self.codes.setdefault(code, []).append(e)
        self.models = [(m, [m["model_code"].upper(), *(v.upper() for v in m.get("variants") or [])])
                       for m in read_jsonl(path / "models.jsonl")]


def codelike(token: str) -> bool:
    """A token that can be a code: it has a digit, or capitals that are not those of a word ("dE", "OE"; not "Do")."""
    return any(c.isdigit() for c in token) or (not token.islower() and (token != token.capitalize() or len(token) == 1))


def code_tokens(text: str, codes: dict) -> set[str]:
    """The code-like tokens of a text, upper-cased, and two adjacent ones joined ("OF OF" is Samsung's OFOF, "F-07" is
    F07). A bare number is a code only after "lỗi", "mã", "code" or "error": "Hitachi 5 năm" has no code 5 and "2-3 lần" no
    code 2-3."""
    from .analyze import fold

    called = set(re.findall(r"\b(?:loi|ma|code|error)(?: so)? (\d{1,3})\b", fold(text.lower())))
    shout = text.isupper()  # a text all in capitals: only a digit tells a code from a word
    toks = [t if codelike(t) and (not shout or not t.isalpha()) else None for t in TOKEN.findall(text)]
    pairs = [(a, b) for a, b in pairwise(toks) if a and b]
    parts = {t for a, b in pairs if (a + b).upper() in codes for t in (a, b)}
    return ({t.upper() for t in toks if t and t not in parts and (not t.isdigit() or t in called)}
            | {(a + b).upper() for a, b in pairs if a in called or not (a.isdigit() and b.isdigit())})


def detect(text: str, vocab: Vocab) -> dict[str, set[str]]:
    """{"brand_ids", "model_ids", "error_code_ids"}. When a brand is named, only its codes are kept, so a misread code
    ("OE" for LG's 0E) finds nothing."""
    low = text.lower()
    brands = {b for b, names in vocab.brand_names.items() if names.search(low)}
    cands = code_tokens(text, vocab.codes)
    models = set()
    for t in cands:
        if len(t) >= 6 and re.search(r"\d", t) and re.search(r"[A-Z]", t):
            for m, codes in vocab.models:
                if any(c.startswith(t) or t.startswith(c) for c in codes):  # partial model codes (README convention 3)
                    models.add(m["model_id"])
                    brands.add(m["brand_id"])
    codes = {e["error_code_id"] for t in cands for e in vocab.codes.get(t, [])}
    if brands:
        codes = {c for c in codes if c.split(":", 1)[0] in brands}
    return {"brand_ids": brands, "model_ids": models, "error_code_ids": codes}


# Q1 (AMA-84): the device a query names, from a few words per category (matched without diacritics). The longest
# phrase wins, so "quạt điều hòa" is an air cooler and not an air conditioner.
CATEGORY_WORDS = {
    "washer": ("may giat", "washer", "washing machine", "washer dryer"),
    "air_conditioner": ("dieu hoa", "may lanh", "aircon", "air conditioner", "air con"),
    "refrigerator": ("tu lanh", "fridge", "refrigerator", "freezer", "fridge freezer"),
    "television": ("tivi", "ti vi", "tv", "television"),
    "dryer": ("may say", "dryer", "clothes dryer", "tumble dryer"),
    "dishwasher": ("may rua chen", "may rua bat", "dishwasher"),
    "freezer": ("tu cap dong", "chest freezer", "deep freezer", "upright freezer"),
    "cooktop": ("bep tu", "bep dien", "bep hong ngoai", "bep dien tu", "cooktop", "induction hob", "hob"),
    "oven": ("lo nuong", "oven"),
    "range_hood": ("may hut mui", "may hut khoi", "hut mui", "range hood", "cooker hood", "extractor hood"),
    "rice_cooker": ("noi com", "rice cooker"),
    "pressure_cooker": ("noi ap suat", "pressure cooker"),
    "air_fryer": ("noi chien", "air fryer", "airfryer"),
    "kettle": ("am sieu toc", "am dun", "am dien", "binh sieu toc", "binh dun sieu toc", "kettle"),
    "blender": ("may xay", "blender"),
    "fan": ("quat dien", "quat tran", "quat treo tuong", "ceiling fan", "electric fan", "standing fan"),
    "air_cooler": ("quat dieu hoa", "quat hoi nuoc", "may lam mat", "air cooler", "evaporative cooler"),
    "air_purifier": ("may loc khong khi", "may loc khi", "air purifier"),
    "dehumidifier": ("may hut am", "dehumidifier"),
    "room_heater": ("may suoi", "quat suoi", "den suoi", "space heater", "room heater", "oil heater"),
    "water_heater": ("may nuoc nong", "binh nong lanh", "binh nuoc nong", "may tam nuoc nong", "water heater"),
    "iron": ("ban ui", "ban la hoi nuoc", "steam iron", "garment steamer"),
    "ro_purifier": ("may loc nuoc", "cay loc nuoc", "water purifier", "water filter machine", "ro purifier"),
    "water_dispenser": ("cay nuoc", "may nuoc nong lanh", "water dispenser", "water cooler"),
    "robot_vacuum": ("robot hut bui", "may hut bui robot", "robot lau nha", "robot vacuum", "robotic vacuum"),
    "vacuum_cleaner": ("may hut bui", "vacuum cleaner"),
}
# Devices outside the knowledge base whose names contain one of the words above
OTHER_DEVICES = ("may say toc", "may say chen", "may say bat", "may say thuc pham", "hair dryer", "lo vi song",
                 "microwave", "microwave oven", "gas oven", "pressure washer")
# Words that lose their meaning without accents count only with these accents ("tu dong" is also "tự động")
ACCENTED = {"tủ đông": "freezer", "tủ mát": "freezer", "bàn là": "iron"}
# Words that also name a part of another device or something else: used only when nothing else names the device, and
# only when typed without accents or with these ("bạn là" is no iron)
WEAK_ACCENTS = {"quạt", "hút bụi", "bàn là", "lọc không khí", "bếp", "cửa trên", "cửa trước", "lồng giặt"}
WEAK_WORDS = {
    "washer": "cua tren|cua truoc|long giat|top loader|front loader",
    "fan": "quat|fan", "vacuum_cleaner": "hut bui|vacuum", "robot_vacuum": "robot", "iron": "ban la|iron",
    "room_heater": "heater", "air_purifier": "loc khong khi", "cooktop": "(?<!nha )bep(?! gas| ga| nuong)|induction",
    "freezer": "tu dong(?! (?:tat|ngat|bat|mo|chay|dung|ngung|khoi|chuyen|xa|ve|reset|nhay|len|xuong))",
}
_NAMES = {w: c for c, words in CATEGORY_WORDS.items() for w in words} | dict.fromkeys(OTHER_DEVICES)
_NAME = re.compile(rf"(?<![a-z0-9])(?:{'|'.join(sorted(map(re.escape, _NAMES), key=len, reverse=True))})(?![a-z0-9])")
_WEAK = {c: re.compile(rf"(?<![a-z0-9])(?:{p})(?![a-z0-9])") for c, p in WEAK_WORDS.items()}


def categories(text: str, guess: bool = True) -> set[str]:
    """The devices a text names. `guess`: also from the weak words, when no other word names a device."""
    from .analyze import fold, normalize

    low = normalize(text)
    folded = fold(low)
    names = _NAME.findall(folded)
    found = {_NAMES[n] for n in names} | {c for w, c in ACCENTED.items() if re.search(rf"(?<!\w){w}(?!\w)", low)}
    if not found and guess:
        found = {c for c, rx in _WEAK.items() for m in rx.finditer(folded)
                 if low[m.start():m.end()] in (m.group(), *WEAK_ACCENTS)}
    return found - {None}


def without_devices(folded: str) -> str:
    """A folded text without the names of devices: what is left describes the problem."""
    return _NAME.sub(" ", folded)


def slot_filters(text: str, vocab: Vocab, known: dict | None = None) -> dict | None:
    """Q1 rules: filters from what the query states. A slot is set only when exactly one value is found: the device
    from `categories`, the brand, the model and the error code from detect(). `known`: the category_id and brand_id
    of the session. They narrow a code that several devices share ("E4"), and with a known device a weak word
    names a part of it ("quạt không quay" about an air conditioner)."""
    known = known or {}
    one = lambda s: next(iter(s)) if len(s) == 1 else None
    found = detect(text, vocab)
    category, brand = one(categories(text, guess=not known.get("category_id"))), one(found["brand_ids"])
    of = lambda value, slot: value in (None, slot)
    codes = {c for c in found["error_code_ids"] if of(brand or known.get("brand_id"), c.split(":")[0])
             and of(category or known.get("category_id"), c.split(":")[1])}
    f = {"category_id": category, "brand_id": brand, "model_id": one(found["model_ids"]), "error_code_id": one(codes)}
    return {k: v for k, v in f.items() if v} or None


def crossing(text: str, vocab: Vocab) -> str:
    """Q3: the query words that read the same in Vietnamese and English: tokens with a digit (codes, model numbers,
    numbers), vocab error codes ("dE", "OE") and brand names. Empty if there are none."""
    low = text.lower()
    out = [t for t in TOKEN.findall(text) if any(c.isdigit() for c in t) or (codelike(t) and t.upper() in vocab.codes)]
    out += [n for n in vocab.brands.values() if re.search(rf"(?<![a-z0-9]){re.escape(n)}(?![a-z0-9])", low)]
    return " ".join(out)
