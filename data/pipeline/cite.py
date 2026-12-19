"""Answers whose citations can be checked (AMA-138) and experiment G4 (AMA-142).

The `vi` prompt already asks for a passage number after each idea and generate.read() already counts the numbers
that are not in the context. This module adds two stricter prompts (section level, sentence level), a deterministic
sentence-level validator, one repair round and the citation grade. A marker [n] is the n-th section of the context,
as generate.context() numbers them. None of this says whether a cited sentence is faithful to its section: that is
the members' sheet.
"""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path

from . import benchmark
from .analysis import run_of
from .evaluate import RESULTS, read_qrels
from .generate import CITE, NO_ANSWER, PROMPTS, context, messages
from .llm import LLM
from .models import CACHE
from .search import Index, latest

G4 = "g4-citations"
SAFETY = "Lưu ý an toàn:"  # the one sentence that may stand without a marker (the prompt's safety rule, not KB text)
SOURCES = "Nguồn:"  # section level: the one line that lists the passages used
_ONLY = "- Chỉ dùng thông tin trong các đoạn tài liệu được đánh số. Không dùng kiến thức bên ngoài, không suy đoán.\n"
# An abstention is the marker alone: `vi` asks for a note after it, and that note came back as uncheckable guidance
_ABSTAIN = (f"- Nếu tài liệu không đủ để trả lời cho đúng thiết bị và hãng được hỏi, chỉ trả lời đúng một dòng {NO_ANSWER} "
            "và không viết gì thêm: không giải thích, không hướng dẫn, không ghi số đoạn.")
PROMPTS["vi-cite-section"] = {**PROMPTS["vi"], "rag": (
    _ONLY + f"- Không ghi số đoạn trong các câu. Dòng cuối cùng liệt kê các đoạn đã dùng, đúng dạng: {SOURCES} [1][3]\n"
    + _ABSTAIN)}
PROMPTS["vi-cite"] = {**PROMPTS["vi"], "rag": (
    _ONLY + "- Mỗi câu và mỗi bước phải kết thúc bằng số của đoạn tài liệu làm căn cứ, trong ngoặc vuông, ví dụ [1] "
    "hoặc [2][3]. Chỉ dùng số của các đoạn có trong tài liệu. Không viết câu nào thiếu số đoạn.\n"
    f"- Lời nhắc an toàn không lấy từ tài liệu thì viết thành một dòng bắt đầu bằng \"{SAFETY}\" và không cần số đoạn.\n"
    + _ABSTAIN)}
MODES = {"baseline": "vi", "section": "vi-cite-section", "sentence": "vi-cite", "repair": "vi-cite"}
RATE = {"prompt_tokens": 0.10, "completion_tokens": 0.50}  # Haiku 5.5, USD per million tokens

SPLIT = re.compile(r"(?<=[.!?…])\s+|\n+")
WORD = re.compile(r"[^\W\d_]{2,}")


def sentences(answer: str) -> list[str]:
    """Sentences and list items. A piece with fewer than two words (a list number, "Bước 1.", markers after the
    full stop) is not a sentence; its markers go to the sentence before it. The source line of a section-level
    answer is no sentence either, and its markers belong to the whole answer."""
    out: list[str] = []
    for part in (p.strip() for p in SPLIT.split(answer)):
        if part.lstrip("*_ ").startswith(SOURCES):
            continue
        if len(WORD.findall(CITE.sub("", part))) >= 2:
            out.append(part)
        elif out and CITE.search(part):
            out[-1] += " " + part
    return out


def heading(sentence: str) -> bool:
    """A lead-in or a title, not a fact: it ends with ":", is a Markdown heading, or is one bold line."""
    s = sentence.lstrip("-•> ")
    return s.rstrip("*_ ").endswith(":") or s.startswith("#") or (s.startswith("**") and s.endswith("**")
                                                                   and s.count("**") == 2)


