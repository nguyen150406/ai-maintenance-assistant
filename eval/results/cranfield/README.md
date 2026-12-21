# cranfield (AMA-170): the project's retrievers on the Cranfield collection

**Why:** the course requires MAP, P, R and F1 on Cranfield, next to the evaluation on our own corpus. Cranfield also
gives the comparisons of term choices and ranking models a second, English collection with human relevance
judgements: no Claude labels and no pooling from our own runs.

## Setup

- **Collection:** Cranfield 1400 (`http://ir.dcs.gla.ac.uk/resources/test_collections/cran/`, sha256 `8c48a841…`).
  - 1,400 aeronautics abstracts and 225 queries.
  - 1,612 relevant pairs: Cleverdon's codes 1–4. The one `-1` line per query is not a judgement and is dropped.
  - Every query has at least one relevant document.
  - The qrels number the queries 1..225 in file order, not by their `.I` labels.
  - A document is its `.W` field (title and abstract). 2 documents are empty.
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
  - nDCG@10 uses gain 5 − code. Every other measure counts codes 1–4 alike.
  - The 11-point curve is interpolated precision at recall 0.0…1.0 over the top 100.
- **Tests:** paired randomization test on per-query AP (10,000 permutations), bootstrap 95% CI, Holm within each table. n = 225.
- **Cost:** no LLM call. Seconds on a laptop; e5 encodes the abstracts once.
- **Command:** `cd data && uv run python -m pipeline.cranfield fetch && uv run python -m pipeline.cranfield run`.
  - Outputs: `results.json`, `per_query.json`, `summary.md`, `runs/*.run`.
  - Commit 602261e, clean tree.

## Results

| System | MAP@100 | P@10 | R@10 | F1@10 | P@100 | R@100 | F1@100 | nDCG@10 | MRR@10 |
|---|---|---|---|---|---|---|---|---|---|
| `tfidf-words` | 0.2641 | 0.2147 | 0.3583 | 0.2422 | 0.0476 | 0.6998 | 0.0865 | 0.3307 | 0.4943 |
| `bm25-words` | 0.2635 | 0.2182 | 0.3682 | 0.2476 | 0.0473 | 0.7000 | 0.0862 | 0.3338 | 0.4870 |
| `tfidf-words+stop` | 0.2704 | 0.2209 | 0.3657 | 0.2487 | 0.0492 | 0.7163 | 0.0894 | 0.3353 | 0.4949 |
| `bm25-words+stop` | 0.2776 | 0.2280 | 0.3846 | 0.2585 | 0.0484 | 0.7120 | 0.0882 | 0.3485 | 0.5108 |
| `tfidf-words+stop+stem` | 0.2962 | 0.2364 | 0.3983 | 0.2677 | 0.0509 | 0.7511 | 0.0925 | 0.3625 | 0.5248 |
| `bm25-words+stop+stem` | 0.3019 | 0.2382 | 0.3994 | 0.2693 | 0.0504 | 0.7489 | 0.0918 | 0.3693 | 0.5388 |
| `dense-e5-small` | 0.2771 | 0.2329 | 0.3844 | 0.2606 | 0.0487 | 0.7233 | 0.0886 | 0.3536 | 0.5169 |
| `hybrid-bm25-words+stop+stem+e5` | **0.3148** | **0.2516** | **0.4170** | **0.2825** | **0.0515** | **0.7647** | **0.0936** | **0.3867** | **0.5434** |

Paired tests on AP (Holm within each block):

| Comparison | Δ MAP | 95% CI | p (Holm) | W/T/L |
|---|---|---|---|---|
| BM25 vs TF-IDF, `words` | −0.0007 | [−0.014, +0.012] | 0.92 | 113/17/95 |
| BM25 vs TF-IDF, `+stop` | +0.0072 | [−0.004, +0.018] | 0.63 | 119/20/86 |
| BM25 vs TF-IDF, `+stop+stem` | +0.0058 | [−0.007, +0.018] | 0.73 | 110/12/103 |
| BM25: `+stop` vs `words` | **+0.0141** | [+0.007, +0.022] | **0.0002** | 141/25/59 |
| BM25: `+stop+stem` vs `words` | **+0.0385** | [+0.024, +0.054] | **0.0002** | 141/15/69 |
| TF-IDF: `+stop` vs `words` | **+0.0062** | [+0.001, +0.013] | **0.025** | 123/28/74 |
| TF-IDF: `+stop+stem` vs `words` | **+0.0320** | [+0.020, +0.045] | **0.0002** | 132/15/78 |
| e5 vs BM25 `+stop+stem` | **−0.0248** | [−0.045, −0.004] | **0.036** | 100/7/118 |
| hybrid vs BM25 `+stop+stem` | **+0.0129** | [+0.001, +0.025] | **0.036** | 136/14/75 |

The 11-point curve is in `summary.md`. At recall 0.0, BM25 `+stop+stem` reaches 0.585 and the hybrid 0.599. At recall 1.0 they reach 0.103 and 0.100.

## Reading

- **Term choice matters more than the model on Cranfield.**
  - Stopwords and then stemming raise MAP by +0.039 under BM25 and +0.032 under TF-IDF, both significant.
  - English has inflection ("wings", "heated"), which stemming merges. Vietnamese has none: on our corpus the matching question was syllables vs words, accent folding and stopwords (R1).
- **BM25 and TF-IDF are level on Cranfield.** No difference is significant, at any term choice.
  - On our corpus BM25 beats TF-IDF (`syllable+fold`, card `course-metrics`): +0.041 MAP@100 (p 0.0002) and +0.057 nDCG@10 (p 0.0004). That gain is on Vietnamese queries (nDCG@10 +0.061 `vi+`, +0.082 `vi-`). On the 8 English dev queries the two are even (+0.001), as on Cranfield.
  - Document lengths do not explain it: they spread alike in both collections. Cranfield is 161 words on average (5–95%: 54–325, CV 0.54); KB chunks are 113 syllables (44–220, CV 0.49).
  - A plausible reading, not tested here: Vietnamese syllable terms repeat inside a chunk ("máy", "giặt" 9 times each in one guide chunk), and `+fold` doubles them. BM25's saturating tf keeps those repeats from dominating, while TF-IDF's log tf with cosine does not.
- **The multilingual e5-small is below BM25 on Cranfield** (−0.025 MAP).
  - The vocabulary is narrow and technical, and queries and abstracts share it; a small general-domain embedder adds little there.
  - Fused with BM25 by RRF it still adds +0.013, significant: the two retrievers fail on different queries (e5 better on 100, BM25 on 118).
- **P@100 is low (~0.05) by construction:** a query has 7.2 relevant documents on average, so a list of 100 is at most ~7% relevant. F1@100 is bounded by it. P/R/F1@10 are the more telling cut.
- **Scale with other work:** these numbers are not comparable to published Cranfield runs that use other qrels conventions, retrieved depths or tuned parameters. They compare the systems here with each other.
