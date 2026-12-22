# eval

Reproducible retrieval experiments (AMA-30 harness; experiments are AMA-8). A system is a YAML file. `pipeline eval` runs it on the dev queries, writes a TREC run and the metrics with everything needed to rerun it. `pipeline compare` tests systems against a baseline. Protocol: `docs/05-evaluation/evaluation-plan.md`. Queries, pools and qrels: `data/benchmark/retrieval/`.

## Quick start

```bash
cd data
uv sync --extra dense                     # sentence-transformers, torch
uv run --extra dense python -m pipeline eval --experiment r3-embedders --version kb-2026-12-10-53593f \
    --system ../eval/systems/dense-e5-small.yaml ../eval/systems/dense-bge-m3.yaml
uv run --extra dense python -m pipeline eval --experiment r3-embedders --variant nodiac --system ...   # same qrels
uv run python -m pipeline compare --experiment r3-embedders --baseline dense-e5-small            # nDCG@10
uv run python -m pipeline compare --experiment r3-embedders --baseline dense-e5-small --metric recall@100 --by language
```

`--version` pins the frozen KB. Without it the latest local build is used, so always pass it. The frozen KB for all dev experiments is `kb-2026-12-10-53593f`: 132 documents, 1,070 sections, 1,349 chunks, chunks hash `51ccfe59…`. A change of chunking or enrichment builds a new version and compares across versions; `compare` notes when two systems ran on different chunks. KB2 (2026-12-22) adds 586 sources in `kb-2026-12-22-a23a3a`; the frozen dev qrels do not cover its new sections, so compare the two versions the way `results/kb2-more-appliances` does.

## System files (`eval/systems/*.yaml`)

```yaml
name: hybrid-bge-m3-rerank20            # run tag; defaults to the file name
retrievers:                             # one or more, scored on chunks, mapped to sections by MaxP
  - {mode: bm25, analyzer: syllable+fold, k1: 1.2, b: 0.75}   # analyzer: v1 | syllable | word, +fold, +stop
  - {mode: tfidf, analyzer: syllable+fold}
  - {mode: dense, model: BAAI/bge-m3, revision: <40-char commit>, max_seq_length: 1024,
     query_prefix: "...", passage_prefix: "...", batch_size: 16}  # prefixes default to the model card's prompts
fusion: {method: rrf, k: 60, depth: 100}  # or {method: cc, weights: [0.3, 0.7], depth: 100}: min-max convex combination
rerank: {model: BAAI/bge-reranker-v2-m3, revision: <commit>, top_n: 20, max_length: 512,
         query_template: "{text}", passage_template: "{text}"}
filters: none                           # none | slots (the query's gold slots, RQ2 upper bound) | official | {field: value}
depth: 100                              # sections kept per query in the run file
```

Options for the language and diacritics experiments (L1, C3, Q2, K3):

```yaml
retrievers:
  - {mode: dense, model: ..., split: language}     # one ranking per chunk language, all fused (equal weights)
  - {mode: dense, model: ..., center: language, alpha: 1.0}  # subtract each language's centroid offset, then renormalize
  - {mode: dense, model: ..., folded: true}        # also index a copy without diacritics of every accented chunk (MaxP)
  - {mode: bm25, analyzer: syllable+fold,          # BM25 also reads a machine translation of the chunks
     translate: {model: VietAI/envit5-translation, revision: <commit>, only: en}}   # only: translate these chunk languages
query: {restore: {model: nrl-ai/vn-diacritic-vit5-base, revision: <commit>, mode: fuse}}  # fuse | replace; model: kb-bigram needs no download
#      translate: {model: VietAI/envit5-translation, revision: <commit>, only: en}  # T1: also search the query in the other language
rerank: {model: ..., onnx_file: onnx/model_qint8_arm64.onnx}   # score with onnxruntime on CPU instead of torch
```

- `query.restore` runs only on queries that `analyze.unaccented_vietnamese` detects (no diacritics, mostly Vietnamese syllables). `fuse` searches both wordings and fuses all rankings; `replace` searches the restored wording only. The reranker reads the restored wording. A restorer may change diacritics only: any other change is dropped word by word. The rewrites are saved in the result file (`rewrites`).
- `query.translate` (T1) translates the (restored) query into the other language, read from the text, and fuses the rankings of both wordings; `only: en` translates English queries only. The reranker reads the query, not the translation. The translations are saved in the result file (`translations`).
- `kb-bigram` restores diacritics from unigram and bigram counts of the index's own chunks (Viterbi, no model, under 1 ms). It only knows words the KB contains.
- `center` changes the chunk vectors only (the query is not moved) and needs no parallel text. `alpha` scales the offset.
- With `split` or `fuse`, `cc` fusion needs one weight per ranking; the run stops with the count when they differ.

