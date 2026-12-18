# error-analysis (where the retrieval pipeline loses the answer)

- Question: for each dev query, at which stage is the first grade-2 section lost: not in the KB, not retrieved, retrieved too deep for a reranker, or ranked low by the reranker?
- Method: `pipeline errors` over the run files of two stages, the first stage (`hybrid-e5-small`) and a reranked run. It reads run files and qrels only. Outcomes: `ok` (first grade-2 section at rank ≤ 3), `low` (≤ 10), `ranked low` (the first stage had it in the top 50, the last stage left it below 10), `too deep` (first stage rank 51–100), `not retrieved`, `no answer in the KB` (no grade-2 section in the qrels).
- Stages: `hybrid-e5-small` → `hybrid-e5-small-k2-n50-l256` (the best reranker measured), on dev and on the `nodiac` variant. The same report for the candidates of L1, C3, Q2 and K3 is written in their folders when it explains a result.
- Then each query that is not `ok` gets one cause, assigned by reading its row, its top sections and its relevant sections: KB gap, cross-language (the grade-2 section is in the other language), unaccented query, vocabulary mismatch, wrong brand or device ranked first, or reranker error. The causes are Claude's reading, like the dev labels; they are for choosing the next experiment, not a measured result.
- Limits: the qrels come from depth-10 pools, so "not retrieved" means no judged grade-2 section within the top 100, and a relevant section nobody pooled is invisible. The generation stage is not covered: it needs LLM answers and human labels.
- Cost: none beyond two cached runs.
- Result (after the run): below.

## Result (dev, 50 queries, harness commit 9ab20cd, not dirty, qrels c193d09b)

Reports: `errors-hybrid-e5-small-k2-n50-l256-dev.md` and `….nodiac-dev.md` here; the same report for the restored systems in `q2-diacritics/` and `k4-combined/`, and for mMiniLM alone in `k3-small-reranker/`.

Outcome of the 50 dev queries, by last stage (first stage `hybrid-e5-small`, or `q2-bigram-fuse` where the restorer is in front):

| Outcome | bge-reranker (`…-k2-n50-l256`) | bge-reranker + restorer (`q2-bigram-fuse-rr50`) | mMiniLM (`k3-minilm-n50`) | mMiniLM + restorer (`k3-minilm-n50-bigram`) |
|---|---|---|---|---|
| ok (rank ≤ 3) | 37 | 43 | 34 | 38 |
| low (rank 4–10) | 5 | 2 | 7 | 5 |
| ranked low | 3 | 0 | 4 | 2 |
| too deep | 2 | 2 | 2 | 2 |
| not retrieved | 1 | 1 | 1 | 1 |
| no answer in the KB | 2 | 2 | 2 | 2 |

By language, for bge-reranker without the restorer: `en` 4 ok of 8, `vi+` 26 of 29, `vi-` 7 of 13. With the restorer `vi-` is 13 of 13.

On the `nodiac` variant (29 queries): bge-reranker 17 ok, 8 low, 3 ranked low, 1 without an answer; with the restorer 25 ok, 1 low, 2 ranked low; mMiniLM with the restorer 18 ok, 8 low, 2 ranked low.

