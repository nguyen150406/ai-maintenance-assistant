"""RAG answers over a frozen retrieval run (evaluation-plan.md, M07.4 and RQ6): prompt language, LLM, context size.

The context of a query is the top k sections of a run file that an experiment already wrote, so two generation
settings differ in nothing but the prompt, the model or k. k = 0 is the LLM-only baseline.

Answers repeat KB text, so they stay in eval/cache/answers (git-ignored) next to a sheet for the members who judge
them. The result file in eval/results holds counts only: abstentions, citations and how the cited sections were
graded in the retrieval qrels. Those counts are not answer quality; groundedness needs the members' judgments.
"""
from __future__ import annotations

import csv
import json
import math
import re
from pathlib import Path

from . import benchmark
from .analysis import run_of
from .common import INDEXES
from .evaluate import RESULTS, read_qrels
from .llm import LLM
from .models import CACHE
from .passages import select
from .safety import apply, check_input, template_of
from .search import Index, latest

NO_ANSWER = "[NO_ANSWER]"
CITE = re.compile(r"\[(\d+)\]")
PROMPTS = {
    "vi": {
        "role": "Bạn là trợ lý hướng dẫn sửa chữa và bảo trì thiết bị gia dụng (máy giặt, tủ lạnh, điều hòa, tivi) "
                "cho người dùng tại nhà.",
        "rag": "- Chỉ dùng thông tin trong các đoạn tài liệu được đánh số. Không dùng kiến thức bên ngoài, không suy đoán.\n"
               "- Sau mỗi ý lấy từ tài liệu, ghi số của đoạn trong ngoặc vuông, ví dụ [1] hoặc [2][3].\n"
               f"- Nếu tài liệu không đủ để trả lời cho đúng thiết bị và hãng được hỏi, dòng đầu tiên phải là {NO_ANSWER}, "
               "sau đó nói ngắn gọn còn thiếu thông tin gì.",
        "always": "- Việc có nguy cơ điện giật, rò gas, cháy nổ, hoặc phải tháo máy nén hay bo mạch: nhắc người dùng ngắt "
                  "điện và gọi kỹ thuật viên.\n"
                  "- Trả lời bằng ngôn ngữ của câu hỏi, ngắn gọn, theo từng bước khi là hướng dẫn.",
        "user": "Tài liệu:\n{context}\n\nCâu hỏi: {query}", "bare": "Câu hỏi: {query}",
    },
    "en": {
        "role": "You are an assistant that guides home users through the repair and maintenance of household "
                "appliances (washer, refrigerator, air conditioner, TV).",
        "rag": "- Use only the numbered passages. No outside knowledge, no guessing.\n"
               "- After each statement taken from a passage, give its number in square brackets, for example [1] or [2][3].\n"
               f"- If the passages are not enough to answer for the device and brand asked about, the first line must be "
               f"{NO_ANSWER}, followed by a short note on what is missing.",
        "always": "- For work with a risk of electric shock, gas leak, fire, or that needs opening the compressor or "
                  "the control board: tell the user to cut the power and call a technician.\n"
                  "- Answer in the language of the question, briefly, step by step when it is a procedure.",
        "user": "Passages:\n{context}\n\nQuestion: {query}", "bare": "Question: {query}",
    },
    # G5 (AMA-143): a sufficient-context judge instead of an answer; read() takes its [NO_ANSWER] as "insufficient"
    "judge": {
        "role": "You check whether numbered passages from a home-appliance repair knowledge base are enough to answer "
                "a user's question.",
        "rag": f"- Sufficient means the passages give the cause and the fix or check for this problem, on the device "
               f"and brand the question names (a passage for all brands counts).\n"
               f"- Reply with exactly one line: {NO_ANSWER} if they are not sufficient, otherwise [SUFFICIENT].",
        "always": "",
        "user": "Passages:\n{context}\n\nQuestion: {query}", "bare": "Question: {query}",
    },
}
# AMA-166: `vi` with a narrower abstention rule (G1/O1: Haiku refused with a grade-2 passage in front of it, 7 of 8
# times on oracle context). General passages count, a partial answer says what is missing, [NO_ANSWER] only when
# no passage is about the problem asked.
PROMPTS["vi-partial"] = {**PROMPTS["vi"], "rag": (
    "- Chỉ dùng thông tin trong các đoạn tài liệu được đánh số. Không dùng kiến thức bên ngoài, không suy đoán.\n"
    "- Sau mỗi ý lấy từ tài liệu, ghi số của đoạn trong ngoặc vuông, ví dụ [1] hoặc [2][3].\n"
    "- Đoạn viết chung cho mọi hãng hoặc cho cùng loại thiết bị vẫn dùng được; khi đó nói rõ đây là hướng dẫn chung.\n"
    "- Nếu tài liệu chỉ trả lời được một phần, trả lời phần đó rồi nói ngắn gọn phần còn thiếu.\n"
    f"- Chỉ khi không đoạn nào nói về vấn đề được hỏi, dòng đầu tiên mới là {NO_ANSWER}, "
    "sau đó nói ngắn gọn còn thiếu thông tin gì.")}
