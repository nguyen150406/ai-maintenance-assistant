"""AMA-62: retrieval test collection tooling (evaluation-plan.md section 4).

    pool      leakage check, then the top-10 sections of several systems per query -> pools/<split>.tsv;
              --runs adds TREC run files of other systems (eval harness) to the same pool
    variants  regenerate variants/<split>.nodiac.jsonl (queries typed without diacritics, same qrels)
    judge   interactive relevance judgments (0/1/2) -> judgments/<split>.<annotator>.tsv
    qrels   merge judgments -> qrels/<split>.qrels (TREC) and report Cohen's kappa

Committed files hold IDs and grades only; judges read section text from their local index.
"""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import json
import re
from collections import defaultdict
from itertools import combinations
from pathlib import Path

from .analyze import WORD, fold, normalize
from .common import DATA
from .search import Index, latest

BENCH = DATA / "benchmark" / "retrieval"
DEPTH, FUSE_DEPTH, RRF_K, NGRAM = 10, 100, 60, 5
RUN_DEPTH = {"dense": 20}  # dense is the only run that matches across languages (VI query -> EN iFixit, EN -> VI cards)
OFFICIAL = {"source_types": ["official_support_article", "manual"]}
SLOTS = ("category_id", "brand_id", "model_id", "error_code_id")
# (run name, mode, analyzer); the hybrid runs fuse bm25-syllable+fold with dense
BASE_RUNS = [("bm25-v1", "bm25", "v1"), ("bm25-syllable+fold", "bm25", "syllable+fold"),
             ("bm25-word+fold", "bm25", "word+fold"), ("tfidf-syllable+fold", "tfidf", "syllable+fold"),
             ("dense", "dense", None)]
GUIDE = """2 = answers the query for the stated device/brand (cause + fix of the symptom, or meaning + action of the code)
1 = on topic but partial, or right only for another brand/model when the advice is generic
0 = not useful for this query
Ambiguous queries: judge against their hidden_facts (device, brand, detail), not only the words typed"""


PRELABELS = {"claude"}  # LLM labels, dev only: they fill the dev qrels where no member judged (evaluation plan 4.4)