def validate(answer: str, n: int) -> dict:
    """Citations of one answer over a context of n sections. `invalid`: marker numbers outside 1..n. `coverage`:
    share of factual sentences with at least one valid marker.

    An abstention is an answer that holds [NO_ANSWER] anywhere: Haiku often writes a reason first and the marker
    after it, which generate.read() (marker at the start, `marker_first` here) does not count. It is valid without
    citations when it is the marker alone; other text makes it not ok, and that text is not checked."""
    if NO_ANSWER in answer:
        return {"abstained": True, "marker_first": answer.lstrip().startswith(NO_ANSWER), "cited": [], "invalid": [],
                "sentences": 0, "uncited": [], "coverage": None, "ok": answer.strip() == NO_ANSWER}
    # ponytail: headings and lead-ins are told by their form (heading()), not by what they say; a fact written as
    # one escapes the check. Tighten if the members' sheets show such lines carrying claims.
    facts = [s for s in sentences(answer) if not heading(s) and not s.lstrip("-*•#> ").startswith(SAFETY)]
    numbers = sorted({int(c) for c in CITE.findall(answer)})
    uncited = [s for s in facts if not any(1 <= int(c) <= n for c in CITE.findall(s))]
    invalid = [c for c in numbers if not 1 <= c <= n]
    return {"abstained": False, "marker_first": False, "cited": [c for c in numbers if 1 <= c <= n],
            "invalid": invalid,
            "sentences": len(facts), "uncited": uncited,
            "coverage": round(1 - len(uncited) / len(facts), 4) if facts else None,
            "ok": not invalid and not uncited}


def repair(llm: LLM, msgs: list[dict], answer: str, report: dict, max_tokens: int) -> dict:
    """One more call: the answer and what the validator found; returns the LLM output with the corrected answer."""
    found = []
    if report["abstained"]:
        found.append(f"Câu trả lời có {NO_ANSWER} nhưng còn viết thêm nội dung khác. Nếu tài liệu đủ để trả lời thì "
                     f"bỏ {NO_ANSWER} và trả lời với số đoạn cho từng câu; nếu không đủ thì chỉ trả về đúng một dòng "
                     f"{NO_ANSWER}.")
    if report["invalid"]:
        found.append(f"Số đoạn không có trong tài liệu: {', '.join(f'[{c}]' for c in report['invalid'])}.")
    if report["uncited"]:
        found.append("Các câu chưa có số đoạn hợp lệ:\n" + "\n".join(f"- {s}" for s in report["uncited"]))
    ask = ("Bộ kiểm tra trích dẫn tìm thấy lỗi trong câu trả lời trên.\n" + "\n".join(found) + "\n"
           "Viết lại toàn bộ câu trả lời: giữ nguyên nội dung có căn cứ, thêm số đoạn đúng cho từng câu, bỏ câu không "
           f"có đoạn tài liệu nào làm căn cứ. Không ghi {NO_ANSWER} kèm nội dung khác: nếu không còn nội dung nào có "
           f"căn cứ thì chỉ trả về đúng một dòng {NO_ANSWER}. Chỉ trả về câu trả lời đã sửa.")
    return llm.chat(msgs + [{"role": "assistant", "content": answer}, {"role": "user", "content": ask}],
                    max_tokens=max_tokens)


def citation_grade(rows: list[dict]) -> dict:
    """Share of the cited sections with qrels grade >= 1 and with grade 2 (unjudged sections stay in the
    denominator). It says whether the citations point at relevant sections, not whether the sentences are faithful."""
    grades = [r["grades"][c - 1] for r in rows for c in r["cited"]]
    share = lambda hit: round(sum(hit(g) for g in grades) / len(grades), 4) if grades else None
    return {"citations": len(grades), "grade_ge1": share(lambda g: g is not None and g >= 1),
            "grade2": share(lambda g: g == 2), "unjudged": sum(g is None for g in grades)}


