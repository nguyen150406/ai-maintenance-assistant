# error-analysis (where the retrieval pipeline loses the answer)

- Question: for each dev query, at which stage is the first grade-2 section lost: not in the KB, not retrieved, retrieved too deep for a reranker, or ranked low by the reranker?
- Method: `pipeline errors` over the run files of two stages, the first stage (`hybrid-e5-small`) and a reranked run. It reads run files and qrels only. Outcomes: `ok` (first grade-2 section at rank ≤ 3), `low` (≤ 10), `ranked low` (the first stage had it in the top 50, the last stage left it below 10), `too deep` (first stage rank 51–100), `not retrieved`, `no answer in the KB` (no grade-2 section in the qrels).
- Stages: `hybrid-e5-small` → `hybrid-e5-small-k2-n50-l256` (the best reranker measured), on dev and on the `nodiac` variant. The same report for the candidates of L1, C3, Q2 and K3 is written in their folders when it explains a result.
- Then each query that is not `ok` gets one cause, assigned by reading its row, its top sections and its relevant sections: KB gap, cross-language (the grade-2 section is in the other language), unaccented query, vocabulary mismatch, wrong brand or device ranked first, or reranker error. The causes are Claude's reading, like the dev labels; they are for choosing the next experiment, not a measured result.
- Limits: the qrels come from depth-10 pools, so "not retrieved" means no judged grade-2 section within the top 100, and a relevant section nobody pooled is invisible. The generation stage is not covered: it needs LLM answers and human labels.
- Cost: none beyond two cached runs.
- Result (after the run): below.
