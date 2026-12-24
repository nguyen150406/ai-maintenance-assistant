"""CLI: uv run python -m pipeline <command> (run from data/)."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

SPLITS = ["dev", "test", "breadth"]  # breadth: draft questions about the devices and brands added on 2026-12-22


def main() -> int:
    p = argparse.ArgumentParser(prog="pipeline")
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("collect", help="download registered sources into data/raw (AMA-23)")
    c.add_argument("--only", nargs="*", help="source_ids to collect")
    c.add_argument("--force", action="store_true", help="download again even if already collected")
    e = sub.add_parser("extract", help="extract stable sections from raw files (AMA-25)")
    e.add_argument("--only", nargs="*", help="source_ids to extract")
    k = sub.add_parser("chunk", help="compare chunking strategies on the extracted corpus (AMA-35)")
    k.add_argument("--config", default="configs/kb.yaml")
    b = sub.add_parser("build", help="build an immutable index version: chunks, BM25, embeddings (AMA-39)")
    b.add_argument("--config", default="configs/kb.yaml")
    b.add_argument("--version", help="index version name (default kb-<date>-<hash6>)")
    s = sub.add_parser("search", help="query an index version, print sections with provenance (AMA-39, AMA-42)")
    s.add_argument("query")
    s.add_argument("--version", help="index version (default: latest build)")
    s.add_argument("--mode", choices=["bm25", "tfidf", "dense"], default="bm25")
    s.add_argument("-k", type=int, default=5)
    s.add_argument("--analyzer", help="lexical analyzer spec (default: the version's), e.g. syllable+fold")
    s.add_argument("--k1", type=float)
    s.add_argument("--b", type=float)
    s.add_argument("--category", dest="category_id")
    s.add_argument("--brand", dest="brand_id")
    s.add_argument("--model", dest="model_id")
    s.add_argument("--error-code", dest="error_code_id", help="error_code_id, e.g. samsung:washer:4C")
    s.add_argument("--source-types", type=lambda v: v.split(","), help="comma-separated, e.g. official_support_article")
    d = sub.add_parser("load-db", help="load an index version into the PostgreSQL kb schema (DATABASE_URL)")
    d.add_argument("--version", help="index version (default: latest build)")
    v = sub.add_parser("validate", help="integrity and compatibility checks of the KB (AMA-40)")
    v.add_argument("--version", help="index version to check (default: latest build, if any)")
    o = sub.add_parser("pool", help="leakage check and top-10 pooling of the retrieval queries (AMA-62)")
    o.add_argument("--split", default="dev", choices=SPLITS)
    o.add_argument("--version", help="index version (default: latest build)")
    o.add_argument("--runs", nargs="*", default=[], help="TREC run files of other systems to add (top 10 each)")
    vr = sub.add_parser("variants", help="regenerate the no-diacritics query variants of a split (AMA-62)")
    vr.add_argument("--split", default="dev", choices=SPLITS)
    j = sub.add_parser("judge", help="judge pooled sections 0/1/2 (AMA-62)")
    j.add_argument("--split", default="dev", choices=SPLITS)
    j.add_argument("--annotator", required=True, choices=["M1", "M2", "M3"])
    j.add_argument("--queries", default="*", help="query_id glob, e.g. 'q-dev-0[0-1]*'")
    j.add_argument("--adjudicate", action="store_true", help="judge only open disagreements")
    j.add_argument("--review", choices=["claude"], help="go through LLM labels: Enter keeps a grade")
    j.add_argument("--version", help="index version to read section text from (default: latest build)")
    r = sub.add_parser("qrels", help="merge judgments into TREC qrels, report kappa (AMA-62)")
    r.add_argument("--split", default="dev", choices=SPLITS)
    ev = sub.add_parser("eval", help="run systems (eval/systems/*.yaml) on a split, write runs and metrics (AMA-30)")
    ev.add_argument("--system", nargs="+", required=True, help="system YAML files")
    ev.add_argument("--split", default="dev", choices=SPLITS)
    ev.add_argument("--variant", choices=["nodiac", "xl", "minus-brand", "minus-category", "minus-code"],
                    help="score a query variant (same qrels)")
    ev.add_argument("--experiment", default="scratch", help="folder under eval/results/")
    ev.add_argument("--version", help="index version (default: latest build)")
    ev.add_argument("--device", default="auto", help="auto, cpu, mps or cuda")
    ev.add_argument("--latency", action="store_true", help="warm up and time queries with the reranker cache off")
    ev.add_argument("--final", action="store_true", help="required for the single test run")
    cp = sub.add_parser("compare", help="significance of systems against a baseline (AMA-30)")
    cp.add_argument("--experiment", required=True)
    cp.add_argument("--baseline", required=True, help="system name of the baseline")
    cp.add_argument("--systems", nargs="*", help="system names (default: all others in the experiment)")
    cp.add_argument("--metric", default="ndcg@10")
    cp.add_argument("--split", default="dev", choices=SPLITS)
    cp.add_argument("--variant", choices=["nodiac", "xl"])
    cp.add_argument("--by", choices=["query_type", "language", "category"], help="also show deltas per stratum")
    cp.add_argument("--jira", metavar="ISSUE", help="post the table on this Jira task, each system's row on its subtask")
    cv = sub.add_parser("cv", help="choose a setting in a family of systems by k-fold cross-validation (R2)")
    cv.add_argument("--experiment", required=True)
    cv.add_argument("--family", required=True, help="tag glob, e.g. 'r2-syllable-fold-k*'")
    cv.add_argument("--baseline", required=True, help="system name of the baseline (may be in the family)")
    cv.add_argument("--metric", default="ndcg@10")
    cv.add_argument("--folds", type=int, default=5)
    cv.add_argument("--split", default="dev", choices=SPLITS)
    er = sub.add_parser("errors", help="where each query loses its answer, from the runs of an experiment (M07.8)")
    er.add_argument("--experiment", required=True)
    er.add_argument("--stages", nargs="+", required=True, help="system names in pipeline order; the last is analysed")
    er.add_argument("--first", help="the stage the last one reranks (default: the one before it)")
    er.add_argument("--depth", type=int, default=50, help="how many sections the last stage reads")
    er.add_argument("--split", default="dev", choices=SPLITS)
    er.add_argument("--variant", choices=["nodiac", "xl"])
    er.add_argument("--version", help="index version (default: latest build)")
    ga = sub.add_parser("gate", help="does a system's top score tell when its top k holds no answer? (RQ6)")
    ga.add_argument("--experiment", required=True)
    ga.add_argument("--system", required=True)
    ga.add_argument("-k", type=int, default=5)
    ga.add_argument("--split", default="dev", choices=SPLITS)
    ga.add_argument("--variants", nargs="*", default=[], choices=["nodiac", "xl"], help="variants to add as instances")
    ga.add_argument("--answers", type=Path, help="G1 answers (jsonl) on the same run: also gate on [NO_ANSWER]")
    ga.add_argument("--signal", help="experiment/system whose top score is the signal (default: the system itself)")
    ge = sub.add_parser("generate", help="answer the queries from the top k of a run file with an LLM (M07.4)")
    ge.add_argument("--experiment", required=True, help="folder under eval/results/ that holds the run")
    ge.add_argument("--system", required=True, help="system name whose run gives the context")
    ge.add_argument("--model", required=True, help="LLM id: claude-* through the Anthropic SDK (extra `llm`), "
                    "anything else at the OpenAI-compatible endpoint (Groq)")
    ge.add_argument("--effort", default="low", choices=["low", "medium", "high"], help="Claude only: output effort")
    ge.add_argument("--thinking", choices=["disabled"], help="Claude only: turn thinking off (default adaptive)")
    ge.add_argument("--live", action="store_true", help="skip the LLM cache: every call is made and timed")
    ge.add_argument("--cite", choices=["baseline", "section", "sentence", "repair"],
                    help="G4 (AMA-138), results in g4-citations: baseline = the vi prompt, section or sentence = "
                    "citation prompt at that level, repair = sentence + validator + one repair round")
    ge.add_argument("--gate", action="store_true", help="apply the Safety Gate to each answer (AMA-45)")
    ge.add_argument("--prompt", default="vi", choices=["vi", "vi-partial", "vi-safety", "en", "judge"],
                    help="language of the system prompt; vi-partial = vi with a narrower abstention rule (AMA-166); "
                    "judge = G5 sufficient-context judge")
    ge.add_argument("-k", type=int, default=5, help="sections in the context; 0 = LLM only")
    ge.add_argument("--split", default="dev", choices=SPLITS)
    ge.add_argument("--variant", choices=["nodiac", "xl"])
    ge.add_argument("--version", help="index version (default: latest build)")
    ge.add_argument("--context", default="full", choices=["full", "chunks", "chunks+neighbours"],
                    help="G2 (AMA-140): the whole section, its best BM25 chunk, or that chunk and its neighbours (±1)")
    ge.add_argument("--order", default="best", choices=["best", "document"],
                    help="G2 (AMA-141): passages best first, or grouped by document and in its order")
    no = sub.add_parser("noise", help="runs of one generate setting on the same contexts: how often each query abstains")
    no.add_argument("--experiment", required=True, help="folder under eval/results/ that gets the report")
    no.add_argument("--runs", nargs="+", required=True, help="every run by name, `<experiment>/<tag>`")
    no.add_argument("--split", default="dev", choices=SPLITS)
    cx = sub.add_parser("contexts", help="G2: the context variants of an experiment against their baseline")
    cx.add_argument("--experiment", required=True)
    cx.add_argument("--tags", nargs="+", required=True, help="generate settings of the experiment, the baseline first")
    cx.add_argument("--runs", nargs="+", required=True,
                    help="runs of the baseline setting, `<experiment>/<tag>`, the cached one first")
    cx.add_argument("--split", default="dev", choices=SPLITS)
    lr = sub.add_parser("lro", help="leave-relevant-out run of a dev run: contexts with no answer by construction (G5)")
    lr.add_argument("--experiment", required=True, help="folder under eval/results/ that receives the runs")
    lr.add_argument("--source", required=True, help="experiment/system of the run to link and to transform")
    lr.add_argument("--variant", choices=["nodiac", "xl"])
    lr.add_argument("--repeat", help="also write both runs as <system>-<repeat>, for a second answer run")
    gs = sub.add_parser("gates", help="compare refusal gates on real and leave-relevant-out contexts (G5, AMA-144)")
    gs.add_argument("--experiment", default="g5-combined-gate")
    gs.add_argument("--variant", choices=["nodiac"])
    gs.add_argument("--collect", action="store_true",
                    help="first read the refusal decisions from the answer files into decisions.dev.json")
    cr = sub.add_parser("crag", help="A3: report on the corrective-retrieval runs of an experiment, or count LLM calls")
    cr.add_argument("--experiment", help="folder under eval/results/ (report)")
    cr.add_argument("--baseline", help="system name the corrective runs are compared with (report)")
    cr.add_argument("--detail", help="system name whose corrected queries are listed one by one (report)")
    cr.add_argument("--since", help="UTC ISO time: count the live calls of the usage log from then on (report)")
    cr.add_argument("--count", nargs="+", metavar="SYSTEM", help="system YAML files: print how many LLM calls a run "
                    "would send (those not in the cache) and send none")
    cr.add_argument("--split", default="dev", choices=["dev"])
    cr.add_argument("--variant", choices=["nodiac", "xl"], help="with --count")
    a1 = sub.add_parser("a1", help="clarifying-question agent against single-shot retrieval, simulated user (A1)")
    a1.add_argument("--users", nargs="+", default=["lookup", "haiku"], choices=["lookup", "haiku"],
                    help="simulated users; haiku phrases its replies with Claude Haiku 5.5 (cached)")
    a1.add_argument("--seed", type=int, default=0, help="seed of the haiku user (part of its cache key)")
    ch = sub.add_parser("check", help="CI checks of relevance judgments and experiment results (AMA-71)")
    ch.add_argument("--verify", nargs="+", metavar="RESULT_JSON",
                    help="rerun these dirty results from the commit; list the ones that reproduce in verified.tsv")
    args = p.parse_args()

    if args.cmd == "collect":
        from . import collect
        return 1 if collect.run(args.only, args.force) else 0
    if args.cmd == "extract":
        from . import extract
        return 1 if extract.run(args.only) else 0
    if args.cmd == "chunk":
        from . import chunk
        return chunk.run(args.config)
    if args.cmd == "build":
        from . import build
        return build.run(args.config, args.version)
    if args.cmd == "search":
        from . import search
        filters = {f: getattr(args, f) for f in ("category_id", "brand_id", "model_id", "error_code_id", "source_types")}
        params = {"analyzer": args.analyzer, "k1": args.k1, "b": args.b}
        return search.run(args.query, args.version, args.mode, args.k, filters, params)
    if args.cmd == "load-db":
        from . import db
        return db.run(args.version)
    if args.cmd in ("pool", "judge", "qrels", "variants"):
        from . import benchmark
        from .common import INDEXES
        index = INDEXES / args.version if getattr(args, "version", None) else None
        if args.cmd == "pool":
            return 0 if benchmark.pool(args.split, index, run_files=tuple(args.runs)) else 1
        if args.cmd == "variants":
            return 0 if benchmark.variants(args.split) else 1
        if args.cmd == "judge":
            return benchmark.judge(args.split, args.annotator, args.queries, args.adjudicate, index,
                                   review=args.review)
        return benchmark.qrels(args.split)
    if args.cmd == "eval":
        from . import evaluate
        records = evaluate.evaluate([Path(p) for p in args.system], args.split, args.variant, args.experiment,
                                    args.version, device_name=args.device, latency=args.latency, final=args.final)
        return 0 if records else 1
    if args.cmd == "cv":
        from . import evaluate
        evaluate.cv(args.experiment, args.family, args.baseline, args.metric, args.folds, args.split)
        return 0
    if args.cmd == "check":
        from . import checks
        return checks.verify(args.verify) if args.verify else checks.run()
    if args.cmd == "compare":
        from . import evaluate
        evaluate.compare(args.experiment, args.baseline, args.systems, args.metric, args.split, args.variant, args.by,
                         jira=args.jira)
        return 0
    if args.cmd == "errors":
        from . import analysis
        analysis.errors(args.experiment, args.stages, args.first, args.depth, args.split, args.variant, args.version)
        return 0
    if args.cmd == "gate":
        from . import analysis
        analysis.gate(args.experiment, args.system, args.k, args.split, tuple(args.variants), answers=args.answers,
                      signal=args.signal)
        return 0
    if args.cmd == "generate" and args.cite:
        from . import cite
        cite.run(args.experiment, args.system, args.model, args.cite, args.k, args.split, args.effort, args.thinking,
                 live=args.live)
        return 0
    if args.cmd == "generate":
        from . import generate
        generate.generate(args.experiment, args.system, args.model, args.prompt, args.k, args.split, args.variant,
                          args.version, effort=args.effort, thinking=args.thinking, live=args.live,
                          context_mode=args.context, order=args.order, gate=args.gate)
        return 0
    if args.cmd == "noise":
        from . import answerdiff
        answerdiff.noise(args.experiment, args.runs, args.split)
        return 0
    if args.cmd == "contexts":
        from . import answerdiff
        answerdiff.contexts(args.experiment, args.tags, args.runs, args.split)
        return 0
    if args.cmd == "lro":
        from . import leaveout
        leaveout.write(args.experiment, args.source, variant=args.variant, repeat=args.repeat)
        return 0
    if args.cmd == "gates":
        from . import leaveout
        if args.collect:
            leaveout.collect(args.experiment)
        leaveout.compare(args.experiment, variant=args.variant)
        return 0
    if args.cmd == "crag":
        from . import crag
        if args.count:
            crag.new_calls([Path(p) for p in args.count], args.split, args.variant)
        else:
            crag.report(args.experiment, args.baseline, args.split, args.since, args.detail)
        return 0
    if args.cmd == "a1":
        from . import agent
        agent.a1(tuple(args.users), seed=args.seed)
        return 0
    if args.cmd == "validate":
        from . import validate_kb
        return validate_kb.run(args.version)
    return 2


if __name__ == "__main__":
    sys.exit(main())