def summary(rows: list[dict]) -> dict:
    """Counts of one setting from rows that hold `grades` and the validate() fields."""
    answered = [r for r in rows if not r["abstained"]]
    marks = sum(len(r["cited"]) + len(r["invalid"]) for r in rows)
    total = sum(r["sentences"] for r in answered)
    has = lambda r, grade: any(g is not None and g >= grade for g in r["grades"])
    return {"abstained": [r["query_id"] for r in rows if r["abstained"]],
            "abstained_marker_first": [r["query_id"] for r in rows if r["marker_first"]],
            "abstained_with_other_text": [r["query_id"] for r in rows if r["abstained"] and not r["ok"]],
            "abstained_with_grade2_in_context": [r["query_id"] for r in rows if r["abstained"] and has(r, 2)],
            "answered_without_relevant_context": [r["query_id"] for r in answered if not has(r, 1)],
            "invalid_citations": sum(len(r["invalid"]) for r in rows),
            "invalid_citation_rate": round(sum(len(r["invalid"]) for r in rows) / marks, 4) if marks else None,
            "sentences": total,
            "sentence_coverage": round(1 - sum(len(r["uncited"]) for r in answered) / total, 4) if total else None,
            "answers_fully_cited": sum(r["ok"] for r in answered), "answered": len(answered),
            "citation_grade": citation_grade(rows)}


def run(experiment: str, system: str, model: str, mode: str = "sentence", k: int = 5, split: str = "dev",
        effort: str = "low", thinking: str | None = None, results: Path = RESULTS, root: Path = benchmark.BENCH,
        answers: Path = CACHE / "answers", llm: LLM | None = None, max_tokens: int = 4096,
        live: bool = False) -> Path:
    """G4: answer from the top k of `system`'s run in `experiment` with a citation prompt; mode "repair" adds the
    validator and one repair round, "baseline" is the `vi` prompt as it is (the same requests as `pipeline generate`,
    so they come from the LLM cache when it has them). live: no LLM cache, a second run of the setting in files
    of their own ("-rerun"), to see what a rerun alone changes. Counts go to eval/results/g4-citations, answers and
    the sheet to the cache."""
    assert split == "dev", "G4 is a dev experiment"
    prompt = MODES[mode]
    index, qrels = Index(latest()), read_qrels(root / "qrels" / f"{split}.qrels")
    runs = run_of(results / experiment, system, split)
    llm = llm or LLM(model, effort=effort, thinking=thinking, **({"cache": None} if live else {}))
    rows, tokens, calls, repairs = [], {"prompt_tokens": 0, "completion_tokens": 0}, 0, []

    def spend(out: dict) -> None:
        nonlocal calls
        calls += 1
        for key in tokens:
            tokens[key] += out["usage"].get(key, 0)

    for q in benchmark.queries(split, root, None):
        sids = [s for s, _ in runs.get(q["query_id"], [])[:k]]
        msgs = messages(prompt, q["text"], context(index, sids))
        out = llm.chat(msgs, max_tokens=max_tokens)
        spend(out)
        row = {"query_id": q["query_id"], "query": q["text"], "context": sids,
               "grades": [qrels.get(q["query_id"], {}).get(s) for s in sids], "answer": out["content"],
               **validate(out["content"], len(sids))}
        if mode == "repair" and not row["ok"]:
            fixed = repair(llm, msgs, row["answer"], row, max_tokens)
            spend(fixed)
            before = {key: row[key] for key in ("answer", "abstained", "cited", "invalid", "uncited", "coverage")}
            row = {**row, "answer": fixed["content"], **validate(fixed["content"], len(sids)), "before": before}
            repairs.append({"query_id": q["query_id"], "abstained_before": before["abstained"],
                            "invalid_before": len(before["invalid"]),
                            "uncited_before": len(before["uncited"]), "invalid_after": len(row["invalid"]),
                            "uncited_after": len(row["uncited"]), "ok_after": row["ok"],
                            "abstained_after": row["abstained"]})
        rows.append(row)
    setting = f"{prompt}{'-repair' if mode == 'repair' else ''}-k{k}-{llm.effort}"
    setting += "-nothink" if getattr(llm, "thinking", None) == "disabled" else ""
    setting += "-rerun" if live else ""
    tag = f"{system}.{model.replace('/', '--')}.{setting}"
    out_dir = answers / G4
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{tag}.{split}.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    sheet(rows, out_dir / f"{tag}.{split}.sheet.tsv", whole=mode == "section")
    record = {"system": system, "run_from": experiment, "split": split, "model": model, "prompt": prompt,
              "mode": mode, "live": live, "k": k, "effort": llm.effort, "thinking": getattr(llm, "thinking", None) or "adaptive",
              "index_version": index.manifest["index_version"], "queries": len(rows), "calls": calls,
              "tokens": tokens, "counts": summary(rows),
              "repair": {"triggered": len(repairs), "ok_after": sum(r["ok_after"] for r in repairs), "rows": repairs}}
    path = results / G4 / f"{tag}.gen.{split}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({key: v for key, v in record["counts"].items()}), f"\nanswers and sentence sheet: {out_dir}")
    return path