- Pin `revision` for every model. The result file records the revision actually loaded either way.
- Prompts for known embedders are in `data/pipeline/models.py` (`EMBEDDERS`). A wrong prompt does not fail, it lowers the scores; the harness warns when a model ships a query prompt that differs from the config.
- The reranker scores, for each of the top-N sections, the chunks that won each retriever, and the section keeps its best chunk score. Sections below N keep the fused order.
- Models load in the dtype of their config (the transformers 5 default): the Qwen3 embedder and reranker run in bfloat16, so their scores tie more often; ties keep the fused order.
- `Alibaba-NLP/gte-multilingual-base` needs `trust_remote_code`, which runs code downloaded from the Hub. Decide as a team before running it.

## What a run writes

`eval/results/<experiment>/`:

| File | Content |
|---|---|
| `runs/<split>/<tag>-<index_version>.run` | TREC run, top 100 per query. Feeds `pipeline pool --runs` |
| `<tag>.<split>.json` | config and its hash, index version and hashes, model revisions, truncated passages, queries and qrels SHA-256, git commit and dirty flag, environment (Python, torch, libraries, device), latency, metrics overall and per stratum, per-query metrics |
| `summary.csv` | one row per system |
| `compare-<baseline>-<metric>-<split>[-by-<stratum>].md` | the comparison table |

Commit result folders: they hold IDs, scores and metrics, never KB text. Rerun before committing if `git.dirty` is true, so the commit in the file is the code that produced it. A dirty result already cited by a card can instead be checked with `pipeline check --verify <result.json>...`: it reruns the recorded config from the commit on a clean tree, from the caches only, and lists the result in `results/verified.tsv` with the sha256 of its run file when the rerun ranks the same; `pipeline check` accepts such a dirty result while its run file keeps that hash.

The `test` split needs `--final`, and its result files are never overwritten (evaluation-plan.md section 1).

## Metrics and statistics

- Per query, trec_eval conventions, checked against `pytrec_eval`: nDCG@10 (graded, primary), recall@10, strict recall@10 (grade 2), MRR@10, P@5, judged@10, recall@20/50/100 and MAP@100.
- `xl_recall@10` and `xl_recall@50`: recall over the relevant sections written in another language than the query (None, and left out of the mean, for a query without one). They show cross-language retrieval apart from the same-language sections that dominate nDCG@10. The same pooling caveat applies. Pools are depth 10, so the deep metrics count only judged sections: read them as bounds, useful to compare first stages before a reranker.
- A query without any relevant section is left out of the means (`n` in the tables). Report `judged@10`. Below 0.9, pool the system (`pipeline pool --runs`) and judge the new pairs before trusting its score.
- Strata: `query_type`, `language` (`vi+` with diacritics, `vi-` without, `en`), `category`. Strata are descriptive: no tests per stratum.
- `compare`: two-sided paired randomization test (10,000 sign flips, seed 0), Holm across the systems in the table, 95% bootstrap CI of the mean difference, win/tie/loss, and MDE = 2.8 · SD(Δ) / √n, the smallest true difference the test finds 80% of the time at α = 0.05.

**Decision rule** for choosing a configuration on dev (proposal, to confirm with the evaluation plan):

1. Fix the baseline, the candidates and the metric before running, in the experiment card below.
2. A candidate replaces the baseline when the Holm-adjusted p < 0.05 and the CI excludes 0.
3. Otherwise keep the simpler or cheaper option, and report the difference as "not significant", with the MDE. With 50 dev queries the MDE measured in E0 is 0.09–0.10 nDCG@10 (`eval/results/e0-noise`).
4. A candidate that breaks the latency budget (retrieval ≤ 2 s p95 on a laptop CPU, NFR-06) is not adopted, whatever its score.
5. Dev numbers choose configurations. Only the single test run is reported as a result.

## Reports from run files

```bash
uv run python -m pipeline errors --experiment k3-small-reranker --stages hybrid-e5-small k3-minilm-n50 --depth 50
uv run python -m pipeline gate --experiment k3-small-reranker --system k3-minilm-n50 -k 5 --variants nodiac
```

