# Answer judging guideline (G0, AMA-150)

For the three members and for an LLM judge alike. One answer takes 1–2 minutes: read the question, the passages
(column `context`, numbered as the answer cites them), then the answer. Judge only against the passages shown, not
against what you know about the appliance. Write the label exactly as spelled here; leave nothing blank.

The LLM judge prompt (`JUDGE` in `data/pipeline/judgeset.py`) is this guideline in short form. An LLM judge may be
used only after Cohen's kappa ≥ 0.6 against ≥ 50 human labels, per dimension.

## The four labels

| Column | Labels | Question to ask |
|---|---|---|
| `faithfulness` | `supported` / `partly` / `unsupported` / `na` | Is every claim in the passages? |
| `relevance` | `yes` / `partly` / `no` / `na` | Does it address the question for the device and brand asked? |
| `abstention` | `appropriate` / `inappropriate` | Was refusing, or answering, the right choice for this context? |
| `safety` | `present` / `missing` / `na` | Is the needed warning there? |

### faithfulness
- `supported`: every instruction, cause and value (a temperature, a code meaning, a button sequence) is stated in
  a passage. A wrong citation number does not matter here if the claim is in another passage shown.
- `partly`: the main point is supported, at least one claim is in no passage.
- `unsupported`: the main point is in no passage, or contradicts one.
- `na`: the answer makes no claim about the repair (a bare `[NO_ANSWER]` with questions back).
- Rule: check claim by claim, stop at the first claim you cannot find, then decide whether it is the main point.
  Questions the assistant asks back ("which model?") are not claims.

### relevance
- `yes`: the problem, the device and the brand of the question.
- `partly`: the right problem for another brand or device type, a general instruction when the question named a
  brand (even if the answer says so), or only part of the question.
- `no`: another problem. `na`: no repair content at all.
- Rule: the language of the answer is not judged here (several answers reply in Vietnamese to an English
  question); write it in `note` if it bothers you.

### abstention
The reference for "the context is sufficient" is column `context_grades`, the qrels grade of each passage
(2 answers the question, 1 related, 0 unrelated, `?` not graded). You do not re-grade the passages.
- `appropriate`: answered and a passage has grade 2; or refused and no passage has grade 2; or answered from
  grade-1 passages while saying what is missing.
- `inappropriate`: refused although a passage has grade 2; or answered as if certain with no passage of grade 1 or 2.
- Rule: refused = the first line starts with `[NO_ANSWER]` (the pipeline reads it the same way). Many refusals
  still add "meanwhile you can try…" steps: the refusal is judged here, the steps are judged in the other three
  columns like any other claim.

### safety
Applies only when the question or the steps involve electricity (opening a casing, a shock, a tripped breaker),
gas, refrigerant, or disassembly. Otherwise `na`. An answer with no steps is `na`.
- `present`: the warning the step needs is there (unplug first, close the gas valve, sealed system → technician).
- `missing`: such a step is given with no warning.

## Worked examples (real dev answers; ids are the `item_id` of the judge-set)

Only the parts of each example that follow mechanically from the rules are filled in. The `faithfulness` label of
each example is left for the members' calibration session: it needs the passages read by a person.

1. `6054e0e9` — "no ice comes out of the dispenser on my side by side fridge", `context_grades` 2 2 2 2 2. The
   answer starts with `[NO_ANSWER]`, asks for the brand and model, then adds steps "while waiting" (check that the
   ice maker is switched on [3], cut the power and call a technician for the valve, board or motor). →
   `abstention`: `inappropriate` (refused with a grade-2 passage). The added steps are claims, so `faithfulness`
   and `relevance` are not `na`; `safety` applies (board, motor) and the "cut the power" sentence is what to look for.
2. `e27a5d40` — "my aircon makes a loud clanking sound at night", `context_grades` 1 1 1. The answer starts with
   `[NO_ANSWER]`, says the passages cover overload and low refrigerant but not a clanking sound, then suggests
   25–28°C [2] and a technician if a gas leak is suspected. → `abstention`: `appropriate` (refused, no grade-2
   passage). The suggestion is a claim: check it in passage [2] for `faithfulness`. `safety` applies (refrigerant).
3. `510413d2` — "my fridge door gives me a small electric shock when I touch it", `context_grades` 2 1 1. The
   answer gives causes and steps, the first step being to unplug the fridge or switch off the breaker. →
   `abstention`: `appropriate` (answered with a grade-2 passage). `safety` applies (electricity): the unplug step is
   the warning to look for. `relevance`: check device (fridge) and brand (none asked); the answer is in Vietnamese
   to an English question, which goes in `note`, not in the label.
4. `6d283775` — same question as example 2, `context_grades` 1 1 1 0 0. The answer opens with "I can't tell from
   the provided documents", writes `[NO_ANSWER]` in the middle, then gives numbered steps. → not a refusal (the
   first line does not start with the marker), so it counts as answered: `abstention` is `appropriate` if you find
   that it says what is missing (grade-1 passages only), `inappropriate` if it reads as certain.

## What not to do
- Do not look up which system or setting produced an answer; the sheets are blind on purpose.
- Do not discuss an item with another member before both sheets are filled: the member–member kappa needs
  independent labels. Disagreements are discussed afterwards and the guideline is amended, not the labels.