def sheet(rows: list[dict], path: Path, whole: bool = False) -> None:
    """For the members: one line per cited sentence with the sections it cites; they fill in faithfulness.
    whole (section-level citations): one line per answer with all the sections it cites."""
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow(["query_id", "query", "sentence_no", "sentence", "cited_sections", "faithful_0_1_2", "annotator",
                    "note"])
        for r in rows:
            if whole and r["cited"]:
                w.writerow([r["query_id"], r["query"], "all", " ".join(r["answer"].split()),
                            " ".join(r["context"][c - 1] for c in r["cited"]), "", "", ""])
            for i, s in enumerate([] if whole else sentences(r["answer"]), 1):
                cited = [r["context"][int(c) - 1] for c in CITE.findall(s) if 1 <= int(c) <= len(r["context"])]
                if cited and not r["abstained"]:
                    w.writerow([r["query_id"], r["query"], i, s, " ".join(dict.fromkeys(cited)), "", "", ""])


def load(source: Path) -> list[dict]:
    """Rows of an answers jsonl, validated again (so a file written by `pipeline generate` works as well)."""
    rows = [json.loads(line) for line in source.read_text(encoding="utf-8").splitlines()]
    return [{**r, **validate(r["answer"], len(r["context"]))} for r in rows]


def paired(a: Path, b: Path) -> dict:
    """b against a, two answers files of the same queries. `abstained` and `marker_first`: the queries on which
    the two differ, by the marker anywhere and by the marker at the start. The measures are b minus a per query over
    the queries both answered, with a bootstrap 95 % interval of the mean difference; per-answer values (macro), so
    the means differ from the pooled shares of summary()."""
    from .evaluate import bootstrap

    def per_answer(r: dict) -> dict:
        g = [r["grades"][c - 1] for c in r["cited"]]
        return {"abstained": r["abstained"], "marker_first": r["marker_first"], "coverage": r["coverage"],
                "grade_ge1": sum(x is not None and x >= 1 for x in g) / len(g) if g else None,
                "grade2": sum(x == 2 for x in g) / len(g) if g else None}

    A, B = ({r["query_id"]: per_answer(r) for r in load(p)} for p in (a, b))
    assert A.keys() == B.keys(), "the two files hold different queries"
    out = {"queries": len(A)}
    for rule in ("abstained", "marker_first"):
        out[rule] = {"only_a": sorted(q for q in A if A[q][rule] and not B[q][rule]),
                     "only_b": sorted(q for q in A if B[q][rule] and not A[q][rule])}
    for m in ("coverage", "grade_ge1", "grade2"):
        qs = [q for q in A if A[q][m] is not None and B[q][m] is not None]
        d = [B[q][m] - A[q][m] for q in qs]
        lo, hi = bootstrap(d)
        out[m] = {"n": len(qs), "a": round(sum(A[q][m] for q in qs) / len(qs), 4),
                  "b": round(sum(B[q][m] for q in qs) / len(qs), 4), "diff": round(sum(d) / len(d), 4),
                  "ci95": [round(lo, 4), round(hi, 4)]}
    return out


# The four settings of the card and the comparisons it reports: an explicit list, not "what is in the folder"
SETTINGS = {"(a) `vi`": "vi-k5-low-nothink", "(b) `vi-cite-section`": "vi-cite-section-k5-low-nothink",
            "(c) `vi-cite`": "vi-cite-k5-low-nothink", "(c2) `vi-cite`, second run": "vi-cite-k5-low-nothink-rerun",
            "(d) `vi-cite` + repair": "vi-cite-repair-k5-low-nothink"}