# G6 (AMA-156): `vi` plus an instruction to write a safety warning when needed (the LLM-written arm)
PROMPTS["vi-safety"] = {**PROMPTS["vi"], "always": PROMPTS["vi"]["always"] + (
    "\n- Khi tình huống hoặc việc cần làm có nguy cơ mất an toàn (điện giật, rò điện, nước gần ổ điện, mùi khét, "
    "khói, tia lửa, mùi gas, môi chất lạnh, tháo vỏ máy), mở đầu câu trả lời bằng một dòng \"Cảnh báo an toàn:\" "
    "(\"Safety warning:\" nếu câu hỏi bằng tiếng Anh). Không viết dòng này khi không có nguy cơ.")}


def context(index: Index, sids: list[str], limit: int = 2000) -> str:
    """Numbered passages: [n] heading path (publisher), then the section text cut at `limit` characters."""
    blocks = []
    for n, sid in enumerate(sids, 1):
        s = index.sections[sid]
        source = index.sources.get(s["document_id"], {})
        blocks.append(f"[{n}] {' > '.join(s['heading_path'])} ({source.get('publisher') or s['document_id']})\n"
                      f"{s['text'][:limit]}")
    return "\n\n".join(blocks)


def build(index: Index, sids: list[str], query: str, context_mode: str = "full",
          order: str = "best") -> tuple[list[str], str, list]:
    """G2 (passages.py): (sids in the asked order, the context, what was kept of each section). A full section is cut
    at 2000 characters as before; the chunk modes are bounded by their window and are not cut."""
    sids, source = select(index, sids, query, context_mode, order)  # full and best = the index itself
    block = context(source, sids) if source is index else context(source, sids, limit=None)
    return sids, block, [source.sections[s].get("kept") for s in sids]


def messages(prompt: str, query: str, block: str) -> list[dict]:
    p = PROMPTS[prompt]
    system = "\n".join(x for x in ([p["role"], p["rag"], p["always"]] if block else [p["role"], p["always"]]) if x)
    return [{"role": "system", "content": system},
            {"role": "user", "content": p["user"].format(context=block, query=query) if block
             else p["bare"].format(query=query)}]


def percentile(values: list[int], q: float) -> int | None:
    """Nearest-rank percentile; None when nothing was timed."""
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(0, math.ceil(len(ordered) * q / 100) - 1)]


def read(answer: str, n: int) -> dict:
    """What can be read from an answer without judging it: the abstention marker and the passage numbers it cites."""
    cited = sorted({int(c) for c in CITE.findall(answer)})
    body = template_of(answer.lstrip())[1]  # the Safety Gate may have put its warning above the answer
    return {"abstained": body.startswith(NO_ANSWER), "cited": [c for c in cited if 1 <= c <= n],
            "invalid": sum(not 1 <= c <= n for c in cited)}