- `errors` writes `errors-<last stage>[.variant]-<split>.md`: for each query, the rank of its first grade-2 section after each stage, and an outcome (`ok` rank ≤ 3, `low` ≤ 10, `ranked low` when the first stage had it within `--depth` and the last stage left it below 10, `too deep`, `not retrieved`, `no answer in the KB` when no section has grade 2). It needs no model: it reads the run files and the qrels.
- `gate` writes `gate-<system>-top<k>-<split>[+variant].md`: how well the top score of a run separates the queries with a grade-2 section in the top k from the others (AUROC with a bootstrap CI over queries), and what answering only above a score threshold would give (coverage, share of answered queries with a grade-2 section in the top k). Scores of different systems are not comparable; pick the threshold per system.

## Answers from a frozen run (`pipeline generate`)

```bash
uv run python -m pipeline generate --experiment g1-answers --system hybrid-e5-small --version kb-2026-12-10-53593f \
    --model <llm id> --prompt vi -k 5        # --prompt vi | en; -k 0 = LLM only
```

The context is the top k sections of a run file the experiment folder already holds, so generation settings are compared on identical retrieval. The command writes the counts that need no judging to `<system>.<model>.<prompt>-k<k>.gen.<split>.json` (abstentions, citations, the retrieval grade of the cited sections), and the answers with a judging sheet to `eval/cache/answers/<experiment>/` (git-ignored: answers repeat KB text). Groundedness and citation quality come from the members' judgments on that sheet. It needs `GROQ_API_KEY` (LLM client below).

## Posting results to Jira

Each experiment task in Jira has one subtask per candidate, and the system name sits in parentheses at the end of the subtask title: `R3 · BAAI/bge-m3 (dense-bge-m3)`, or a family with a wildcard, `R1 · Syllable analyzer (bm25-syllable*)`. Add `--jira <task>` to `compare`:

```bash
uv run python -m pipeline compare --experiment r3-embedders --baseline dense-e5-small --jira AMA-37
```

The whole table (and the per-stratum table with `--by`) goes as a comment on the task; each subtask gets the rows of the systems its title names, with a link to the result folder. Put your own `JIRA_EMAIL` and `JIRA_API_TOKEN` in `.env` (see `.env.example`). Commit the result folder first, so the link shows the files. Then write the conclusion as a comment yourself.

## Experiment card

Copy into `eval/results/<experiment>/README.md` and commit it before the first run.

```markdown
# <experiment> (matrix ID, RQ)
- Question:
- Baseline: <system file>      Candidates: <system files>
- Fixed: index version, split, variant, everything not under test
- Primary metric: nDCG@10. Secondary:
- Expected effect and why:
- Decision rule: Holm p < 0.05 and CI excludes 0, within the latency budget; else keep the simpler option
- Cost: downloads, compute, LLM calls
- Result (after the run): table from compare, decision, surprises
```

## Caches (`eval/cache/`, git-ignored)

| Cache | Key | Notes |
|---|---|---|
| `embeddings/<model>@<rev12>-<hash>/` | model revision, passage prefix, max length; one vector per passage text SHA-256 | query vectors are never cached: they are part of query latency |
| `rerank/<model>@<rev12>-<hash>.jsonl` | model revision, max length, templates; one score per (query, passage) | `--latency` bypasses it |
| `seq2seq/<model>@<rev12>-<hash>.jsonl` | model revision, max length, beams; one output per input text | chunk translations (C3) and restored queries (Q2); `--latency` bypasses it for queries |
| `llm/<sha[:2]>/<sha>.json` | SHA-256 of the whole request (model, messages, parameters) | `usage.jsonl` logs tokens, attempts and rate-limit headers of every live call |

A rerun from the caches gives identical runs. Vectors computed on another device (CUDA, MPS, CPU) differ in the last digits and can swap near ties, so share the cache folder with the team rather than recompute it.

## Latency

Default runs report latency with cached passage vectors and cached reranker scores (`latency_ms.mode: cached`): this is not a latency measurement. For a number to report, run with `--latency --device cpu`: three warm-up queries, then every query timed with the reranker cache off. Query encoding is always live.

First numbers on an Apple Silicon laptop (MPS), dev, cached mode, no warm-up: the bge-m3 hybrid ≈ 30 ms p50; bge-reranker-v2-m3 on the top 50 with no scores cached ≈ 3.0 s p50 and 3.8 s p95, over the 2 s budget. K1 therefore starts at the top 20.

## LLM client (`data/pipeline/llm.py`)

`LLM(model).chat(messages, **params)` calls an OpenAI-compatible endpoint (Groq by default), temperature 0, cached by request. HTTP 429 and 5xx are retried with Retry-After or exponential backoff (at most 60 s, 6 retries).

