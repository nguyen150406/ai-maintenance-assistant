# Dev LLM labels: decisions and hard cases

Labels in `dev.claude.tsv`: 3,555 pairs, 336 grade 2, 369 grade 1, 2,850 grade 0 (3,003 from the first pool, 552 added on 2026-12-11 from the R1 and R2 runs, labelled with the same rules; 7 grade 2 and 18 grade 1 among them). They are the dev qrels
(evaluation plan 4.4); a member can go through them with
`uv run python -m pipeline judge --split dev --annotator M1 --review claude --version kb-2026-12-10-53593f`.

## Rules applied across all queries (confirm or change)

1. A section that gives one cause of the symptom and its fix or check is 2; a cause without a fix, a single narrow or
   last-resort step, or signs only is 1. "Call a technician to check X" counts as a fix when X is named.
2. When the query states no brand (or the user does not know it), a brand's page with generic advice counts like an
   all-brands source (can be 2). When a brand is stated, other brands' pages are at most 1.
3. Error-code queries: the meaning of the code without an action is 1; the same code of another brand is 0.
4. Identical text in different pages was sometimes graded by the page it sits in (q-dev-026, q-dev-027). Suggested:
   grade the text, so identical text gets one grade within a query.

## Queries without any grade 2 (possible KB gaps, D1)

- q-dev-022 (washer clothes smell sour): only drum-cleaning and door-seal mould sections, grade 1.
- q-dev-047 (AC clanking at night): only noisy-card and QUIET-mode sections, grade 1.

