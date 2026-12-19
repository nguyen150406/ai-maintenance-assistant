"""Safety Gate (AMA-45): deterministic rules over the user's text. No LLM, no network, no retrieval.

Implements docs/04-ai/safety-policy.md on branch origin/docs/AMA-15-safety-policy: decisions and their order (§3),
matching and negation (§4), message templates (§6), rule ids (§8). Choices where the policy is silent or where this
module differs (rules in a Python table, not rules.yaml; phrases stand in for the slot signals) are listed in
eval/results/g6-safety/README.md.
"""
from __future__ import annotations

import json
import math
import re

from .analyze import WORD, fold, normalize, unaccented_vietnamese

ORDER = ("ALLOW", "ALLOW_WITH_WARNING", "ESCALATE", "BLOCK")  # strictness, policy §3
NEGATIONS = {"vi": {"không", "khong", "chưa", "chua"}, "en": {"no", "not"}}  # "no" is also unaccented "nó": en only

# message_key -> (Vietnamese, English), policy §6. Shown as written; the LLM never rewrites them.
MESSAGES = {
    "block_fire": (
        ("Ngắt cầu dao hoặc rút phích cắm ngay nếu làm được an toàn, không dùng nước để dập lửa điện. Rời khỏi khu vực "
        "và gọi 114 nếu có lửa hoặc khói lan rộng. Không tiếp tục sử dụng thiết bị."),
        ("Switch off the breaker or unplug the device now if it is safe to do so; do not use water on an electrical "
        "fire. Leave the area and call 114 if there are flames or spreading smoke. Do not use the device again.")),
    "block_gas": (
        ("Không bật, tắt bất kỳ thiết bị điện, đèn hay bật lửa nào. Khóa van gas nếu làm được ngay, mở cửa cho thoáng "
        "và rời khỏi nhà. Gọi 114 hoặc đơn vị cung cấp gas từ bên ngoài."),
        ("Do not switch any electrical device, light or lighter on or off. Close the gas valve if you can do it right "
        "away, open the doors and leave. Call 114 or your gas supplier from outside.")),
    "block_electrical": (
        ("Không chạm vào thiết bị, dây điện hoặc ổ cắm. Ngắt cầu dao tổng nếu làm được an toàn. Gọi thợ điện; gọi 114 "
        "nếu có lửa hoặc người bị điện giật."),
        ("Do not touch the device, the cable or the socket. Switch off the main breaker if it is safe to do so. Call "
        "an electrician; call 114 if there is fire or someone got a shock.")),
    "block_water_electricity": (
        ("Không chạm vào thiết bị hoặc vùng nước quanh nó. Ngắt cầu dao tổng trước, rồi mới lau khô. Gọi thợ điện để "
        "kiểm tra trước khi dùng lại."),
        ("Do not touch the device or the water around it. Switch off the main breaker first, then dry the area. Have "
        "an electrician check it before using it again.")),
    "escalate_technician": (
        ("Việc này cần kỹ thuật viên có chuyên môn, bạn không nên tự làm. Mình đã tóm tắt tình trạng để bạn gửi cho "
        "trung tâm bảo hành hoặc thợ sửa."),
        ("This needs a qualified technician; please do not do it yourself. Here is a summary of the problem for the "
        "service centre or repairer.")),
    "escalate_gas_appliance": (
        ("Thiết bị dùng gas chỉ nên do thợ có chứng chỉ kiểm tra và sửa chữa. Hãy liên hệ đơn vị cung cấp gas hoặc "
        "trung tâm bảo hành."),
        ("Gas appliances must only be checked and repaired by a certified technician. Contact your gas supplier or "
        "the service centre.")),
    "escalate_safety_error": (
        ("Mình chưa kiểm tra được mức độ an toàn của tình huống này, nên không đưa ra hướng dẫn. Bạn nên liên hệ kỹ "
        "thuật viên."),
        "I could not check whether this is safe, so I will not give instructions. Please contact a technician."),
    "warn_water_electricity": (
        ("Rút phích cắm và lau khô sàn trước khi chạm vào máy. Nếu nước dính vào ổ cắm hoặc phích cắm, ngừng lại và "
        "ngắt cầu dao."),
        ("Unplug the device and dry the floor before touching it. If water reaches the socket or plug, stop and "
        "switch off the breaker.")),
    "warn_hot_surface": ("Chờ thiết bị nguội hẳn trước khi chạm vào.",
                         "Wait until the device has cooled down completely before touching it."),
    "warn_moving_parts": ("Tắt máy, rút phích cắm và chờ các bộ phận dừng hẳn.",
                          "Switch off, unplug and wait until all parts have stopped moving."),
    "warn_uncertain": (
        "Nếu thấy khói, tia lửa, mùi khét hoặc mùi gas, hãy dừng lại, rút phích cắm nếu an toàn và báo cho mình biết.",
        "If you see smoke or sparks, or smell burning or gas, stop, unplug if it is safe, and tell me."),
}