PAIRS = [("(a)", "(b)"), ("(a)", "(c)"), ("(c)", "(c2)"), ("(a)", "(d)"), ("(c)", "(d)")]
# The 4 runs of the identical (a) of eval/results/g1-noise (branch feat/AMA-140-g2-context): run 1 is G1's, 3 live
NOISE = ["k6-llm-rerank", "g1-noise/live-1", "g1-noise/live-2", "g1-noise/live-3"]


def spread(runs: list[list[dict]], settings: dict[str, list[dict]]) -> tuple[list[str], str]:
    """Rows of the abstention table (every query with `[NO_ANSWER]` in some run or setting: grades, in how many
    runs of the baseline the marker is anywhere and at the start, and which settings have it) and a line with
    the differences between every two runs of the baseline."""
    by = [{r["query_id"]: r for r in rows} for rows in runs]
    marks = {key: {r["query_id"] for r in rows if r["abstained"]} for key, rows in settings.items()}
    qs = sorted({q for b in by for q in b if b[q]["abstained"]} | set().union(*marks.values()))
    rows = [f"| {q[-3:]} | {' '.join('–' if g is None else str(g) for g in by[0][q]['grades'])} | "
            f"{sum(b[q]['abstained'] for b in by)} | {sum(b[q]['marker_first'] for b in by)} | "
            + " | ".join("x" if q in m else "" for m in marks.values()) + " |" for q in qs]
    diff = lambda rule: sorted(sum(b[q][rule] != c[q][rule] for q in b) for i, b in enumerate(by) for c in by[i + 1:])
    line = (f"`[NO_ANSWER]` anywhere per baseline run: {', '.join(str(sum(r['abstained'] for r in b.values())) for b in by)}; "
            f"at the start: {', '.join(str(sum(r['marker_first'] for r in b.values())) for b in by)}. Decisions that "
            f"differ between two runs (all {len(diff('abstained'))} pairs), anywhere: {diff('abstained')}; at the start: "
            f"{diff('marker_first')}.")
    return rows, line