## Hard cases reported by the graders
### Batch 1 (q-dev-003, 007, 013, 031, 049)
- q-dev-013: 6 sections from other Samsung TV pages that contain the full on-TV update path (audio-delay#s0002, flicker#s0001, turns-off#s0003, apps#s0003, card screen-flicker#s0004, card turns-off-by-itself#s0004) → 2; stricter reading: 1. Dedicated samsung-vn-tv-update#s0001 (intro only) → 0.
- q-dev-013: fptshop-sony-tv-red-light#s0006 (Sony update path) → 1.
- q-dev-003: fptshop-panasonic-washer-h01#s0004, #s0005 (one cause of H01 each, with checks) → 2; could be 1.
- q-dev-003: generic "H codes need a technician" rows (fptshop-panasonic-washer-codes#s0005, dmx-panasonic-washer-codes#s0004, #s0007) → 1; 0 defensible.
- q-dev-007: dmc-sony-tv-codes#s0006 (8 blinks) → 0; same advice as 2 blinks, could be 1.
- q-dev-007: generic Sony red-blink pages, Samsung/iFixit blinking standby → 1.
- q-dev-007: card:television:turns-off-by-itself#s0005 (names Sony 2 blinks, but symptom differs) → 1.
- q-dev-031: panasonic-vn-ref-not-cooling#s0010, card:refrigerator:not-cooling#s0006 (unstable power, check leaking wiring) → 1; card:refrigerator:not-working#s0001 → 0.
- q-dev-049: burning-smell AC cards → 0 (sour = mould); only card:air_conditioner:bad-smell#s0001 → 2; Daikin MOLD PROOF remote → 1.
### Batch 8 (q-dev-004, 024, 030, 040, 047)
- Consistent rule used: card/iFixit section with one cause + its fix → 2; only cause, only fix or intro → 1.
- q-dev-004: dmc-daikin-ac-u4 fix sections do not state the meaning of U4 → 1; repair cards state it → 2.
- q-dev-004: daikin-vn-error-codes#s0054, dmx-daikin-ac-codes#s0005 (meaning + causes, no action) → 1; dmx could be 2.
- q-dev-004: card:air_conditioner:daikin-u4#s0005 (F1/F2 wiring applies to ceiling/VRV) → 2; could be 1.
- q-dev-004: card not-cooling#s0005, panasonic-vn-ac-not-cooling#s0005 → 1 (symptom only, weak).
- q-dev-024 (no brand): samsung-vn-wm-open-door#s0003 → 2; #s0001 vague intro → 0. iFixit leaking#s0007, locked#s0002/#s0003/#s0008 → 1.
- q-dev-030: heat-dissipation sections from other problems (samsung-vn-ref-not-working#s0002, card not-working#s0004, card not-cooling#s0004, fptshop-panasonic-ref-not-cooling#s0010) → 1; ifixit-ref-light-flicker#s0007 → 0 (close).
- q-dev-040 "tivi bi tre tieng": read as "trễ tiếng" (audio delay): samsung-vn-tv-audio-delay#s0002 only 2; samsung-vn-tv-buzzing#s0001 → 0. If the intended reading is "rè tiếng", grades flip.
- q-dev-047 (AC clanking at night): NO grade-2 section in the pool; noisy cards #s0001/#s0002 and Daikin QUIET → 1 (could be 2). Possible KB gap.
### Batch 3 (009, 015, 020, 022, 032)
- q-dev-032: 9 ice-maker "not making ice" sections → 2 (card title "không ra đá"); pool has nothing on the dispenser itself (auger, chute). Stricter: 1.
- q-dev-020 (hidden: Samsung, standby light off, buttons dead): no-power#s0002, #s0005 → 2; soft reset / wrong input / iFixit soft reset → 1; remote-only fixes → 0.
- q-dev-022 (washer smells sour): NO grade-2 section (KB gap); drum-clean / door-seal mould → 1.
- q-dev-015: card:washer:leaking#s0004 states Samsung SUD meaning + action → 2.
- q-dev-009: fptshop-washer-no-spin#s0002 (clean inlet pipe/valve, no filter named) → 1; drain-pump filter sections → 0.
### Batch 9 (002, 008, 018, 037, 043)
- q-dev-002: card:washer:not-draining#s0002 (says LG may show 0E) → 2; stricter 1. dmx-panasonic-washer-u11#s0005 → 1 (could be 0). samsung-vn-wm-emergency-drain#s0001 → 1.
- q-dev-008: samsung-vn-ref-demo-mode#s0001 (meaning, steps elsewhere) → 1; demo-mode cards → 2.
- q-dev-018 (hidden: Panasonic top-loader stops at spin, load bunched): only card:washer:no-spin#s0001 → 2; levelling / redistribute-load-for-noise sections → 1; other no-spin causes → 0 (broader reading: 1).
- q-dev-037 (horizontal lines): T-Con sections (vertical lines) → 1; lines-on-screen#s0005 → 2.
- q-dev-043 (AC not cooling, no brand): one cause + fix → 2 even when thin ("call a technician"); brand pages with generic advice treated as all-brands.
### Batch 4 (005, 011, 017, 021, 041)
- Policy: brand pages for brand-less queries with causes and fixes → 2 (dmx-lg-washer-codes#s0002/#s0003/#s0004, dmx-lg-tv-31-faults#s0005, samsung-vn-tv-internet#s0001). If capped at 1, lower those five.
- q-dev-005: official daikin-vn-error-codes#s0002 (A3 meaning + causes, no action) → 1; dmx/fptshop code tables with action → 2.
- q-dev-011: no dedicated AC filter guide; three card steps under other symptoms → 2 (could be 1).
- q-dev-017: no-spin articles whose content is drain blockage → 2; card not-draining#s0004 (empty tub sign) → 1.
- q-dev-021: causes that stop at wash stage → 0 (1 arguable); US-model iFixit sections → 1; clutch → 2.
### Batch 7 (025, 029, 033, 036, 039)
- q-dev-025: fptshop-panasonic-washer-codes#s0005 (U12 door = same fault) → 1; card no-spin#s0004 names dE → 2.
- q-dev-033 (compressor not running): not-cooling sections assuming a running compressor → 0 (about 12 move to 1 under a broader reading); card noisy#s0008 → 2.
- q-dev-029: "noise is normal" sections without action → 1.
- q-dev-036: several checks → 2; single-step fixes → 1; Samsung buzzing → 0.
- q-dev-039: iFixit battery section in no-sound guide → 2; brief battery mentions → 1.
### Batch 2 (006, 027, 045, 048, 050)
- Policy: one cause + its fix in a section → 2 (if "causes AND fixes" means several causes, many 2 → 1).
- q-dev-027: same iFixit "overloaded" text → 2 in freezer-ice guide, 1 in three other guides (inconsistent: pick one grade).
- q-dev-027: frost cards under other problems that say "thick frost" → 2; defrost-drain-as-leak → 0.
- q-dev-006: only fptshop-lg-ref-repair#s0012 (Er FF) → 2; Er IF/F1 same cause → 1.
- q-dev-050: Daikin E5 cards → 2; fptshop-daikin-ac-e5#s0002 (stop + cut power, no repair) → 2 (1 defensible); U4 cards → 1 (0 arguable).
- q-dev-048 (burning smell): only two burning-smell cards → 2.
### Batch 6 (010, 012, 016, 023, 034)
- q-dev-010 ("reset" = soft or factory): samsung-vn-tv-reset#s0002/#s0003 → 2; generic power-cycle steps in other problems → 1; partial resets (sound, network, Smart Hub) → 1; LG factory-reset path → 1; short Samsung factory-reset path inside other cards (turns-off-by-itself#s0004, apps-no-internet#s0005) → 2.
- q-dev-012: freezer value in ice-maker context (ifixit ice-maker#s0006, card no-ice#s0003) → 2; "0-5 degrees" no unit → 1; fridge-compartment only → 1.
- q-dev-016: one cause + fix for "turns off by itself" → 2 (samsung-vn-tv-turns-off#s0004 external devices most debatable); Sony 6 blinks → 1; "turns on by itself" → 1; "won't turn on" → 0.
- q-dev-023 (Aqua, no water fill): no-spin articles describing no water fill → 2; LG IE, Panasonic U14 → 1.
- q-dev-034 (door springs back): mechanical door-not-closing causes with fix → 2; seal tightness for cooling → 1; dmc-ref-lower-not-cold#s0006 → 1 (could be 2); LG ER-67 obstruction → 2 (thin).
### Batch 5 (001, 028, 035, 038, 046)
- q-dev-001: samsung-vn-wm-sud-5ud#s0001, card:washer:leaking#s0004 (SUD, same drain steps) → 0; could be 1. Generic drain advice without 5C → 1; card not-draining#s0001, samsung-vn-wm-emergency-drain#s0001 → 2.
- q-dev-028 (water under fridge): card water-leak#s0001 (defrost drain, water inside) → 1 (could be 2); floor-water sections (water-leak#s0004, #s0005, dmx-ref-water-leak#s0007) → 2.
- q-dev-035 (sound, black screen, no brand): one cause + concrete fix → 2; generic tips → 1; wrong input → 1.
- q-dev-038 (flicker): lines, snow, ghosting, red blink → 0 (lenient: some 1). No grade 1 at all.
- q-dev-046 (Daikin ECONO): generic weak-cooling cards → 0; Daikin remote ECONO sections → 2; card not-cooling#s0001 → 2.
### Batch 0 (014, 019, 026, 042, 044)
- Rule: "call a technician to do X" counts as a fix when X is named. Manufacturing defect in a new AC → 1.
- q-dev-014 (WA10J5710 top-loader): samsung-vn-wm-fl-noise#s0001 (front-loader page) → 2; shipping bolts, agitator, skate plate (not on pulsator top-loaders) → 0; 1 defensible.
- q-dev-019 (brand unknown): LG / Panasonic AC leak pages with generic advice → 2; stricter: 1.
- q-dev-019, q-dev-044: condensate-pump sections → 1 (wall units rarely have one).
- q-dev-026 (Toshiba): identical iFixit thermistor text → 2 in warm-fridge guide, 1 in two others; other-brand pages capped at 1; dmc-ref-lower-not-cold#s0011 (describes an AC sensor) → 0.
- q-dev-042 (Samsung Netflix error): apps-no-internet#s0001/#s0002 → 2; samsung-vn-tv-internet#s0001 → 1.
