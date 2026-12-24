"""KB2: answers (pipeline/steps.py) over the top 5 sections of the kb2 runs. Counts only, like G7; the texts go to
eval/cache/answers/kb2-more-appliances (they quote the KB). Run from data/: python ../eval/results/kb2-more-appliances/answers.py
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, ".")
from pipeline import steps  # noqa: E402
from pipeline.benchmark import BENCH, queries, read_run  # noqa: E402
from pipeline.common import INDEXES  # noqa: E402
from pipeline.detect import Vocab, detect  # noqa: E402
from pipeline.evaluate import read_qrels  # noqa: E402
from pipeline.generate import context  # noqa: E402
from pipeline.llm import LLM  # noqa: E402
from pipeline.models import CACHE  # noqa: E402
from pipeline.safety import check  # noqa: E402
from pipeline.search import Index  # noqa: E402

HERE = Path(__file__).parent
RUNS = (("breadth", "new", "kb-2026-12-22-a23a3a"), ("dev", "new", "kb-2026-12-22-a23a3a"), ("dev", "old", "kb-2026-12-10-53593f"))
llm = LLM("claude-haiku-5-5", effort="low", thinking="disabled")
(CACHE / "answers" / "kb2-more-appliances").mkdir(parents=True, exist_ok=True)
for split, kb, version in RUNS:
    index, qrels = Index(INDEXES / version), read_qrels(BENCH / "qrels" / f"{split}.qrels")
    if split == "dev":
        for line in (HERE / "labels.dev.tsv").read_text(encoding="utf-8").splitlines()[1:]:
            q, s, g, *_ = line.split("\t")
            qrels[q].setdefault(s, int(g))
    vocab = Vocab(index.path / "vocab")
    run = read_run(HERE / "runs" / split / f"kb2-{kb}-{version}.run", 5)[2]

    def one(q: dict) -> dict:
        sids, lang = run[q["query_id"]], steps.reply_language(q["text"])
        got = steps.parse(llm.chat(steps.messages(q["text"], context(index, sids, steps.LIMIT), lang), max_tokens=2048)["content"], len(sids))
        for s in got["steps"]:
            s["gate"] = check(s["text"], step=True)["decision"]
        return {"query_id": q["query_id"], "query": q["text"], "lang": lang, "input_gate": check(q["text"])["decision"], "context": sids,
                "grades": [qrels.get(q["query_id"], {}).get(s) for s in sids], **got}

    with ThreadPoolExecutor(12) as pool:
        rows = list(pool.map(one, queries(split)))
    (CACHE / "answers" / "kb2-more-appliances" / f"{split}.{kb}.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    texts = [[r["answer"], *(s["text"] for s in r["steps"])] for r in rows]
    cited = [r["grades"][c - 1] for r in rows for c in sorted({*r["answer_sources"], *(c for s in r["steps"] for c in s["sources"])})]
    all_steps = [s for r in rows for s in r["steps"]]
    record = {
        "split": split, "index_version": version, "queries": len(rows),
        "refused": [r["query_id"] for r in rows if not r["answerable"]],
        "refused with a grade-2 section in the context": sum(not r["answerable"] and 2 in r["grades"] for r in rows),
        "answered with only grade-0 sections": [r["query_id"] for r in rows if r["answerable"] and not any(r["grades"])],
        "steps": len(all_steps), "steps dropped (no source)": sum(r["dropped"] for r in rows),
        "steps flagged for a technician": sum(s["technician"] for s in all_steps),
        "steps stopped by the rules only": [s["text"] for s in all_steps if s["gate"] == "ESCALATE" and not s["technician"]],
        "texts in another language": sum(len(steps.WORD.findall(t)) > 4 and steps.reply_language(t) != r["lang"] for r, ts in zip(rows, texts) for t in ts),
        "sentences with a code the user did not name": sum(
            len(steps.unreported_codes(r["query"], ts, lambda t: detect(t, vocab)["error_code_ids"])) for r, ts in zip(rows, texts)),
        "asks": sum(r["ask"] is not None for r in rows),
        "citations": len(cited), "citations by grade": {str(g): sum(c == g for c in cited) for g in (2, 1, 0, None)},
        "questions stopped by the Safety Gate": {r["query_id"]: r["input_gate"] for r in rows if r["input_gate"] in ("BLOCK", "ESCALATE")}}
    (HERE / f"answers.{split}.{kb}.json").write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(record, ensure_ascii=False, indent=1))