**Causes of the 13 queries that are not `ok` under bge-reranker** (Claude's reading of each row, its top sections and its relevant sections):

| Cause | Queries | n | What happens | What the round's experiments say |
|---|---|---|---|---|
| Unaccented query, misranked by the reranker | `q-dev-011`, `028`, `033`, `040`, `045`, `049` | 6 | The first stage has a grade-2 section in the top 20 (rank 1 for `011` and `049`); the reranker reads the unaccented wording and puts accented sections of other topics above it. | Fixed by the restorer under bge-reranker: all six become `ok` (Q2). Under mMiniLM `040` and `045` remain. |
| Cross-language | `q-dev-008`, `013`, `031` | 3 | English queries whose grade-2 sections are all Vietnamese. e5-small ranks them at 68, 58 and beyond 100. | Asked in Vietnamese (`xl` variant) the same three queries have a grade-2 section at rank 1 or 2. bge-m3, Qwen3, centering and the translated field bring `008` and `013` into reach (L1, C3, K4); only Qwen3 has `031` in its top 50 (rank 42). |
| KB gap | `q-dev-022`, `047` | 2 | No grade-2 section exists: a washer that smells after the wash; an air conditioner that clanks at night. The KB has only general sections (grade 1). | No retrieval change can fix it. These are the cases an abstention gate must catch (G5). |
| Ambiguous query | `q-dev-018` | 1 | "máy giặt cứ dừng giữa chừng, không biết bị gì": the answer depends on facts the query does not give (it stops at the spin step with the load on one side). The grade-2 sections are about unbalanced loads; the first is at rank 10. | A clarifying question (slot filling), not retrieval. |
| Reranker prefers near misses | `q-dev-036` | 1 | "tv lg đang xem tự nhiên mất tiếng, hình vẫn bình thường": sections of the right page that only list causes (grade 1), and LG sections on the opposite fault (picture lost, sound stays), rank above the sections with the fix. | Not addressed by any experiment of this round. |

**What this says about the pipeline.**
- **After the restorer, retrieval ranking is no longer the main loss under bge-reranker.** 43 of 50 queries are `ok`. Of the 7 left, 3 are cross-language, 2 are KB gaps, 1 needs a clarifying question and 1 is a reranker error.
- **The small reranker is the weaker link in the budget setting:** 38 `ok` with the restorer. Its extra failures are ranking errors on queries where bge-reranker succeeds (`q-dev-019`, `020`, `040`, `043`, `045`).
- **Cross-language is an English-query problem on dev.** The 3 failures are 3 of the 8 English queries. For Vietnamese queries a Vietnamese grade-2 section nearly always exists, so the missing English sections do not show in this outcome table (they show in `xl_recall`).
- **One of the three is also an ingestion gap.** The page "Cập nhật phần mềm Smart TV Samsung" (`src:samsung-vn-tv-update`) is in the KB as one section of 214 characters, its introduction. The update steps were not ingested, so `q-dev-013` has to be answered from sections of other pages.
- **On `nodiac`, two failures come from the restorer itself:** `q-dev-025` (the error code `dE` restored as "để") and `q-dev-018` ("cứ dừng giữa chừng" restored as "cụ dụng giữa chúng"). See Q2.

**Options for later (each needs its own card):**
- translate English queries into Vietnamese and fuse, since the `xl` variant finds all three cross-language answers;
- re-ingest the Samsung software-update page with its steps;
- KB content for the two gaps, if they are in scope.

**Limits.** The causes are one reading, by Claude, of 13 queries. The generation stage is not covered.

## Addendum 2026-12-19: current-best (`k6-haiku-n20`), dev and `nodiac` (qrels d92a3874)

- Stages: `g5-minilm-stage` (current-best without its Haiku stage; see `g5-score-signal`) → `k6-haiku-n20`, depth 20 (Haiku reads the top 20). Runs re-scored into this folder from the caches (no API call). Reports: `errors-k6-haiku-n20-dev.md`, `errors-k6-haiku-n20.nodiac-dev.md`.

| Outcome | dev (50) | `nodiac` (29) |
|---|---|---|
| ok (rank ≤ 3) | 45 | 26 |
| low (rank 4–10) | 2 (`q-dev-018`, `020`) | 2 (`q-dev-018`, `020`) |
| not retrieved | 1 (`q-dev-031`) | 0 |
| no answer in the KB | 2 (`q-dev-022`, `047`) | 1 (`q-dev-022`) |

**Causes of the 5 queries that are not `ok`** (Claude's reading, as above):
- **Ambiguous query, 2:** `q-dev-018` ("máy giặt cứ dừng giữa chừng") and `q-dev-020` ("nó không lên nguồn nữa", no device named). The answer depends on facts the user did not give. A reranker cannot fix this; a clarifying question (slots, multi-turn) can.
- **Cross-language, 1:** `q-dev-031` ("my fridge door gives me a small electric shock"): its only grade-2 section is Vietnamese and is not in the top 100. Safety-relevant, so it matters more than one query in 50.
- **KB gap, 2:** `q-dev-022`, `q-dev-047`: no grade-2 section exists.
- **Unaccented queries are no longer a cause.** On `nodiac` the only queries not `ok` are the same ones as with accents; the two restorer failures of the earlier analysis (`q-dev-025`, `q-dev-018`) are `ok` and `low` now.

**What this says about the next retrieval work:** on dev there is little left for rerankers. 45 of 50 have an answer in the top 3, and the 5 others need a clarifying question, a KB section, or cross-language retrieval for one query. With 5 failures dev cannot rank further retrieval changes; the test set is the next measurement.
