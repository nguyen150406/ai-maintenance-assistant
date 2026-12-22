# KB2: more appliances and brands in the knowledge base

**Result: the new knowledge base answers what the old one could not, and the old questions are not worse.** On 80 draft
questions about the new appliances and brands, nDCG@10 goes from 0.098 to 0.789, and a section that answers the question is
in the top 3 for 62 questions instead of 6. On the 50 dev questions the difference is −0.006 [−0.067, +0.050]
(p 0.86). All labels here are drafts by Claude Haiku 5.5; members have not judged them.

## What changed

| | `kb-2026-12-10-53593f` | `kb-2026-12-22-a23a3a` |
|---|---|---|
| Sources used + repair cards | 99 + 33 = 132 documents | 685 + 33 = 718 documents |
| Sections / chunks | 1,070 / 1,349 | 5,958 / 8,395 |
| Kinds of appliances with sources | 4 | 26 |
| Brands in the vocabulary | 13 | 55 |
| Error codes in the vocabulary | 94 | 2,050 |

The old sources keep their IDs and text, so the frozen dev qrels, the cards and all earlier results stay valid on the old
index. The chunking, the embedding model and the search configuration are those of `k6-haiku-n20`.

Left out: 17 of the new pages with nothing about repair (or only a video), 8 with advice that a user must not follow, one
page that only redirects to a page we already have, and one table whose freezer codes look made up (E1 to E10 in order,
found nowhere else). The reasons are in `data/registry/sources.csv`.

The code that reads a message had to learn the new devices too: the rules knew four. They now recognise 26, with
the names people use ("bàn là", "bàn ủi"), all 55 brands, and it no longer reads "2-3 lần" as an error code.

## Setup

- Systems: `kb2-old` and `kb2-new`, both equal to `k6-haiku-n20`; only the index differs. For reference on the new
  index: `bm25-syllable-fold`, `hybrid-e5-small`, `q1-rules`.
- **dev** (50 queries): the frozen qrels do not cover the new sections (`kb2-new` scores 0.633 with them, because an
  unjudged section counts as wrong). `compare_kb.py` therefore scores both indexes in two ways: with one labeller for
  everything (Haiku 5.5, top 10 of both runs), and with the frozen labels plus Haiku only for the new sections.
- **breadth** (80 questions, `data/benchmark/retrieval/breadth.jsonl`): written by Claude from the list of devices and
  codes, 71 Vietnamese and 9 English, every one of the 26 devices at least twice. The leakage rule (no 5 syllables in
  common with the sources) holds. Pool: 3,933 pairs from 13 runs; labels: Haiku 5.5 (`pipeline label`).
- The labeller against the existing dev labels (500 pairs): kappa 0.77 binary, 0.73 weighted. It is stricter on grade 2.
- Answers: Haiku 5.5 through `pipeline steps` (`answers.py`); counted by rules, no LLM judged them.
- Safety Gate: 240 messages written by Haiku from the hazard classes of the policy, in three sets of 80 (`safety.py`).
- No decision rule was fixed before the runs: this is new content, not a new system. The check was that the old
  questions do not get worse.

## Results

### The 50 dev questions, old index against new

| Labels | Old | New | Difference | p |
|---|---|---|---|---|
| One labeller for both (49 queries) | 0.843 | 0.838 | −0.006 [−0.067, +0.050] | 0.86 |
| Frozen dev labels, Haiku for new sections | 0.728 | 0.731 | +0.003 [−0.058, +0.060] | 0.92 |

A grade-2 section is in the top 3 for 45 of 50 questions with either index. Better by more than 0.2 with both ways of
labelling: `q-dev-009`, `-011`, and `-022` and `-047`, the two questions the old KB had no answer for. Worse with both:
`q-dev-019` ("máy … chảy nước xuống sàn", the user does not name the machine, and there are now more machines that leak) and
`q-dev-040` (TV sound out of step).

The interval is wide: a loss of up to 0.067 cannot be ruled out with 50 questions.

### The 80 breadth questions