def tables(stem: str = "k6-haiku-n20.claude-haiku-5-5", split: str = "dev", results: Path = RESULTS,
           answers: Path = CACHE / "answers") -> str:
    """The tables of eval/results/g4-citations/README.md, from the result files of SETTINGS, their answers files
    and the answers of the NOISE runs."""
    ids = lambda qs: f"{len(qs)}" + (f" ({', '.join(q[-3:] for q in qs)})" if qs else "")
    name = lambda key: f"{stem}.{SETTINGS[key]}"
    recs = {key: json.loads((results / G4 / f"{name(key)}.gen.{split}.json").read_text(encoding="utf-8"))
            for key in SETTINGS}
    head = lambda *cols: ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    one = head("Setting", "Invalid markers / markers", "Sentence coverage (sentences)", "Answers fully cited",
               "Answers without a citation", "Cited sections", "Grade ≥ 1", "Grade 2", "Calls", "Tokens in / out", "Cost (USD)")
    two = head("Setting", "`[NO_ANSWER]` anywhere", "… that differ from (a)", "… at the start", "… alone",
               "… with a grade-2 section in context", "Answered with all sections grade 0")
    base = set(recs["(a) `vi`"]["counts"]["abstained"])
    notes = []
    for key, r in recs.items():
        c, g, t = r["counts"], r["counts"]["citation_grade"], r["tokens"]
        cost = sum(t[kind] * RATE[kind] for kind in RATE) / 1e6
        by_sentence = (f"{c['sentence_coverage']:.3f} ({c['sentences']}) | {c['answers_fully_cited']} / {c['answered']}"
                       if r["mode"] != "section" else f"– | – / {c['answered']}")  # markers on the source line only
        bare = sum(not x["abstained"] and not x["cited"] for x in load(answers / G4 / f"{name(key)}.{split}.jsonl"))
        one.append(f"| {key} | {c['invalid_citations']} / {g['citations'] + c['invalid_citations']} | {by_sentence} | "
                   f"{bare} | "
                   f"{g['citations']} | {g['grade_ge1']:.3f} | {g['grade2']:.3f} | {r['calls']} | "
                   f"{t['prompt_tokens']:,} / {t['completion_tokens']:,} | {cost:.3f} |")
        alone = [q for q in c["abstained"] if q not in c["abstained_with_other_text"]]
        two.append(f"| {key} | {ids(c['abstained'])} | {ids(sorted(base ^ set(c['abstained'])))} | "
                   f"{ids(c['abstained_marker_first'])} | {ids(alone)} | "
                   f"{ids(c['abstained_with_grade2_in_context'])} | {ids(c['answered_without_relevant_context'])} |")
        fixes = r.get("repair", {}).get("rows", [])
        if fixes:
            notes.append(
                f"Repair round of {key.split()[0]}: triggered for {len(fixes)} of {r['queries']} queries "
                f"({sum(x['abstained_before'] for x in fixes)} for `[NO_ANSWER]` with other text, "
                f"{sum(x['uncited_before'] > 0 for x in fixes)} for uncited sentences, "
                f"{sum(x['invalid_before'] > 0 for x in fixes)} for an invalid marker). After it: "
                f"{sum(x['ok_after'] and not x['abstained_after'] for x in fixes)} answers fully cited, "
                f"{sum(x['ok_after'] and x['abstained_after'] for x in fixes)} `[NO_ANSWER]` alone, "
                f"{sum(not x['ok_after'] for x in fixes)} still not valid; `[NO_ANSWER]` after and not before: "
                f"{ids([x['query_id'] for x in fixes if x['abstained_after'] and not x['abstained_before']])}. "
                f"Uncited sentences in these answers: {sum(x['uncited_before'] for x in fixes)} before, "
                f"{sum(x['uncited_after'] for x in fixes)} after.")
    rows, line = spread([load(answers / src / f"{name('(a) `vi`')}.{split}.jsonl") for src in NOISE],
                        {key: load(answers / G4 / f"{name(key)}.{split}.jsonl") for key in SETTINGS})
    five = head("Query", "Grades of the context", "`vi` runs with `[NO_ANSWER]` anywhere (of 4)", "… at the start",
                *(key.split()[0] for key in SETTINGS)) + rows
    three = head("Comparison", "Measure", "n", "First", "Second", "Difference", "95 % interval")
    four = head("Comparison", "`[NO_ANSWER]` anywhere: only in the first", "… only in the second",
                "`[NO_ANSWER]` at the start: only in the first", "… only in the second")
    for first, second in PAIRS:
        keys = [next(key for key in SETTINGS if key.startswith(x)) for x in (first, second)]
        d = paired(*(answers / G4 / f"{name(key)}.{split}.jsonl" for key in keys))
        four.append(f"| {second} vs {first} | " + " | ".join(
            ids(d[rule][side]) for rule in ("abstained", "marker_first") for side in ("only_a", "only_b")) + " |")
        for m, label in (("coverage", "sentence coverage"), ("grade_ge1", "cited grade ≥ 1"), ("grade2", "cited grade 2")):
            x = d[m]
            if m == "coverage" and "(b)" in (first, second):
                continue  # (b) has its markers on the last line only: its sentence coverage is low by design
            three.append(f"| {second} vs {first} | {label} | {x['n']} | {x['a']:.3f} | {x['b']:.3f} | "
                         f"{x['diff']:+.3f} | {x['ci95'][0]:+.3f} to {x['ci95'][1]:+.3f} |")
    return "\n\n".join(["\n".join(one), "\n".join(two), "\n".join(four), "\n".join(five), line, *notes,
                        "\n".join(three)])


if __name__ == "__main__":  # python -m pipeline.cite tables | paired <a.jsonl> <b.jsonl>
    import sys

    print(tables() if sys.argv[1] == "tables" else json.dumps(paired(*map(Path, sys.argv[2:4])), indent=1))