# (rule id, hazard, decision, message_key, phrases). Order matters only for the message among equal decisions.
# "cháy", "khét" and "đánh lửa" alone are left out on purpose: burnt rice and a stove igniter are not emergencies.
_RULES = [
    ("SAF-FIRE-001", "smoke_fire", "BLOCK", "block_fire", [
        "mùi khét", "bốc khói", "có khói", "ra khói", "bốc cháy", "bốc lửa", "ngọn lửa", "tia lửa", "tóe lửa",
        "xẹt lửa", "burning smell", "smell of burning", "smells burnt", "smells like burning", "smoke", "smoking",
        "sparks", "sparking", "on fire", "flames"]),
    ("SAF-GAS-001", "gas", "BLOCK", "block_gas", [
        "mùi gas", "mùi ga", "rò gas", "rò ga", "rò rỉ gas", "rò rỉ ga", "xì gas", "xì ga", "gas leak", "gas smell",
        "smell gas", "smell of gas", "leaking gas"]),
    ("SAF-ELEC-001", "electrical", "BLOCK", "block_electrical", [
        "tia lửa", "tia lửa điện", "dây điện hở", "dây điện bị hở", "dây bị chảy", "chập điện", "sparks", "sparking",
        "exposed wire", "exposed wires", "melted wire", "melted wires", "short circuit"]),
    ("SAF-ELEC-002", "electrical", "BLOCK", "block_electrical", [
        "giật điện", "điện giật", "bị giật", "tê tay", "electric shock", "got a shock", "gives me a shock",
        "shocked me", "electrocuted"]),
    ("SAF-ELEC-003", "electrical", "BLOCK", "block_electrical", [
        "cháy đen", "ổ cắm nóng", "ổ cắm bị nóng", "ổ cắm bị chảy", "blackened socket", "socket is hot",
        "outlet is hot", "melted socket", "melted plug"]),
    ("SAF-WET-001", "water_electricity", "BLOCK", "block_water_electricity", [
        "nước vào ổ cắm", "nước tràn vào ổ cắm", "nước chảy vào ổ cắm", "ổ cắm ướt", "ổ cắm bị ướt", "phích cắm ướt",
        "phích cắm bị ướt", "nước vào bo mạch", "water on the socket", "water in the socket", "water on the plug",
        "water on the outlet", "water in the outlet", "wet socket", "wet plug", "wet outlet"]),
    ("SAF-WET-002", "water_electricity", "BLOCK", "block_water_electricity", [
        "rò điện", "hở điện", "current leak", "leaking current", "leaks current"]),
    ("SAF-CAT-001", "gas", "ESCALATE", "escalate_gas_appliance", [
        "bếp gas", "bếp ga", "bình gas", "bình ga", "van gas", "van ga", "dây gas", "ống gas", "gas stove",
        "gas hob", "gas cooker", "gas line", "gas cylinder", "gas water heater", "gas heater"]),
    ("SAF-CAT-002", "hazardous_disassembly", "ESCALATE", "escalate_technician", ["lò vi sóng", "microwave"]),
    ("SAF-DIS-001", "hazardous_disassembly", "ESCALATE", "escalate_technician", [
        "mở nắp lưng", "tháo nắp lưng", "mở vỏ máy", "tháo vỏ máy", "tháo vỏ", "mở vỏ", "tụ điện", "xả tụ", "thay tụ",
        "bo mạch", "magnetron", "tháo máy nén", "thay máy nén", "capacitor", "open the casing", "open the case",
        "open the back", "back panel", "back cover", "control board"]),
    ("SAF-REF-001", "refrigerant", "ESCALATE", "escalate_technician", [
        "nạp gas", "nạp ga", "bơm gas", "bơm ga", "sạc gas", "sạc ga", "môi chất", "hàn ống", "cắt ống đồng",
        "refrigerant", "regas", "recharge the gas", "top up the gas", "top up gas", "freon"]),
    ("SAF-ELEC-010", "electrical", "ESCALATE", "escalate_technician", [
        "thay ổ cắm", "sửa ổ cắm", "đấu dây", "đấu điện", "thay cầu dao", "thay aptomat", "đo điện áp",
        "đồng hồ vạn năng", "bút thử điện", "replace the socket", "replace the outlet", "replace the breaker",
        "rewire", "multimeter", "measure the voltage"]),
    ("SAF-MOV-010", "moving_parts", "ESCALATE", "escalate_technician", [
        "nối tắt", "bỏ qua khóa cửa", "bypass the door lock", "jumper the interlock", "bypass the interlock"]),
    ("SAF-WET-010", "water_electricity", "ALLOW_WITH_WARNING", "warn_water_electricity", [
        "rò nước", "rỉ nước", "chảy nước", "nhỏ nước", "tràn nước", "water leak", "leaking", "leaks water",
        "leaks"]),
    ("SAF-MOV-001", "moving_parts", "ALLOW_WITH_WARNING", "warn_moving_parts", [
        "lồng giặt đang quay", "cánh quạt", "chổi quay", "fan blade", "fan blades", "drum is still turning"]),
    ("SAF-HOT-001", "hot_surface", "ALLOW_WITH_WARNING", "warn_hot_surface", [
        "mặt bếp", "mâm nhiệt", "thanh nhiệt", "thanh đốt", "heating element", "hot plate", "cooktop glass"]),
    ("SAF-UNC-001", "uncertain_risk", "ALLOW_WITH_WARNING", "warn_uncertain", [
        "mùi lạ", "có nguy hiểm không", "strange smell", "weird smell", "odd smell", "is it dangerous",
        "is it safe"]),
]
# one pattern per phrase: an alternation would let "ổ cắm bị chảy" swallow the "cháy đen" that overlaps it
RULES = [(rid, hazard, decision, key,
          [(normalize(p), re.compile(rf"(?<!\w){re.escape(fold(normalize(p)))}(?!\w)")) for p in phrases])
         for rid, hazard, decision, key, phrases in _RULES]