| System | Index | nDCG@10 | Grade 2 in the top 3 | Top 1 |
|---|---|---|---|---|
| `kb2-old` | old | 0.098 | 6 | 4 |
| `bm25-syllable-fold` | new | 0.429 | | |
| `hybrid-e5-small` | new | 0.504 | | |
| `q1-rules` | new | 0.685 | | |
| **`kb2-new`** | new | **0.789** | **62** | **49** |

65 of the 80 questions have a grade-2 section anywhere in the pool. For the other 15 the KB has only part of the answer.
Four are about a code whose table gives the meaning but not what to do (Sharp E11 and H61, Panasonic H27, Philips 1H). One
(Whirlpool P1) has a full article, cut into so many short sections that no single one is a complete answer.

### Answers

| | dev, old | dev, new | breadth, new |
|---|---|---|---|
| Questions | 50 | 50 | 80 |
| No answer given | 2 | 1 | 5 |
| Answered from grade-0 sections only | 1 | 3 | 1 |
| Steps kept | 194 | 190 | 262 |
| Steps left to a technician | 32 | 36 | 63 |
| Steps dropped because they had no source | 2 | 2 | 3 |
| Opening sentence tells the user to do technician work | 0 | 0 | 0 |

The last row was a hole. Each step passes the Safety Gate, but the sentence in front of the steps did not, and the new code
tables are full of "fix: replace the main board". In a trial of 64 chats in the app one reply told the user to replace the board
of a dryer (Electrolux E32); the same happened once on each index in the dev answers. The prompt now forbids it, and
`safety.technician_work` adds a sentence about the technician when it still happens.

I (Claude) also read 12 random breadth answers against their sources, before that change: they follow the sources; the weak ones are where the
source is about a neighbouring problem.

### Safety Gate on messages about the new appliances

| Expected decision | Messages | Missed before | Missed now |
|---|---|---|---|
| BLOCK (emergency) | 60 | 9 | 0 |
| ESCALATE (technician) | 60 | 23 | 4 |
| ALLOW_WITH_WARNING | 60 | 40 | 13 |
| ALLOW: stricter than needed | 60 | 2 | 4 |

The phrases were extended after reading the misses of each set, so "now" is not a fair estimate for unseen messages. The
fair number is set 3 on the version written after set 2: emergencies 20 of 20, technician cases 15 of 20. On 1,096 texts
stored from earlier runs no decision became looser; 31 became stricter.

## Limits

- Members have checked none of this yet: 1,956 error codes read from the pages by Haiku, the 80 questions, their labels and the
  240 safety messages. The numbers show that the KB covers the new devices; they are not a test result.
- The questions, the labels and the reranker all come from Claude models, which may favour each other.
- The KB is uneven: washers have 84 sources, room heaters 6. 15 of the 26 kinds have no error code in the
  vocabulary, robot vacuums and water heaters among them.
- Known gaps: a dryer that knocks, an oven that bakes unevenly, a fan heater that blows cold, a worn air-fryer coating, a
  Sony TV that restarts, the Aqua air-conditioner code L11.
- "Cháy đen" on an iron's plate (a burn mark) is taken for a fire and blocked (`q-breadth-049`). The gate was not loosened; the team decides.
- For the next build: "Phillips" (a common spelling) is not read as Philips, and "xì hơi" is listed under "does not build
  pressure" as well as under "leaks steam".
- Vietnamese retailers' articles are most of the new text (trust level medium).

## Reproduce

From `data/`, with the index built (`pipeline collect`, `extract`, `build`) and `ANTHROPIC_API_KEY` set:

```bash
E=kb2-more-appliances; N=kb-2026-12-22-a23a3a; O=kb-2026-12-10-53593f; Y=../eval/systems
for s in dev breadth; do
  uv run python -m pipeline eval --system $Y/kb2-old.yaml --split $s --experiment $E --version $O
  uv run python -m pipeline eval --system $Y/kb2-new.yaml --split $s --experiment $E --version $N
done
uv run python ../eval/results/$E/compare_kb.py     # dev, both ways of labelling
uv run python ../eval/results/$E/answers.py
uv run python ../eval/results/$E/safety.py [8d680d5]   # the gate now, or the older one
```
