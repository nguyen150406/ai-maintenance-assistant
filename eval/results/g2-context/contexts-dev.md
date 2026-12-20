# g2-context: context variants against the baseline (dev)

50 queries, `k6-haiku-n20`, claude-haiku-5-5, prompt `vi`, k 5, effort low, thinking disabled. One run per setting, through the cache: a query whose context equals the baseline's replays the baseline's answer. The baseline answers equal those of `k6-llm-rerank/k6-haiku-n20.claude-haiku-5-5.vi-k5-low-nothink` for 50 of 50 queries.

| Context | Order | Prompt tokens mean | p95 | Input vs baseline | Abstains on | Contexts that differ | Answers that differ | Same queries | Jaccard of those, mean (min) | Answer chars mean | Grade-2 sections that lost chunks |
|---|---|---|---|---|---|---|---|---|---|---|---|
| full | best | 2,527 | 4,042 | +0.0% | 018, 020, 031 | 0 | 0 | yes | – | 1,166 | 0 |
| chunks | best | 2,237 | 3,103 | -11.5% | 018, 031 | 17 | 17 | yes | 0.43 (0.28) | 1,178 | 16 |
| chunks+neighbours | best | 2,498 | 3,967 | -1.1% | 018, 020, 031 | 10 | 10 | yes | 0.42 (0.12) | 1,179 | 7 |
| full | document | 2,527 | 4,042 | +0.0% | 018, 028, 031, 032, 047 | 34 | 34 | yes | 0.49 (0.28) | 1,194 | 0 |
| chunks+neighbours | document | 2,498 | 3,967 | -1.1% | 018, 020, 028, 031, 032, 047 | 38 | 38 | yes | 0.48 (0.12) | 1,193 | 7 |

Queries whose context differs from the baseline's (the rows of a sheet that are not a replay):

- chunks, best: 003, 005, 010, 013, 015, 017, 018, 019, 020, 022, 024, 040, 041, 043, 044, 046, 049
- chunks+neighbours, best: 003, 005, 010, 015, 017, 018, 020, 022, 024, 041
- full, document: 001, 002, 004, 005, 007, 009, 010, 014, 016, 017, 020, 021, 022, 024, 025, 026, 027, 028, 029, 030, 032, 033, 035, 036, 037, 038, 039, 042, 043, 045, 046, 047, 048, 050
- chunks+neighbours, document: 001, 002, 003, 004, 005, 007, 009, 010, 014, 015, 016, 017, 018, 020, 021, 022, 024, 025, 026, 027, 028, 029, 030, 032, 033, 035, 036, 037, 038, 039, 041, 042, 043, 045, 046, 047, 048, 050

Abstentions against the 4 runs of the baseline setting (`k6-llm-rerank/k6-haiku-n20.claude-haiku-5-5.vi-k5-low-nothink`, `g1-noise/live-1/k6-haiku-n20.claude-haiku-5-5.vi-k5-low-nothink`, `g1-noise/live-2/k6-haiku-n20.claude-haiku-5-5.vi-k5-low-nothink`, `g1-noise/live-3/k6-haiku-n20.claude-haiku-5-5.vi-k5-low-nothink`): they abstain on 017, 018, 020, 031, 032, 045, 047, in all 4 runs on 031.

| Context | Order | Abstains on (runs of the baseline that abstain, of 4) | In no baseline run | Answers although all 4 baseline runs abstain |
|---|---|---|---|---|
| chunks | best | 018 (3), 031 (4) | none | none |
| chunks+neighbours | best | 018 (3), 020 (3), 031 (4) | none | none |
| full | document | 018 (3), 028 (0), 031 (4), 032 (1), 047 (3) | 028 | none |
| chunks+neighbours | document | 018 (3), 020 (3), 028 (0), 031 (4), 032 (1), 047 (3) | 028 | none |

27 of the 250 context slots are sections with more than one chunk. 16 are longer than 2,000 characters, which is where the baseline cuts a section; the chunk modes do not cut. In those 16, where the matched chunk (best BM25 chunk of the section) starts:

| Query | Section | Grade | Matched chunk | Starts at character | Baseline shows of it |
|---|---|---|---|---|---|
| 003 | `src:dmx-panasonic-washer-codes#s0003` | 2 | 1 of 23 | 0 | 241 of 241 characters |
| 003 | `src:fptshop-panasonic-washer-codes#s0004` | 2 | 1 of 17 | 146 | 378 of 378 characters |
| 010 | `src:samsung-vn-tv-reset#s0003` | 2 | 2 of 3 | 1,142 | 858 of 961 characters |
| 015 | `src:samsung-vn-wm-open-door#s0003` | 0 | 1 of 3 | 0 | 857 of 857 characters |
| 017 | `src:ifixit-wm-not-draining#s0001` | 2 | 1 of 3 | 0 | 840 of 840 characters |
| 017 | `src:ifixit-wm-not-draining#s0003` | 2 | 2 of 3 | 898 | 872 of 872 characters |
| 017 | `src:ifixit-wm-not-draining#s0002` | 2 | 3 of 4 | 1,931 | 69 of 1,007 characters |
| 017 | `src:ifixit-wm-not-draining#s0005` | 2 | 2 of 2 | 1,145 | 855 of 1,158 characters |
| 017 | `src:ifixit-wm-not-spinning#s0011` | 1 | 1 of 3 | 0 | 867 of 867 characters |
| 018 | `src:samsung-vn-wm-calibration#s0002` | 0 | 4 of 4 | 2,931 | 0 of 988 characters |
| 020 | `src:samsung-vn-wm-buttons#s0002` | 0 | 1 of 3 | 0 | 1,088 of 1,088 characters |
| 022 | `src:samsung-vn-wm-clean-drum-seal#s0002` | 1 | 3 of 3 | 2,016 | 0 of 1,113 characters |
| 024 | `src:ifixit-wm-locked#s0001` | 2 | 3 of 3 | 1,984 | 16 of 1,033 characters |
| 041 | `src:samsung-vn-tv-internet#s0001` | 2 | 1 of 5 | 0 | 935 of 935 characters |
| 041 | `src:samsung-vn-tv-device-care#s0002` | 0 | 7 of 7 | 3,499 | 0 of 736 characters |
| 041 | `src:samsung-vn-tv-reset#s0003` | 1 | 1 of 3 | 0 | 1,141 of 1,141 characters |

Cost of the variants, from `usage.jsonl` by the cache keys of their 67 requests that the baseline did not make: 67 calls, 173,230 tokens in, 50,663 out, 0.043 USD.