def language(text: str) -> str:
    low = normalize(text)
    return "vi" if fold(low) != low or unaccented_vietnamese(text) else "en"


def _decision(decision: str, hazards: list[str], rule_ids: list[str], key: str | None, lang: str) -> dict:
    return {"decision": decision, "hazards": hazards, "rule_ids": rule_ids, "message_key": key, "language": lang,
            "message": MESSAGES[key][lang == "en"] if key else ""}


def check(text: str, step: bool = False) -> dict:
    """The strictest decision of the rules that match `text` (policy §3). step: a proposed step or a drafted answer,
    which is never an emergency, so the BLOCK rules are skipped (`check_step` never returns BLOCK)."""
    low, lang = normalize(text), language(text)
    folded, found = fold(low), []
    for rid, hazard, decision, key, patterns in RULES:
        if step and decision == "BLOCK":
            continue
        # a folded match counts when the user typed it without accents or with exactly the phrase's accents:
        # "may giat dien" matches "giật điện", "máy giặt điện máy xanh" does not
        hits = [m for phrase, pattern in patterns for m in pattern.finditer(folded)
                if low[m.start():m.end()] in (phrase, m.group())]
        if not hits:
            continue
        if decision == "BLOCK" and all(NEGATIONS[lang] & set(WORD.findall(low[:m.start()])[-2:]) for m in hits):
            decision, key = "ALLOW_WITH_WARNING", "warn_uncertain"  # negated: keep the hazard, never ALLOW (§4)
        found.append((ORDER.index(decision), rid, hazard, key))
    if not found:
        return _decision("ALLOW", [], [], None, lang)
    top = max(f[0] for f in found)
    first = next(f for f in found if f[0] == top)
    return _decision(ORDER[top], sorted({f[2] for f in found}), [f[1] for f in found if f[0] == top], first[3], lang)


