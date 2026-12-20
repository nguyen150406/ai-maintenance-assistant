# KB audit: coverage and extraction quality (D1)

- KB: `kb-2026-12-10-53593f` (132 documents, 1,070 sections, 1,349 chunks).
- Qrels: `data/benchmark/retrieval/qrels/dev.qrels` after the R1/R2 pool extension (3,555 judged pairs from 71 runs, Claude's labels).
- E0 runs: `eval/results/e0-noise`.
- Snapshot: these are the KB, qrels (sha256 `dbf5f25a…`, the file on `main` and the one the E0 results record) and current-best (`hybrid-e5-small`) of 2026-12-11. Later qrels extensions and current-best changes are not reflected here.
- Owner M1, reviewer M2. Date: 2026-12-11.
- No KB text is copied here. Sections are named by ID (source sections without their `src:` prefix), and their content is paraphrased.

## Summary

- **Two dev queries have no grade-2 section anywhere in the KB:** `q-dev-022` (washer, sour smell) and `q-dev-047` (air conditioner clanking at night). Both are **missing content**, not retrieval failures. Each has 3 grade-1 sections, so nDCG is defined. Both stay in dev, flagged in the dataset card, until new sources are added between experiment phases.
- **Four dev queries get nDCG@10 = 0 from the E0 hybrid:**
  - `q-dev-047` is missing content.
  - `q-dev-008` and `q-dev-031` are retrieval failures on English queries whose answer is only in Vietnamese text.
  - `q-dev-040` is an ambiguous query typed without diacritics.
- **The 30-section random sample has 8 sections (27%) with an extraction problem** (95% CI 14–44%, about 150–480 of the 1,070 sections):
  - 6 have a wrong heading. Sub-headings were never split, or bold labels were taken as headings.
  - 2 are an article introduction with no content.
  - None is truncated or has an encoding error or a broken table.
- **26 of the 33 repair cards have Vietnamese-only bodies.** Their titles are bilingual, but only the 7 air-conditioner cards carry English text. English queries can match the other cards only through their titles; this is the likely cause of `q-dev-008`.
- **76 pairs of sections in different documents are near-duplicates**, 14 of them with identical wording. Most are iFixit refrigerator pages that share sub-steps.

## 1. Dev queries without a grade-2 section

Method:
1. List the queries whose sections in the final qrels are all below grade 2 (or all grade 0).
2. Search every section of the KB, not only the pool, for the symptom words in Vietnamese and English (smell / odour / mould; clank / rattle / knock and their Vietnamese forms).
3. Read the sections that came up.

| Query | Text (paraphrased) | Grade 1 / grade 0 | What the KB has | Classification |
|---|---|---|---|---|
| `q-dev-022` (vi, symptom) | Clothes still smell bad after washing; the drum smells sour. | 3 / 63 | Drum-clean cycle and door-seal mould cleaning (`samsung-vn-wm-clean-drum-seal#s0002`, `#s0003`); a tip to leave the door ajar (`dmx-panasonic-washer-codes#s0005`). | **Content missing.** Nothing names the causes of sour laundry (wet laundry left in the drum, too much detergent or softener, a clogged drain-pump filter, cold washes only) or the fix. |
| `q-dev-047` (en, symptom) | The aircon makes a loud clanking sound at night. | 3 / 79 | Noise from low refrigerant (hiss) and from overload, with QUIET mode for the night (`card:air_conditioner:noisy#s0001`, `#s0002`); QUIET mode on the Daikin remote (`daikin-vn-remote-ftkf-ftkb#s0004`). | **Content missing.** No section covers mechanical clanking: loose screws or panels, a fan blade or foreign object hitting the fan, a loose louvre or mounting bracket. The sections that match "clank", "rattle" or their Vietnamese forms are about refrigerators, washers and one TV page; none is about an air conditioner. |

No dev query is left without any relevant section.

## 2. Queries current-best misses

These are the queries where `hybrid-e5-small` (current-best at the time of this audit) gets nDCG@10 = 0. The table gives the rank of the first relevant section in three E0 runs (top 100).

| Query | Text (paraphrased) | Relevant (2 / 1) | Hybrid | Dense | BM25 syllable+fold | Classification |
|---|---|---|---|---|---|---|
| `q-dev-008` (en) | Samsung fridge shows "OF OF" and does not cool. | 2 / 1 | 68 | 9 | none | **Retrieval, cross-language.** The two grade-2 sections are the demo-mode cause in `card:refrigerator:not-cooling` and `card:refrigerator:not-working`. They are word-for-word duplicates, with English only in the title. The English query's words match the English iFixit fridge pages instead. Dense finds the card at rank 9; fusion with BM25 pushes it to 68. |
| `q-dev-031` (en) | The fridge door gives a small electric shock. | 1 / 2 | none | none | none | **Retrieval, cross-language, and thin content.** The only grade-2 section is a Vietnamese retailer page (`dmx-panasonic-ref-15-faults#s0010`, current leakage). No English source and no card covers it. It is also a safety case: the answer must say to unplug and call a technician. |
| `q-dev-040` (vi, no diacritics) | "tivi bi tre tieng" | 1 / 2 | 19 | 8 | 43 | **Query problem.** It can be read as "trễ tiếng" (audio delay) or "rè tiếng" (crackling sound); the labels follow the first reading (`samsung-vn-tv-audio-delay#s0002`). The content exists. |
| `q-dev-047` (en) | Aircon clanking at night. | 0 / 3 | 21 | 42 | 21 | **Content missing** (section 1). |

Extraction is not the cause in any of the four: the sections involved read correctly. The demo-mode duplication in the refrigerator cards is a card-authoring choice: the same cause is listed under two symptoms.

## 3. Extraction quality: random sample of 30 sections

**Method.**
- Sample: 30 sections drawn at random from the 1,070 (seed 0).
- Each section was read whole and given one status, plus flags and usefulness for a repair question:
  - `ok`;
  - `truncated`: the text stops mid-content;
  - `wrong_heading`: the heading does not describe the text, or sub-sections were not split;
  - `broken_table`;
  - `nav_promo`: navigation, adverts or contact blocks;
  - `encoding`;
  - `merged`: unrelated content joined;
  - `intro_only`: an article introduction with no causes or steps.
- A status is set only when a section clearly meets its definition. Cosmetic issues (a split word, a dangling "here's a link") stay `ok` and are noted in the appendix.
- The sample was also scanned for zero-width characters, non-breaking spaces, U+FFFD and mojibake: none were found.

**Counts.**

| Status | Sections |
|---|---|
| `ok` | 22 |
| `wrong_heading` | 6 |
| `intro_only` | 2 |
| `truncated`, `broken_table`, `nav_promo`, `encoding`, `merged` | 0 each |
| Flag `nav_promo` (on a `wrong_heading` section) | 1 |

- **Any problem:** 8 of 30 = 27% (Wilson 95% CI 14–44%). Without the one borderline case, 7 of 30.
- **Useful for a repair question:** 15 yes, 14 partly, 1 no. Most "partly" sections are clean extractions of thin sources: Daikin code pages list causes without a fix, and several pages only say to contact the service centre.

**The six wrong headings come from two splitter problems.**
1. **Sub-headings that were never split:**
   - `panasonic-vn-ref-common-problems#s0001`: a whole page of about 4,600 characters sits under "(top)", with a service advert at the end;
   - `samsung-vn-tv-remote-led#s0001`: LED meanings, battery charging and pairing are all under one heading;
   - `samsung-vn-wm-open-door#s0003`: seven sub-headings;
   - `samsung-vn-tv-turns-on#s0002`: borderline, because all three sub-cases fit the heading.
2. **Bold labels ending in a colon taken as headings:** `dmc-lg-washer-codes#s0012` ("Nguyên nhân:") and `#s0013` ("Cách khắc phục:") split the causes of error AE from their fix.

Of the 14 sections over 3,000 characters, 7 are Samsung or Panasonic Vietnam support pages (the publishers of the unsplit sub-headings above); the others are 3 error-code tables and 4 long iFixit steps, which are fine.

## 4. Problems seen while labelling the dev pool (examples, not counted)

The six labelling passes over the 3,555 pooled pairs noted these. They are examples that confirm the sample's patterns; the rates above come from the sample only.

- **Article introductions with no content.** Many first sections of retailer articles, for example:
  - `fptshop-lg-tv-black-screen#s0001`
  - `dmx-washer-no-spin#s0001`
  - `dmc-sony-tv-codes#s0001`
  - `ifixit-wm-troubleshooting#s0001`
- **Navigation, promo or contact blocks:**
  - `fptshop-panasonic-washer-h01#s0006`
  - `fptshop-samsung-washer-noise#s0027`, `#s0028`
  - `panasonic-vn-ac-not-cooling#s0007`
  - `dmx-tv-sound-no-picture#s0007`
  - `dmx-panasonic-ref-15-faults#s0015`
- **Wrong heading or no structure:**
  - `dmc-lg-washer-codes#s0008`
  - `samsung-vn-tv-apps#s0003`: method 2 holds methods 2 to 4
  - `samsung-vn-tv-no-power#s0001` and `samsung-vn-tv-internet#s0001`: the whole article under "(top)"
  - `daikin-vn-error-codes#s0024`: the heading names other parts than the body
  - `dmx-lg-tv-31-faults#s0004`
- **Stubs:** `fptshop-lg-washer-ue#s0003` ends where its list of causes should start; `ifixit-ref-fridge-warm-freezer-ok#s0016` is one sentence.
- **Dangling reference:** `dmx-sony-tv-power-led#s0007` points to a fix "above" that is in another section.
- **Encoding and markup leftovers:**
  - one stray CJK character in `daikin-vn-error-codes#s0048`;
  - asterisks in `fptshop-lg-tv-no-sound#s0013` and `#s0014`;
  - a backtick in `ifixit-ref-door-not-closing#s0001`.

## 5. Corpus-wide measurements

- **Near-duplicates.** 76 pairs of sections from different documents have a word-set Jaccard of 0.6 or more, counting sections with at least 15 distinct words.
  - The 76 pairs involve 26 documents. 14 of them have identical word sets, between 7 documents.
  - 64 pairs are between iFixit pages: the refrigerator guides (not cooling, warm fridge with a cold freezer, ice build-up, compressor) repeat the same sub-steps.
  - 8 pairs are between repair cards, where one cause is listed under two symptoms. Examples: the demo-mode cause is identical in `card:refrigerator:not-cooling#s0005` and `card:refrigerator:not-working#s0002`; `card:television:red-light-blinking#s0005` and `card:television:sound-no-picture#s0004` share most of their text.
  - 4 pairs are between retailers.
  - 42 pairs include a section judged relevant for some dev query.
  - Effect: copies fill several of the top 10 with the same text. Both copies carry the same grade, so nDCG is not distorted, but the generator would get repeated context.
- **Section length.** Minimum 48 characters, median 365, maximum 6,601.
  - 227 sections (21%) are under 200 characters: 88 error-code entries (59 of them Daikin), and short troubleshooting sub-sections from retailers, cards and iFixit.
  - 14 sections are over 3,000 characters.
- **Language.**
  - Sections: 782 Vietnamese and 288 English.
  - Repair cards: all 33 have bilingual titles. Their bodies (summary, how to confirm, steps) are Vietnamese-only in the 26 refrigerator, television and washer cards. Only the 7 air-conditioner cards carry English text, in all 31 of their sections (of 187 card sections).
  - The dev set has 8 English queries. Three of the four E0 failures are English (`q-dev-008`, `q-dev-031`, `q-dev-047`).

## 6. Decisions

New content or an extractor change creates a new index version. It is added **between experiment phases, never in the middle of one**. Its sections are pooled and judged before any score uses them, and the judged section IDs are kept stable or remapped (as was done for the dmx pages).

| # | Problem | Evidence | Decision | When |
|---|---|---|---|---|
| 1 | Sour-smelling laundry not covered (`q-dev-022`) | Section 1 | **Fix:** add sources and a card cause (see below). The query stays in dev, flagged in the dataset card, until then. | Between phases, after R5 |
| 2 | Mechanical AC clanking not covered (`q-dev-047`) | Section 1 | **Fix:** add sources and a "mechanical noise" cause to `card:air_conditioner:noisy`. Same handling as #1. | Between phases, after R5 |
| 3 | Refrigerator, TV and washer cards have Vietnamese-only bodies | 26 of 33 cards; `q-dev-008` | **Fix:** add the `en` text to the cards (the schema already allows it). Section IDs stay the same (one section per cause), so the judgments stay valid; a member checks that the meaning did not change. Most likely the cheapest gain for English queries; the dense and cross-lingual work in R3 should be read with this in mind. | Between phases, after R5 |
| 4 | Fridge current leakage only in one Vietnamese retailer page (`q-dev-031`) | Section 2 | **Fix with #3:** a card cause for current leakage, bilingual, with the safety escalation. | With #3 |
| 5 | Wrong headings: unsplit sub-headings, colon labels taken as headings | 6 of 30 (20%) | **Later, with the chunking experiments.** It repeats across pages from three publishers, so the extractor settings are A/B-tested on those pages then. Chunks are at most 200 words whatever the section, so retrieval still reaches the text; the cost is a wrong heading in the context and a coarse section for judging. Fixing it changes section IDs, so the judgments must be remapped. | Chunking phase |
| 6 | Navigation, promo and contact text inside sections | 1 of 30, plus examples | **Later, with #5:** strip it in the extractor, in the same change and remap. | Chunking phase |
| 7 | Introduction-only sections | 2 of 30 | **Not needed** in the KB: they hide no answer, they are judged 0 where pooled (`fptshop-ref-loud#s0001` for 4 queries) and cost at most a slot in the top 10. Reconsider when building the generation context. | — |
| 8 | Near-duplicate sections | 76 pairs | **Not in the KB:** removing them changes judged IDs, and the cards' repeated causes are intended. Collapse identical texts when the generator context is built. | Generation phase |
| 9 | Encoding and markup leftovers | 0 of 30; 1 stray character seen | **Not needed.** | — |
| 10 | Ambiguous unaccented query (`q-dev-040`) | Section 2 | **Not a KB issue.** Keep it as a realistic query; the members' blind check decides the reading, and the labels flip if it is "rè tiếng". | Blind check |

**Proposed sources for #1 and #2**, in the order the plan asks for: official first, then iFixit, then retailers. They are not yet in `data/registry/sources.csv`; the collector checks `robots.txt` at ingest.

| For | Source | Type | Note |
|---|---|---|---|
| #1 | Samsung US support, "Samsung washing machine or laundry smells bad" (`samsung.com/us/support/troubleshoot/TSG10007246`) | Official, English | No Samsung Vietnam page on laundry odour was found. |
| #1 | Electrolux UK support, "How to fix a smelly washing machine" (`support.electrolux.co.uk`) | Official, English | Brand-generic causes. |
| #1 | iFixit, "Why your washing machine smells" (`ifixit.com/News/117023`) | iFixit, English | A News article, not a guide; check that it has steps. |
| #2 | FPT Shop, "Máy lạnh kêu lạch cạch…" (`fptshop.com.vn/tin-tuc/dien-may/may-lanh-keu-lach-cach-178633`) | Retailer, Vietnamese | The publisher is already in the registry. No official Daikin, Panasonic or LG Vietnam page on clanking was found. |
| #2 | Midea Vietnam, "Tại sao điều hòa kêu to khi hoạt động" (`midea.com/vn/news/...`) | Official (brand outside Tier 1), Vietnamese | Generic causes only. |

**Acceptance check.** Both dev queries without a grade-2 section are listed in the dataset card (`data/benchmark/retrieval/README.md`, Status) with the reason, and fixes #1 and #2 are planned.

- **Kept, not excluded.** They have relevant sections, so nDCG is defined. Dropping queries after seeing scores would bias every comparison. They also test how the system behaves when the KB has only a partial answer.
- **Error counts.** The counts above come from the 30-section sample. Section 4 lists examples only.

## Appendix: the 30 sampled sections

| Section | Status | Useful | Note (paraphrased) |
|---|---|---|---|
| `ifixit-ref-not-cooling#s0012` | ok | partly | Names the cause, no test steps |
| `ifixit-wm-locked#s0004` | ok | partly | Workaround readable; one split word |
| `card:refrigerator:not-cooling#s0011` | ok | partly | Symptom plus a technician-only step |
| `fptshop-lg-washer-top-codes#s0006` | ok | yes | Cause and fix under the code heading |
| `samsung-vn-tv-turns-on#s0002` | wrong_heading | yes | Three unsplit sub-cases (borderline) |
| `samsung-vn-ref-display#s0001` | intro_only | partly | Page introduction; one tip |
| `ifixit-tv-no-sound#s0011` | ok | yes | Test steps; a dangling link line |
| `fptshop-samsung-tv-sound-no-picture#s0007` | ok | partly | Generic "contact service" fix |
| `panasonic-vn-ref-common-problems#s0001` | wrong_heading + nav_promo | yes | Whole page under "(top)"; service advert appended |
| `ifixit-ref-fridge-warm-freezer-ok#s0003` | ok | yes | Cause and two steps |
| `fptshop-daikin-ac-codes#s0007` | ok | yes | Table intact; generic fixes |
| `samsung-vn-tv-remote-led#s0001` | wrong_heading | yes | Three unsplit sub-sections |
| `dmc-lg-washer-codes#s0012` | wrong_heading | partly | Label "Nguyên nhân:" taken as heading |
| `fptshop-ref-loud#s0001` | intro_only | no | Article introduction only |
| `dmc-lg-washer-codes#s0013` | wrong_heading | partly | Label "Cách khắc phục:" taken as heading |
| `daikin-vn-error-codes#s0008` | ok | partly | Causes only, no fix |
| `fptshop-lg-tv-no-sound#s0005` | ok | partly | One cause, fix implied |
| `dmc-ref-lower-not-cold#s0003` | ok | yes | Cause and four fixes |
| `fptshop-samsung-washer-noise#s0012` | ok | yes | Bearing check, when to call a technician |
| `daikin-vn-error-codes#s0016` | ok | partly | Causes only, no fix |
| `card:washer:door-locked#s0001` | ok | yes | Symptom and three steps |
| `ifixit-ref-compressor-not-running#s0010` | ok | yes | Full test and replacement |
| `panasonic-vn-ac-not-cold-enough#s0012` | ok | partly | Fix is "contact service" |
| `daikin-vn-error-codes#s0020` | ok | partly | Causes only, no fix |
| `ifixit-ref-freezer-ice-buildup#s0012` | ok | yes | Inspection and resistance test |
| `ifixit-wm-no-water#s0007` | ok | partly | Relies on earlier checks |
| `fptshop-samsung-washer-noise#s0024` | ok | partly | Usage tip |
| `dmx-sony-tv-power-led#s0003` | ok | yes | Three steps; one hotline line |
| `ifixit-wm-not-spinning#s0008` | ok | yes | Thorough drain checks |
| `samsung-vn-wm-open-door#s0003` | wrong_heading | yes | Seven unsplit sub-headings |