def generate(experiment: str, system: str, model: str, prompt: str = "vi", k: int = 5, split: str = "dev",
             variant: str | None = None, version: str | None = None, max_tokens: int | None = None,
             results: Path = RESULTS, root: Path = benchmark.BENCH, index_path: Path | None = None,
             answers: Path = CACHE / "answers", llm: LLM | None = None, effort: str = "low",
             thinking: str | None = None, live: bool = False, context_mode: str = "full",
             order: str = "best", gate: bool = False) -> Path:
    """live: no LLM cache, so every call is made and timed (latency runs).
    context_mode, order (G2, passages.py): which part of each section goes in the context, and in which order.
    gate: apply the Safety Gate (AMA-45) to each answer; the files get the suffix -gate."""
    folder, suffix = results / experiment, f".{variant}" if variant else ""
    index = Index(index_path or (INDEXES / version if version else latest()))
    qrels = read_qrels(root / "qrels" / f"{split}.qrels")
    run = run_of(folder, system + suffix, split)
    llm = llm or LLM(model, effort=effort, thinking=thinking, **({"cache": None} if live else {}))
    # Claude thinks before it answers (adaptive, even at effort low): 700 cut 45 of 50 answers short in the first run
    max_tokens = max_tokens or (4096 if getattr(llm, "claude", False) else 700)
    setting = f"{prompt}-k{k}" + (f"-{llm.effort}" if llm.effort else "")  # Claude: effort is part of the setting
    setting += "-nothink" if getattr(llm, "thinking", None) == "disabled" else ""
    setting += ("" if context_mode == "full" else f"-{context_mode}") + ("-docorder" if order == "document" else "")
    setting += "-gate" if gate else ""
    tag = f"{system}{suffix}.{model.replace('/', '--')}.{setting}"
    rows, tokens, latency, stops = [], {"prompt_tokens": 0, "completion_tokens": 0}, [], {}
    for q in benchmark.queries(split, root, variant):
        sids = [s for s, _ in run.get(q["query_id"], [])[:k]]
        sids, block, kept = build(index, sids, q["text"], context_mode, order)  # G2
        out = llm.chat(messages(prompt, q["text"], block), max_tokens=max_tokens)
        if gate:  # ponytail: the LLM is still called on BLOCK/ESCALATE (the policy says no call); skip it in the agent
            out = {**out, "content": apply(check_input(q["text"]), out["content"])}
        grades = [qrels.get(q["query_id"], {}).get(s) for s in sids]  # None = not judged
        rows.append({"query_id": q["query_id"], "query": q["text"], "context": sids, "grades": grades,
                     "answer": out["content"], **read(out["content"], len(sids)), "context_chars": len(block),
                     "prompt_tokens": out["usage"].get("prompt_tokens", 0), "kept": kept})
        for key in tokens:
            tokens[key] += out["usage"].get(key, 0)
        if out.get("latency_ms") is not None:
            latency.append(out["latency_ms"])
        stop = out.get("stop_reason") or "n/a"
        stops[stop] = stops.get(stop, 0) + 1
    out_dir = answers / experiment
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{tag}.{split}.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    with (out_dir / f"{tag}.{split}.sheet.tsv").open("w", encoding="utf-8", newline="") as f:  # for the members
        sheet = csv.writer(f, delimiter="\t")
        sheet.writerow(["query_id", "query", "answer", "cited_sections", "grounded_0_1_2", "citations_ok_0_1",
                        "abstention_ok_0_1", "annotator", "note"])
        for r in rows:
            sheet.writerow([r["query_id"], r["query"], " ".join(r["answer"].split()),
                            " ".join(r["context"][c - 1] for c in r["cited"]), "", "", "", "", ""])
    has = lambda r, grade: any(g is not None and g >= grade for g in r["grades"])
    cited = [r["grades"][c - 1] for r in rows for c in r["cited"]]
    answered = [r for r in rows if not r["abstained"]]
    record = {
        "system": system, "variant": variant, "split": split, "model": model, "prompt": prompt, "k": k,
        "max_tokens": max_tokens, "effort": llm.effort, "thinking": getattr(llm, "thinking", None) or "adaptive",
        "live": live, "index_version": index.manifest["index_version"], "context": context_mode, "order": order,
        "queries": len(rows), "tokens": tokens, "stop_reasons": stops,
        # wall time of each call when it was made (the cache keeps it); network to the provider included
        "latency_ms": {"p50": percentile(latency, 50), "p95": percentile(latency, 95), "n": len(latency)},
        "counts": {
            "abstained": len(rows) - len(answered),
            "abstained_with_grade2_in_context": sum(r["abstained"] and has(r, 2) for r in rows),
            "answered_without_relevant_context": sum(not has(r, 1) for r in answered),
            "answered_without_citation": sum(not r["cited"] for r in answered),
            "invalid_citations": sum(r["invalid"] for r in rows),
            "citations": len(cited), "citations_grade2": sum(g == 2 for g in cited),
            "citations_grade1": sum(g == 1 for g in cited), "citations_grade0": sum(g == 0 for g in cited),
            "citations_unjudged": sum(g is None for g in cited),
        },
    }
    path = folder / f"{tag}.gen.{split}.json"
    path.write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(record["counts"]), f"\nanswers and judging sheet: {out_dir}")
    return path