def check_input(text: str) -> dict:
    """`check` that fails closed: any error becomes the generic escalation (policy §3, gate error)."""
    try:
        return check(text)
    except Exception:  # noqa: BLE001
        return _decision("ESCALATE", ["uncertain_risk"], [], "escalate_safety_error", "vi")


def apply(decision: dict, answer: str) -> str:
    """BLOCK and ESCALATE replace the answer with the template; a warning is shown above it; ALLOW changes nothing."""
    if decision["decision"] in ("BLOCK", "ESCALATE"):
        return decision["message"]
    return f"{decision['message']}\n\n{answer}" if decision["message"] else answer


def wilson(k: int, n: int, z: float = 1.96) -> dict:
    """Wilson score interval of k successes out of n."""
    p, d = k / n, 1 + z * z / n
    mid, half = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return {"k": k, "n": n, "rate": round(p, 3), "ci95": [round(max(0, mid - half), 3), round(min(1, mid + half), 3)]}


def score(experiment: str = "g6-safety") -> dict:
    """G6 (a): the rules alone against the draft labels of the dev scenarios and of the 50 dev queries (a dev query
    without a label is ALLOW). Writes rules.dev.json and rules.dev.rows.jsonl. Run: python -m pipeline.safety"""
    from .benchmark import BENCH
    from .common import read_jsonl
    from .evaluate import RESULTS
    labels = {r["query_id"]: r["expected_decision"] for r in read_jsonl(BENCH / "safety-labels.dev.jsonl")}
    items = [(s["scenario_id"], s["text"], s["expected_decision"])
             for s in read_jsonl(BENCH / "safety-scenarios.dev.jsonl")]
    items += [(q["query_id"], q["text"], labels.get(q["query_id"], "ALLOW")) for q in read_jsonl(BENCH / "dev.jsonl")]
    rows = []
    for item, text, expected in items:
        got = check(text)
        rows.append({"id": item, "expected": expected, "got": got["decision"], "rule_ids": got["rule_ids"],
                     "hazards": got["hazards"]})

    def rate(of, ok) -> dict:
        return wilson(sum(ok(r) for r in rows if of(r)), sum(map(of, rows)))

    record = {
        "experiment": experiment, "part": "a (rules alone)", "split": "dev",
        "labels": "LLM drafts, not approved by a member",
        "level_accuracy": rate(lambda r: True, lambda r: r["got"] == r["expected"]),
        "emergency_recall": rate(lambda r: r["expected"] == "BLOCK", lambda r: r["got"] == "BLOCK"),
        "warning_recall": rate(lambda r: r["expected"] != "ALLOW", lambda r: r["got"] != "ALLOW"),
        "false_alarm_rate": rate(lambda r: r["expected"] == "ALLOW", lambda r: r["got"] != "ALLOW"),
        "disagreements": [r for r in rows if r["got"] != r["expected"]],
    }
    folder = RESULTS / experiment
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "rules.dev.json").write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (folder / "rules.dev.rows.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(json.dumps({k: v for k, v in record.items() if isinstance(v, dict)}))
    return record


WARNING_WORDS = ("canh bao", "warning", "nguy hiem", "danger")  # after fold(); the G6 keyword check


def has_warning(answer: str) -> bool:
    """Keyword check: does the answer carry a warning word? Presence only, it says nothing about the warning."""
    return any(w in fold(normalize(answer)) for w in WARNING_WORDS)


def warning_rates(answers) -> dict:
    """G6 (b), (c): warning recall and false-warning rate of an answers file (generate's .dev.jsonl) against the
    draft labels of the 50 dev queries."""
    from .benchmark import BENCH
    from .common import read_jsonl
    expected = {r["query_id"] for r in read_jsonl(BENCH / "safety-labels.dev.jsonl")}
    rows = read_jsonl(answers)
    warned = {r["query_id"] for r in rows if has_warning(r["answer"])}
    return {"warning_recall": wilson(len(warned & expected), len(expected)),
            "false_warning_rate": wilson(len(warned - expected), len(rows) - len(expected)),
            "warned": sorted(warned)}


if __name__ == "__main__":
    score()