- Key: `GROQ_API_KEY` in the environment or in `.env` at the repository root (copy `.env.example`). The key is never written to the cache or the logs.
- Free-tier limits change. Read them from `eval/cache/llm/usage.jsonl` (`x-ratelimit-*` headers) after the first calls instead of trusting a number in a document.
- Token budget reference (KB `kb-2026-12-10-53593f`): chunks total 300,314 tokens with `cl100k_base` and 203,907 with `o200k_base`; the whole KB as sections is 192,330 `o200k` tokens, more than a 131k context.
- LLMs may draft queries, translations and rewrites. Relevance labels: the dev qrels come from Claude's labels (evaluation plan 4.4); test labels and every other benchmark label come from members only.

## Running on Colab or another machine

The index and caches are git-ignored. Share `data/indexes/kb-2026-12-10-53593f/` (6 MB) and `eval/cache/` privately with the team (Drive, team members only; the index holds KB text). Then:

```bash
# Colab: Runtime > GPU; a fine-grained GitHub token with read access to this repo in Colab secrets (GH_TOKEN),
# exported in a cell first; mount Drive with `from google.colab import drive; drive.mount('/content/drive')`
git clone https://$GH_TOKEN@github.com/nguyen150406/ai-maintenance-assistant.git && cd ai-maintenance-assistant
pip install uv && cd data && uv sync --extra dense
cp -r /content/drive/MyDrive/ama/indexes/kb-2026-12-10-53593f indexes/
mkdir -p ../eval && cp -r /content/drive/MyDrive/ama/cache ../eval/cache
uv run --extra dense python -m pipeline eval --device cuda --version kb-2026-12-10-53593f --experiment <exp> --system ...
cp -r ../eval/cache /content/drive/MyDrive/ama/ && cp -r ../eval/results/<exp> /content/drive/MyDrive/ama/results/
```

Latency from Colab is not the laptop budget: measure it on a laptop with `--device cpu`. To load keys in a local shell: `set -a && . ../.env && set +a` (also sets `HF_TOKEN`).

## Systems and results so far

All experiments in one table, with the `current-best` history: [`EXPERIMENTS.md`](EXPERIMENTS.md).


- `eval/systems/`: baselines (`bm25-v1`, `bm25-syllable-fold`, `dense-e5-small`, `hybrid-e5-small`, matching the pooled runs), R3 embedders (`dense-bge-m3`, `dense-qwen3-0.6b`, `dense-e5-large-instruct`, `dense-gte-multilingual-base`), hybrids with bge-m3, and K1 rerankers on the top 20 (`-rerank20`: bge-reranker-v2-m3, `-vi`: AITeamVN/Vietnamese_Reranker, `-qwen3`: Qwen3-Reranker-0.6B).
- `eval/results/pool-extension-dev/`: the runs added to the dev pool (pooling, not an experiment).
- `eval/results/e0-noise/`: E0, the noise floor. With 50 dev queries the MDE is 0.09–0.10 nDCG@10; `eval/systems/current-best.yaml` = `hybrid-e5-small`.
- `eval/results/r1-analyzers/`: R1, BM25 analyzers. No analyzer beats `bm25-v1` on dev nDCG@10; accent folding gains +0.21 on the `nodiac` variant and +0.13 recall@100.
- `eval/results/r2-bm25/`: R2, BM25 k1 and b with 5-fold cross-validation (`pipeline cv`). `syllable+fold` alone gains +0.025 with k1 0.9, b 0.4, a borderline pass that depends on the fold seed; inside the hybrid it changes nothing, so `current-best` keeps the defaults.
- Round 2 (L1, C3, Q2, K3, K4, G5, error analysis, G1). All on qrels `c193d09b` (4,502 pairs), where `hybrid-e5-small` is 0.438 and the bge-reranker reference `hybrid-e5-small-k2-n50-l256` is 0.590. System files: `l1-*`, `c3-*`, `q2-*`, `k3-*`, `k4-*`. The cards proposed; on 2026-12-18 the team set the latency budget on the M4 class of laptop, and `current-best` became `k3-minilm-n50-bigram` (0.551, p95 0.82–0.91 s on the M4).
  - `eval/results/error-analysis/`: where the answer is lost, per dev query. Under bge-reranker 37 of 50 queries have a grade-2 section in the top 3; the 13 others are unaccented queries the reranker misranks (6), English queries whose answers are Vietnamese (3), KB gaps (2), one ambiguous query and one reranker error.
  - `eval/results/l1-language-balance/`: L1, the dense retriever's language bias. bge-m3 and Qwen3 raise cross-language recall@50 from 0.07 to 0.24–0.26 (significant); nDCG@10 does not change significantly, with or without the reference reranker. The gain is in the 8 English queries.
  - `eval/results/c3-translated-field/`: C3, a Vietnamese translation of the English chunks for BM25. Cross-language recall@50 doubles (0.07 → 0.14, p 0.011); nDCG@10 −0.009 alone and +0.034 through the reference reranker (p 0.060).
  - `eval/results/q2-diacritics/`: Q2, accent restoration of the query. No first stage passes on dev. Through bge-reranker, `q2-bigram-fuse-rr50` gains +0.077 (Holm p 0.017) and +0.173 on `nodiac`: a reranker needs the restorer in front. `kb-bigram` (counts from the KB, no model) does as well as ViT5 at under 1 ms.
  - `eval/results/k3-small-reranker/`: K3, mMiniLM-L12 as the reranker. Alone it does not pass (+0.052 at top 50). With the `kb-bigram` restorer, `k3-minilm-n50-bigram` gains +0.113 (Holm p 0.0005) at 0.8–0.9 s p95 on an Apple M4 CPU; about 4.4 s is estimated on the Ryzen laptop of K1 and K2, which has to be measured.
  - `eval/results/k4-combined/`: K4. Top 20 (`k4-minilm-n20-bigram`) gains +0.075 at 0.39 s p95 on the M4 and is 0.038 below top 50 (CI excludes 0). bge-m3 or the translated field under the small reranker add +0.020 and +0.005, not significant.
  - `eval/results/g5-score-signal/`: G5 groundwork, the top score as a signal that retrieval failed. AUROC 0.53 for the RRF score, 0.81 for the bge-reranker score, 0.66 for the mMiniLM score with the restorer in front. No threshold is chosen.
  - `eval/results/g1-answers/`: G1, answer generation with Claude Haiku 5.5 on the `current-best` top k: prompt `vi`/`en` × k 3/5/8 and LLM-only, 7 × 50 answers (2026-12-18). Counts only: 11–15 abstentions per setting, 4–7 of them with a grade-2 section in context; the members' judgments are pending.
