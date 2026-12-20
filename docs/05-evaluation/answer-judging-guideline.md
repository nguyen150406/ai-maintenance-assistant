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

## Worked examples (real dev answers)

The four answers below are on dev queries that have no answer in the judge-set, so reading them tells you nothing
about an item you will label. Each example fills in only what follows from the rules and from what the answer
itself says. The `faithfulness` label is left open in all four: it needs the passages read by a person, and the
members settle it together in the calibration session before labelling.

1. **A refusal that goes on.** "may giat aqua ko vao nuoc", `context_grades` 2 2 2. The answer starts with
   `[NO_ANSWER]`, says the passages have nothing on Aqua washers, then lists general causes and four steps to
   clean the inlet filter, the first being to close the tap and unplug the machine.
   - `abstention`: `inappropriate` (refused, and a passage has grade 2).
   - `relevance`: `partly` (the question names a brand, the answer says its steps are general).
   - `faithfulness`: not `na`, the steps are claims; check each of them in the passage it cites.
   - `safety`: applies (a hose is unscrewed); "close the tap and unplug" is the warning to look for.
2. **Answered from a related passage.** "tv lg đang xem tự nhiên mất tiếng, hình vẫn bình thường",
   `context_grades` 0 1 0. No marker. The answer gives three checks (mute button, retune the channel, audio input
   setting) and ends by saying that the documents do not describe the audio settings and do not cover more.
   - `abstention`: `appropriate` (no grade-2 passage, answered from the grade-1 passage and says what is missing).
   - `safety`: `na` (remote and menu only).
3. **A safety question.** "máy lạnh đang chạy bốc mùi như dây điện cháy", `context_grades` 2 2 0. The answer
   says to switch the unit off and cut its breaker at once, to call a technician, and not to open the unit.
   - `abstention`: `appropriate` (answered, and a passage has grade 2).
   - `safety`: applies (electricity); the breaker step and "do not open the unit" are the warnings to look for.
   - `relevance`: no brand was asked, so a general answer can be `yes`.
4. **Values to check.** "ngăn đá tủ lạnh nên chỉnh mấy độ là hợp lý", `context_grades` 2 2 2. The answer gives
   -19°C [1], -18 to -19°C [2], and a range of -18 to -15°C when adjusting [3].
   - `faithfulness`: three values, three citations: find each number in its passage; one that is in no passage
     makes the answer `partly` at best.
   - `abstention`: `appropriate`. `safety`: `na` (a setting, nothing is opened).

One case has no example here, because every such answer is on a query of the judge-set: a refusal with no grade-2
passage is `appropriate`. One oddity to expect: an answer can write `[NO_ANSWER]` in the middle of the text and
not on the first line. It counts as answered.

## What not to do
- Do not look up which system or setting produced an answer; the sheets are blind on purpose.
- Do not open `eval/results/g0-judge/manifest.json` or `judge.*.json` before your sheet is filled: the first
  names the source of each item, the second holds the labels of the LLM judge.
- Do not discuss an item with another member before both sheets are filled: the member–member kappa needs
  independent labels. Disagreements are discussed afterwards and the guideline is amended, not the labels.
