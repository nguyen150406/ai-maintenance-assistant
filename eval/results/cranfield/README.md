# cranfield (AMA-170): the project's retrievers on the Cranfield collection

**Why:** the course requires MAP, P, R and F1 on Cranfield, next to the evaluation on our own corpus. Cranfield also
gives the comparisons of term choices and ranking models a second, English collection with human relevance
judgements: no Claude labels and no pooling from our own runs.

## Setup

- **Collection:** Cranfield 1400 (`http://ir.dcs.gla.ac.uk/resources/test_collections/cran/`, sha256 `8c48a841…`).
  - 1,400 aeronautics abstracts and 225 queries.
  - 1,612 relevant pairs: Cleverdon's codes 1–4.
  - Every query has at least one relevant document.
  - The qrels number the queries 1..225 in file order, not by their `.I` labels.
  - A document is its `.W` field (title and abstract). 2 documents are empty.
- **Source documents are left out.**
  - Each question was written from one paper, its *source document*. The 1966 report (Cleverdon, Mills & Keen, vol. 1, [p. 33](https://www-nlpir.nist.gov/projects/irlib/pubs/cranv1p1/cranv1p1_text/03_033.txt)) says: "The 'source' document for each question is removed from the collection when that question is being tested".
  - We take the one `-1` line per query as that document. The qrels do not say so; this is our inference:
    - every query has exactly one, always the last line;
    - 78 of the 224 neighbouring query pairs share the same one (128 distinct documents), as questions from one paper would;
    - it is often on the exact topic of the question. BM25 `+stop+stem` ranks it first for 93 of the 225 queries. Query 13, on the "mechanism of the transonic aileron buzz", has "a theory of transonic aileron buzz".
  - The document is taken out of each query's ranking before the cut at 100 and before the fusion. It stays in the collection statistics (idf, average length): one document in 1,400.
  - `ir_datasets` documents `-1` as "no interest", so other work may count these documents as wrong answers. The first version of this card did. Those numbers are kept below and in `results.json` under `source_kept`.
- **Term choices:**
  - `words`: the project's `syllable` analyzer. On English it gives lower-case `\w+` words, with technical tokens kept whole.
  - `+stop`: scikit-learn's 318 English stopwords removed.
  - `+stem`: Snowball English (Porter 2) stemmer, PyStemmer.
- **Ranking models:**
  - TF-IDF cosine (scikit-learn: sublinear tf, smoothed idf, l2-normalised vectors).
  - BM25 (bm25s, Lucene variant, k1 1.5, b 0.75, the project's defaults; nothing tuned on Cranfield).
  - Dense `multilingual-e5-small`, the KB's model and revision, exact search.
  - Hybrid: RRF k 60 of the best BM25 and e5.
- **Retrieved list:** the top 100 of each query.
  - MAP@100 is AP over that list; P/R/F1@100 are set precision, recall and F1 of the whole list; P/R/F1@10 are over its first 10.
  - nDCG@10 uses gain 5 − code: the readme shipped with the qrels says 1 is a complete answer and 4 minimum interest. `ir_datasets` documents the codes the other way round, which would change nDCG only. Every other measure counts codes 1–4 alike.
  - The 11-point curve is interpolated precision at recall 0.0…1.0 over the top 100.
- **Tests:** paired randomization test on per-query AP (10,000 permutations), bootstrap 95% CI, Holm within each table. n = 225.
- **Cost:** no LLM call. Seconds on a laptop; e5 encodes the abstracts once.
- **Command:** `cd data && uv run python -m pipeline.cranfield fetch && uv run python -m pipeline.cranfield run`.
  - Outputs: `results.json`, `per_query.json`, `summary.md`, `runs/*.run`.
  - Commit 1d22c12, clean tree.

## Results

| System | MAP@100 | P@10 | R@10 | F1@10 | P@100 | R@100 | F1@100 | nDCG@10 | MRR@10 |
|---|---|---|---|---|---|---|---|---|---|
| `tfidf-words` | 0.3096 | 0.2213 | 0.3690 | 0.2499 | 0.0476 | 0.7006 | 0.0867 | 0.3724 | 0.5859 |
| `bm25-words` | 0.3144 | 0.2253 | 0.3771 | 0.2552 | 0.0474 | 0.7012 | 0.0864 | 0.3823 | 0.6089 |
| `tfidf-words+stop` | 0.3176 | 0.2244 | 0.3701 | 0.2521 | 0.0493 | 0.7169 | 0.0896 | 0.3777 | 0.5965 |
| `bm25-words+stop` | 0.3285 | 0.2351 | 0.3929 | 0.2658 | 0.0486 | 0.7135 | 0.0885 | 0.3973 | 0.6310 |
| `tfidf-words+stop+stem` | 0.3476 | 0.2418 | 0.4094 | 0.2734 | 0.0510 | 0.7531 | 0.0928 | 0.4097 | 0.6353 |
| `bm25-words+stop+stem` | 0.3555 | 0.2458 | 0.4121 | 0.2772 | 0.0505 | 0.7490 | 0.0919 | 0.4204 | 0.6634 |
| `dense-e5-small` | 0.3198 | 0.2378 | 0.3929 | 0.2662 | 0.0488 | 0.7246 | 0.0888 | 0.3953 | 0.6278 |
| `hybrid-bm25-words+stop+stem+e5` | **0.3694** | **0.2613** | **0.4296** | **0.2926** | **0.0516** | **0.7664** | **0.0939** | **0.4401** | **0.6795** |

Paired tests on AP (Holm within each block):

| Comparison | Δ MAP | 95% CI | p (Holm) | W/T/L |
|---|---|---|---|---|
| BM25 vs TF-IDF, `words` | +0.0048 | [−0.009, +0.018] | 0.49 | 112/19/94 |
| BM25 vs TF-IDF, `+stop` | +0.0109 | [−0.002, +0.023] | 0.24 | 121/20/84 |
| BM25 vs TF-IDF, `+stop+stem` | +0.0079 | [−0.005, +0.021] | 0.46 | 115/16/94 |
| BM25: `+stop` vs `words` | **+0.0140** | [+0.006, +0.023] | **0.0014** | 140/26/59 |
| BM25: `+stop+stem` vs `words` | **+0.0411** | [+0.025, +0.058] | **0.0002** | 145/18/62 |
| TF-IDF: `+stop` vs `words` | **+0.0080** | [+0.002, +0.015] | **0.0097** | 121/28/76 |
| TF-IDF: `+stop+stem` vs `words` | **+0.0380** | [+0.024, +0.053] | **0.0002** | 135/15/75 |
| e5 vs BM25 `+stop+stem` | **−0.0357** | [−0.059, −0.013] | **0.007** | 96/11/118 |
| hybrid vs BM25 `+stop+stem` | +0.0139 | [−0.001, +0.028] | 0.065 | 137/18/70 |

The 11-point curve is in `summary.md`. At recall 0.0, BM25 `+stop+stem` reaches 0.683 and the hybrid 0.704. At recall 1.0 they reach 0.122 and 0.116.

### Source document kept and counted as not relevant

The numbers this card reported first, for comparison with work that uses this reading:

| System | MAP@100 | P@10 | R@10 | F1@10 | nDCG@10 | MRR@10 |
|---|---|---|---|---|---|---|
| `tfidf-words` | 0.2641 | 0.2147 | 0.3583 | 0.2422 | 0.3307 | 0.4943 |
| `bm25-words` | 0.2635 | 0.2182 | 0.3682 | 0.2476 | 0.3338 | 0.4870 |
| `tfidf-words+stop+stem` | 0.2962 | 0.2364 | 0.3983 | 0.2677 | 0.3625 | 0.5248 |
| `bm25-words+stop+stem` | 0.3019 | 0.2382 | 0.3994 | 0.2693 | 0.3693 | 0.5388 |
| `dense-e5-small` | 0.2771 | 0.2329 | 0.3844 | 0.2606 | 0.3536 | 0.5169 |
| `hybrid-bm25-words+stop+stem+e5` | 0.3148 | 0.2516 | 0.4170 | 0.2825 | 0.3867 | 0.5434 |

- Removing the source documents adds 0.04–0.06 MAP to every system. The conclusions on terms, on BM25 against TF-IDF, and on e5 are the same under both readings.
- One conclusion changes: the hybrid's gain over BM25 is significant here (+0.013, Holm 0.036) and not in the main table (+0.014, Holm 0.065).

## Reading

- **Term choice matters more than the model on Cranfield.**
  - Stopwords and then stemming raise MAP by +0.041 under BM25 and +0.038 under TF-IDF, both significant.
  - English has inflection ("wings", "heated"), which stemming merges. Vietnamese has none: on our corpus the matching question was syllables vs words, accent folding and stopwords (R1).
- **BM25 and TF-IDF are level on Cranfield.** No difference is significant, at any term choice.
  - On our corpus BM25 beats TF-IDF (`syllable+fold`, card `course-metrics`): +0.041 MAP@100 (p 0.0002) and +0.057 nDCG@10 (p 0.0004). That gain is on Vietnamese queries (nDCG@10 +0.061 `vi+`, +0.082 `vi-`). On the 8 English dev queries the two are even (+0.001), as on Cranfield.
  - Document lengths do not explain it: they spread alike in both collections. Cranfield is 161 words on average (5–95%: 54–325, CV 0.54); KB chunks are 113 syllables (44–220, CV 0.49).
  - A plausible reading, not tested here: Vietnamese syllable terms repeat inside a chunk ("máy", "giặt" 9 times each in one guide chunk), and `+fold` doubles them. BM25's saturating tf keeps those repeats from dominating, while TF-IDF's log tf with cosine does not.
- **The multilingual e5-small is below BM25 on Cranfield** (−0.036 MAP).
  - The vocabulary is narrow and technical, and queries and abstracts share it; a small general-domain embedder adds little there.
  - Fused with BM25 by RRF it has the highest mean on every measure, because the two retrievers fail on different queries (e5 better on 96, BM25 on 118). The gain over BM25 alone (+0.014 MAP) is not significant (Holm 0.065).
- **P@100 is low (~0.05) by construction:** a query has 7.2 relevant documents on average, so a list of 100 is at most ~7% relevant. F1@100 is bounded by it. P/R/F1@10 are the more telling cut.
- **P@10 cannot reach 1 either:** 108 of the 225 queries have at most 5 relevant documents. A perfect ranking would score P@10 0.605 and F1@10 0.672. The hybrid puts at least one relevant document in the top 10 for 203 of 225 queries.
- **Scale with other work:** these numbers are not comparable to published Cranfield runs that use other qrels conventions, retrieved depths or tuned parameters. They compare the systems here with each other.