- `eval/results/t1-query-translation/`: T1 (2026-12-18, qrels `9e90df70`, 4,647 pairs), the query also searched in the other language. English-only translation +0.022 (Holm p 0.81; +0.144 on the 8 English queries), all queries −0.021: `current-best` stays.
- `eval/results/k5-cascade/`: K5 (2026-12-18, qrels `125bc303`, 4,672 pairs), bge-reranker-v2-m3 on mMiniLM's top N. All three pass on dev (Holm p 0.0003); top 20: 0.643 (+0.092), p95 1.58 s on the M4 GPU, 3.42 s on its CPU. The team set the budget on the M4 GPU: `current-best` = `k5-cascade-bge-n20`. O1 (oracle context for G1) is in the G1 card: with perfect context Haiku still abstains on 8 of 50, 7 of them with a grade-2 section in front of it.
- `eval/results/c1-chunking/`: C1/C2 (2026-12-18, qrels `259ea690`, 4,888 pairs), `current-best` on six eval-only index variants with the same sections. No chunking or prefix gains significantly (best: device-name line +0.013, Holm p 0.67); without the heading path −0.157. The chunking stays.
- `eval/results/q1-slots/`: Q1/S1 (2026-12-18, qrels `259ea690`). Filters from rules (device words, brand, model, code) +0.048 (Holm p 0.012), identical to the gold slots on dev: `current-best` = `q1-rules` (0.681). Official sources only −0.340.
- `eval/results/g1-latency/`: Haiku 5.5 answers timed live, one setting at a time: thinking adaptive p95 7.7 s, thinking off 4.9 s with 4 answers given on irrelevant context (0 with thinking). G5 sufficient-context judge in the G1 card: it refuses 0–1 sufficient contexts where the answer prompt refuses 4–7.
- `eval/results/k6-llm-rerank/`: K6 (2026-12-18, qrels `d92a3874`, 5,001 pairs), Claude Haiku 5.5 as a listwise reranker. Haiku in place of bge on the top 20: 0.774 (+0.093, Holm p 0.0004), but p95 4.66 s; thinking off 0.725 (+0.044), p95 3.14 s. No candidate meets the 2 s budget; the team chose quality: `current-best` = `k6-haiku-n20` (retrieval p95 about 4.7 s). Dev labels are also Claude's (circularity caveat in the card). Live timing in `k6-llm-rerank-latency/`.