def read_lines(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def queries(split: str, root: Path = BENCH, variant: str | None = None) -> list[dict]:
    """The queries of a split; with a variant (nodiac, xl), the queries that have one, reworded, with the original
    query's slots and strata and a `variant` key. Variants share the original qrels."""
    qs = read_lines(root / f"{split}.jsonl")
    if not variant:
        return qs
    other = {v["query_id"]: v for v in read_lines(root / "variants" / f"{split}.{variant}.jsonl")}
    return [{**q, "text": other[q["query_id"]]["text"], "language": other[q["query_id"]]["language"],
             "variant": variant} for q in qs if q["query_id"] in other]


def variant_names(split: str, root: Path = BENCH) -> list[str]:
    return sorted(p.stem.split(".", 1)[1] for p in (root / "variants").glob(f"{split}.*.jsonl"))


def nodiac(text: str) -> str:
    """The text as typed without diacritics; case and punctuation kept ("Điều hoà" -> "Dieu hoa")."""
    return fold(text.replace("Đ", "D"))


def variants(split: str, root: Path = BENCH) -> Path:
    """Write variants/<split>.nodiac.jsonl from the Vietnamese queries typed with diacritics."""
    rows = [{"query_id": q["query_id"], "variant": "nodiac", "text": nodiac(q["text"]), "language": "vi",
             "status": "approved", "origin": "derived"}
            for q in queries(split, root) if q["language"] == "vi" and nodiac(q["text"]) != q["text"]]
    path = root / "variants" / f"{split}.nodiac.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(f"{path.relative_to(root)}: {len(rows)} queries without diacritics")
    return path


def ngrams(text: str, n: int = NGRAM) -> set[tuple]:
    words = [fold(w) for w in WORD.findall(normalize(text))]  # copying without diacritics is still copying
    return {tuple(words[i:i + n]) for i in range(len(words) - n + 1)}


def leaks(qs: list[dict], index: Index) -> list[str]:
    """Queries that share a 5-syllable sequence with KB wording (A4.8), diacritics ignored: section and card text,
    headings and titles (every chunk starts with them), symptom labels and synonyms."""
    texts = [(sid, t) for sid, sec in index.sections.items() for t in [sec["text"], *sec["heading_path"]]]
    for line in (index.path / "vocab" / "symptoms.jsonl").read_text(encoding="utf-8").splitlines():
        sym = json.loads(line)
        texts += [(sym["symptom_id"], t) for lang, label in sym["label"].items()
                  for t in [label, *sym.get("synonyms", {}).get(lang, [])]]
    seen: dict[tuple, str] = {}
    for where, text in texts:
        for g in ngrams(text):
            seen.setdefault(g, where)
    hits = {q["query_id"]: next((g for g in sorted(ngrams(q["text"])) if g in seen), None) for q in qs}
    return [f"{qid}: '{' '.join(g)}' also in {seen[g]}" for qid, g in hits.items() if g]


def rrf(*rankings: list[tuple]) -> list[str]:
    fused: dict[str, float] = defaultdict(float)
    for ranking in rankings:
        for r, (sid, _) in enumerate(ranking, 1):
            fused[sid] += 1 / (RRF_K + r)
    return sorted(fused, key=lambda s: (-fused[s], s))


def runs(q: dict, index: Index, query_vector) -> dict[str, list[str]]:
    scores = {name: index.scores(q["text"], mode, query_vector, **({"analyzer": a} if a else {}))
              for name, mode, a in BASE_RUNS}
    out = {name: [s for s, _ in index.rank(scores[name], RUN_DEPTH.get(name, DEPTH), positive=mode != "dense")]
           for name, mode, _ in BASE_RUNS}
    slots = {k: q[k] for k in SLOTS if k in q}
    for suffix, filters in (("", None), ("-official", OFFICIAL), ("-slots", slots)):
        lexical = index.rank(scores["bm25-syllable+fold"], FUSE_DEPTH, filters)
        dense = index.rank(scores["dense"], FUSE_DEPTH, filters, positive=False)
        out[f"hybrid-rrf{RRF_K}{suffix}"] = rrf(lexical, dense)[:DEPTH]
    return out


def read_pool(path: Path) -> tuple[list[str], dict[tuple, set]]:
    header, rows = [], {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith("#"):
                header.append(line)
            elif line and not line.startswith("query_id"):
                qid, sid, hits = line.split("\t")
                rows[(qid, sid)] = set(hits.split(","))
    return header, rows


RUN_FILE = re.compile(r"(kb-\d{4}-\d{2}-\d{2}-[0-9a-f]{6}(?:\+[a-z0-9-]+)?)\.run$")  # +name: eval-only variant


def read_run(path: Path, depth: int = DEPTH) -> tuple[str, str, dict[str, list[str]]]:
    """(run tag, index version, {query_id: section_ids in rank order}) of a TREC run file named
    <system>-<index_version>.run, as the eval harness writes them; only the top `depth` per query."""
    version = RUN_FILE.search(path.name)
    if not version:
        raise SystemExit(f"{path.name}: run files are named <system>-<index_version>.run")
    tags, ranked = set(), defaultdict(list)
    for line in path.read_text(encoding="utf-8").splitlines():
        qid, _, sid, rank, _, tag = line.split()
        tags.add(tag)
        ranked[qid].append((int(rank), sid))
    if len(tags) != 1:
        raise SystemExit(f"{path.name}: expected one run tag, found {sorted(tags)}")
    return tags.pop(), version.group(1), {q: [s for _, s in sorted(r)[:depth]] for q, r in ranked.items()}


def pool(split: str, index_path: Path | None = None, root: Path = BENCH, encode=None,
         run_files: tuple[Path, ...] = ()) -> Path:
    index = Index(index_path or latest())
    qs = queries(split, root)
    others = [{**q, "query_id": f"{q['query_id']}.{v}"} for v in variant_names(split, root)
              for q in queries(split, root, v)]
    if problems := leaks(qs + others, index):
        raise SystemExit("queries copy KB text; reword them first:\n  " + "\n  ".join(problems))
    encode = encode or index.encode_query
    path = root / "pools" / f"{split}.tsv"
    header, rows = read_pool(path)  # incremental: new runs add to the pool, judgments stay valid
    names = set()
    for q in qs:
        for name, ranking in runs(q, index, encode(q["text"])).items():
            names.add(name)
            for r, sid in enumerate(ranking, 1):
                rows.setdefault((q["query_id"], sid), set()).add(f"{name}@{r}")
    v = index.manifest["index_version"]
    runs_header = {f"# run {n} {v} depth {RUN_DEPTH.get(n, DEPTH)}" for n in names}
    ids = {q["query_id"] for q in qs}
    for run_file in map(Path, run_files):
        tag, version, ranked = read_run(run_file)
        if unknown := sorted(set(ranked) - ids):
            raise SystemExit(f"{run_file.name}: queries not in {split}: {', '.join(unknown[:5])}")
        if missing := sorted({s for r in ranked.values() for s in r} - set(index.sections)):
            raise SystemExit(f"{run_file.name}: sections not in {v}: {', '.join(missing[:5])}")
        names.add(tag)
        runs_header.add(f"# run {tag} {version} depth {DEPTH}")
        for qid, ranking in ranked.items():
            for r, sid in enumerate(ranking, 1):
                rows.setdefault((qid, sid), set()).add(f"{tag}@{r}")
    header = sorted(set(header) | runs_header)
    order = sorted(rows, key=lambda k: (k[0], hashlib.sha1(k[1].encode()).hexdigest()))  # not in system rank order
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(header + ["query_id\tsection_id\truns"]
                              + [f"{q}\t{s}\t{','.join(sorted(rows[q, s]))}" for q, s in order]) + "\n",
                    encoding="utf-8")
    per_query = defaultdict(int)
    for q, _ in rows:
        per_query[q] += 1
    print(f"{path.relative_to(root)}: {len(rows)} (query, section) pairs for {len(per_query)} queries, "
          f"{len(rows) / max(len(per_query), 1):.1f} per query, from {sum(h.startswith('# run ') for h in header)} runs "
          f"on {v}")
    return path


def read_notes(split: str, annotator: str, root: Path = BENCH) -> dict[tuple, str]:
    path = root / "judgments" / f"{split}.{annotator}.tsv"
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as f:
        return {(r["query_id"], r["section_id"]): r.get("note") or "" for r in csv.DictReader(f, delimiter="\t")}


def read_judgments(split: str, root: Path = BENCH) -> dict[str, dict[tuple, int]]:
    """{annotator: {(query_id, section_id): grade}}; the adjudication file is the annotator 'adj'."""
    out = {}
    for path in sorted((root / "judgments").glob(f"{split}.*.tsv")):
        with path.open(encoding="utf-8", newline="") as f:
            out[path.stem.split(".", 1)[1]] = {(r["query_id"], r["section_id"]): int(r["grade"])
                                               for r in csv.DictReader(f, delimiter="\t")}
    return out


def conflicts(judged: dict[str, dict[tuple, int]]) -> dict[tuple, dict[str, int]]:
    by_pair: dict[tuple, dict[str, int]] = defaultdict(dict)
    for annotator, grades in judged.items():
        if annotator != "adj" and annotator not in PRELABELS:
            for key, g in grades.items():
                by_pair[key][annotator] = g
    adj = judged.get("adj", {})
    return {k: v for k, v in by_pair.items() if len(set(v.values())) > 1 and k not in adj}


def judge(split: str, annotator: str, pattern: str = "*", adjudicate: bool = False, index_path: Path | None = None,
          root: Path = BENCH, ask=input, review: str | None = None) -> int:
    """Interactive 0/1/2 judging. With review="claude", go through that file's LLM labels instead: Enter keeps the
    proposed grade, a key replaces it; the member's grades are written as their own judgments."""
    from fnmatch import fnmatch

    index = Index(index_path or latest())
    qs = {q["query_id"]: q for q in queries(split, root)}
    _, rows = read_pool(root / "pools" / f"{split}.tsv")
    judged = read_judgments(split, root)
    name = "adj" if adjudicate else annotator
    open_conflicts = conflicts(judged)
    proposed, notes = judged.get(review, {}), read_notes(split, review, root) if review else {}
    if review and not proposed:
        raise SystemExit(f"no {split}.{review}.tsv judgments to review")
    todo = [k for k in rows if fnmatch(k[0], pattern) and k not in judged.get(name, {})
            and (k in open_conflicts if adjudicate else True) and (k in proposed if review else True)]
    path = root / "judgments" / f"{split}.{name}.tsv"
    path.parent.mkdir(parents=True, exist_ok=True)
    new = not path.exists()
    mode = " (adjudication)" if adjudicate else f" (review of {review}: Enter keeps its grade)" if review else ""
    print(f"{len(todo)} to judge as {annotator}{mode}. Keys: 0 1 2, s skip, ? guide, q quit\n{GUIDE}")
    with path.open("a", encoding="utf-8", newline="") as f:
        if new:
            f.write("query_id\tsection_id\tgrade\tannotator\tjudged_at\n")
        for n, (qid, sid) in enumerate(todo, 1):
            q, sec = qs[qid], index.sections.get(sid)
            if sec is None:
                print(f"{sid} is not in {index.path.name}; skipped")
                continue
            src = index.sources[sec["document_id"]]
            tags = ", ".join(f"{k}={q[k]}" for k in ("query_type",) + SLOTS if k in q)
            if "hidden_facts" in q:
                tags += "\n    hidden_facts (judge against these): " + ", ".join(f"{k}={v}" for k, v in q["hidden_facts"].items())
            print(f"\n{'=' * 100}\n[{n}/{len(todo)}] {qid}  {q['text']}\n    ({tags})\n{'-' * 100}\n"
                  f"{sid}  [{src['source_type']}, {', '.join(src.get('brand_ids') or ['all brands'])}]\n"
                  f"{src['title']} — {' > '.join(sec['heading_path'][1:]) or '(top)'}\n\n{sec['text'][:3000]}")
            if adjudicate:
                print(f"\n    judgments: {open_conflicts[qid, sid]}")
            if review:
                print(f"\n    {review}: {proposed[qid, sid]}  {notes.get((qid, sid), '')}")
            prompt = f"grade [Enter = {proposed[qid, sid]}]> " if review else "grade> "
            while (answer := ask(prompt).strip().lower() or (str(proposed[qid, sid]) if review else "")) == "?" \
                    or answer not in {"0", "1", "2", "s", "q"}:
                print(GUIDE)
            if answer == "q":
                break
            if answer != "s":
                stamp = dt.datetime.now(dt.UTC).isoformat(timespec="seconds")
                f.write(f"{qid}\t{sid}\t{answer}\t{annotator}\t{stamp}\n")
                f.flush()  # every judgment is on disk at once
    return 0


def kappas(judged: dict[str, dict[tuple, int]]) -> list[tuple]:
    """(a, b, pairs, binary kappa on grade >= 1, linearly weighted kappa on grades) per annotator pair."""
    from sklearn.metrics import cohen_kappa_score

    out = []
    for a, b in combinations(sorted(k for k in judged if k != "adj"), 2):
        common = sorted(set(judged[a]) & set(judged[b]))
        if common:
            x, y = [judged[a][k] for k in common], [judged[b][k] for k in common]
            out.append((a, b, len(common), cohen_kappa_score([g > 0 for g in x], [g > 0 for g in y]),
                        cohen_kappa_score(x, y, weights="linear", labels=[0, 1, 2])))
    return out


def qrels(split: str, root: Path = BENCH) -> int:
    judged = read_judgments(split, root)
    _, rows = read_pool(root / "pools" / f"{split}.tsv")
    adj, final = judged.get("adj", {}), {}
    for annotator, grades in judged.items():
        for key, g in grades.items():
            if annotator != "adj" and annotator not in PRELABELS:
                final[key] = min(g, final.get(key, g))  # disagreements count low until adjudicated
    members = len(final)
    if split != "test":  # a member's grade wins; test qrels are members only
        for annotator in PRELABELS:
            for key, g in judged.get(annotator, {}).items():
                final.setdefault(key, g)
    final.update(adj)
    path = root / "qrels" / f"{split}.qrels"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(f"{q} 0 {s} {final[q, s]}\n" for q, s in sorted(final)), encoding="utf-8")

    pooled = {q for q, _ in rows}
    relevant = {q for (q, _), g in final.items() if g > 0}
    print(f"{path.relative_to(root)}: {len(final)} judgments ({len(final) - members} LLM labels), "
          f"{len(pooled & {q for q, _ in final})}/{len(pooled)} "
          f"pooled queries judged, {len(set(rows) - set(final))} pooled pairs not judged yet")
    for a, b, n, binary, weighted in kappas(judged):
        print(f"kappa {a}-{b} on {n} pairs: binary {binary:.2f}, linear weighted {weighted:.2f} (target >= 0.6)")
    if open_conflicts := conflicts(judged):
        print(f"{len(open_conflicts)} disagreements wait for adjudication (judge --adjudicate); qrels use the lower grade")
    if fully := sorted(q for q in pooled if all((q, s) in final for (p, s) in rows if p == q) and q not in relevant):
        print(f"fully judged queries with no relevant section (excluded from means): {', '.join(fully)}")
    return 0
