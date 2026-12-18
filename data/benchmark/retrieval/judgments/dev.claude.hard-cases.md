# Dev LLM labels: decisions and hard cases

Labels in `dev.claude.tsv`: 4,888 pairs, 415 grade 2, 505 grade 1, 3,968 grade 0 (3,003 from the first pool, 552 added on 2026-12-11 from the R1 and R2 runs, 875 added on 2026-12-12 from the L1, C3, Q2 and K3 runs, 72 added on 2026-12-13 from the K4 runs, 145 added on 2026-12-18 from the T1 runs, 25 added on 2026-12-18 from the K5 runs, 216 added on 2026-12-18 from the C1/C2/Q1/S1 runs, all labelled with the same rules; for the 2026-12-11 batch: 7 grade 2 and 18 grade 1 among them). They are the dev qrels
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

## Pool extension 3 (2026-12-12, L1, C3, Q2 and K3 runs; 875 pairs)

Ten batches, each graded with the guideline, the notes above and the sections already graded relevant for the query.

### Batch 1 (q-dev-001 … 008)
- q-dev-001 (Samsung 5C): no new grade 2. iFixit drain-related sections under other problems (ifixit-wm-troubleshooting#s0009, ifixit-wm-not-draining#s0005, ifixit-wm-locked#s0001) → 1; other-brand drain rows (fptshop-panasonic-washer-codes#s0005 U11, dmx-panasonic-washer-u11#s0003) → 1; ifixit-wm-not-draining#s0008 (mechanical timer) → 0.
- q-dev-006 (LG FF): ifixit-ref-freezer-ice-buildup#s0010 (defrost test) → 1; card:refrigerator:fridge-warm-freezer-ok#s0006, card:refrigerator:not-cooling#s0008 → 1; refrigerant-leak card #s0009 → 0.
- q-dev-007 (Sony 2 blinks): dmc-sony-tv-codes#s0002 (intro on light colours) → 0, 1 arguable; card:television:red-light-blinking#s0001 → 1.
- q-dev-008 (Samsung OF OF): fptshop-lg-ref-repair#s0005 (LG demo mode, LG button combination) → 1; 0 defensible under the other-brand code rule.
- q-dev-003: ifixit-wm-not-draining#s0006 (pressure sensor test) → 1.
### Batch 2 (q-dev-009 … 014)
- q-dev-014 (Samsung top-loader bangs at spin): card:washer:noise-vibration#s0006 (worn shocks or springs, technician replaces) → 2; ifixit-wm-shaking#s0006 (top-load suspension rods) → 2; front-loader shock sections (ifixit-wm-shaking#s0005, ifixit-wm-not-spinning#s0014) → 1; spider arm (#s0019, front-loaders only) → 0; ifixit-wm-shaking#s0018 (rotor magnet, cause only) → 1; prevention tips fptshop-samsung-washer-noise#s0019, #s0022 → 1; samsung-vn-wm-calibration#s0001 (intro) → 0.
- q-dev-013 (TV update): cards that only say "update software" (lines-on-screen#s0002, no-sound#s0005) → 0; card:television:sound-no-picture#s0003 (prefer wired or USB) → 1.
- q-dev-010: ifixit-tv-no-sound#s0004 (generic reset, no steps) → 1; 0 defensible. q-dev-012: ifixit-ref-ice-maker#s0007 (37°F in passing) → 0. q-dev-009: ifixit-wm-no-water#s0005 (valve test, no inlet screen) → 0.
### Batch 3 (q-dev-015 … 018)
- q-dev-015 (SUD): nothing new about suds; all 0.
- q-dev-016 (Samsung TV turns itself off): samsung-vn-tv-turns-off#s0002 (one step, no cause) → 1, could be 2; ifixit-tv-no-power#s0008 (failing power board) → 1; backlight-failure sections and ifixit-tv-lines#s0007 (firmware for erratic operation) → 0.
- q-dev-017 (top-loader won't drain): fptshop-lg-washer-top-codes#s0003 (0E, causes and fixes) → 2; card:washer:not-draining#s0001 (front-loader filter steps) → 1.
- q-dev-018 (load bunched at spin): dmx-washer-no-spin#s0007, fptshop-washer-no-spin#s0007 (lopsided load, spread it evenly) → 2; ifixit-wm-shaking#s0002 (stop and rearrange, shaking guide) → 1, like card noise-vibration#s0001; U13/UE code rows → 1; levelling for noise, suspension rods, lid switch → 0.
### Batch 4 (q-dev-019 … 023)
- q-dev-019 (AC leaks water indoors): fptshop-lg-ac-water-leak#s0004 (dirty filter, clean monthly) → 2, could be 1; dmx-ac-water-leak#s0004 (indoor fan broken, call a technician) → 1, like card water-leaking-indoor#s0006; sign-only sections (dmc-ac-water-leak#s0008, #s0010; dmx-ac-water-leak#s0008, #s0010) → 1.
- q-dev-020 (TV dead, standby light off): ifixit-tv-no-power#s0009 (motherboard test, then replace) → 2, could be 1; card:television:no-power#s0006 (backlight or main board, sign does not fit) → 1; dmx-sony-tv-power-led#s0009 → 1.
- q-dev-021 (washer washes, does not spin): ifixit-wm-not-spinning#s0012 (capacitor test), #s0014 (shocks) → 2, could be 1; #s0001 (first steps) → 1; fptshop-panasonic-washer-codes#s0005 → 1; lid switch and failed pump sections from other guides → 1; card:washer:noise-vibration#s0006 → 1, #s0007 → 0.
- q-dev-022 (sour smell): nothing new; still no grade-2 section (KB gap). q-dev-023 (Aqua): dmx-lg-washer-codes#s0001 (LG IE) → 1.
### Batch 5 (q-dev-024 … 028)
- Open question, same iFixit text in several guides (not resolved; grades differ by guide context):
  - q-dev-026 (Toshiba, fridge warm, freezer cold): evaporator-fan text → 2 in all three guides (compressor-running-not-cooling#s0007, not-cooling#s0010, fridge-warm-freezer-ok#s0008) because the text names the symptom; ifixit-ref-not-cooling#s0005 (vents blocked) → 2.
  - q-dev-027: thermistor text → 2 in freezer-ice-buildup#s0014, 1 in compressor-running-not-cooling#s0015 and fridge-warm-freezer-ok#s0010 (guide-context precedent). Inconsistent with the fan decision above.
- q-dev-027: fptshop-lg-ref-repair#s0012 (LG Er FF, manual defrost) → 1 (other brand); ifixit-ref-freezer-ice-buildup#s0009 (defrost types only) → 0.
- q-dev-024 (door locked): fptshop-lg-washer-top-codes#s0009 (LG CL child lock) → 1; unplug-to-reset and blocked-drain sections that never name the door → 0.
- q-dev-025 (LG dE): nothing relevant; dmx-panasonic-washer-codes#s0002 (general causes incl. door) → 0.
- q-dev-028 (water under the fridge, no brand): dmx-panasonic-ref-15-faults#s0007 (drip tray overflowing, causes and fixes) → 2; causes of water inside the compartments (dmx-ref-water-leak#s0002, #s0004, fptshop-ref-warm-leaking#s0007) → 1; condensation and gasket sections → 1.
- q-dev-026: card:refrigerator:ice-buildup#s0003 → 1; ifixit-ref-compressor-running-not-cooling#s0005 (power reset) → 1.
### Batch 6 (q-dev-029, 030, 031, 032, 033)
- q-dev-029 (fridge loud): ifixit-ref-door-not-closing#s0002 (levelling) → 1, like samsung-vn-ref-not-working#s0003; ifixit-ref-fridge-warm-freezer-ok#s0008 (replace a noisy fan motor) → 1; washer noise cards → 0.
- q-dev-030 (fridge sides hot): three iFixit dirty-condenser-coil sections (compressor-not-running#s0004, fridge-warm-freezer-ok#s0006, not-cooling#s0008) → 1; ifixit-ref-light-flicker#s0009 → 0 (1 arguable).
- q-dev-031 (shock from the door): panasonic-vn-ref-common-problems#s0001 (leaky cord named, no safety advice) → 0; 1 arguable.
- q-dev-032 (no ice): card:refrigerator:no-ice#s0007, ifixit-ref-ice-maker#s0012 (inlet valve) → 2; card:refrigerator:not-cooling#s0008 (frost-clogged evaporator) → 0, 1 arguable.
- q-dev-033 (compressor not running): start relay, overload relay, capacitor, board, overheating, faulty compressor sections → 2, including ifixit-ref-compressor-running-not-cooling#s0020 (same text as a graded 2) and card:refrigerator:not-working#s0004; thin board sections and Panasonic power/plug/temperature sections → 1; sections that assume a running compressor → 0.
### Batch 7 (q-dev-034 … 038)
- q-dev-034 (fridge door does not close by itself): ifixit-ref-not-cooling#s0009 (levelling and tilting back let the doors close) → 2, like card:refrigerator:noisy#s0002; dmx-ref-water-leak#s0003 (close the door, check the gasket) → 1.
- q-dev-035 (sound, no picture): ifixit-tv-sound-no-picture#s0006, #s0014 (faulty panel) → 2 (#s0014 is 1 for q-dev-037); dmx-lg-tv-31-faults#s0004 (dark screen, input checks) → 1; ifixit-tv-no-power#s0008 and dmx-lg-tv-31-faults#s0017 (white screen) → 0.
- q-dev-036: card:television:no-sound#s0003 → 2.
- q-dev-037 (lines on screen, now and then): ifixit-tv-lines#s0006 (HDMI), #s0010 (input port, main board), #s0012 (reseat ribbon cables) → 2; the near-identical text in the sound-no-picture guide (#s0006, #s0010) → 1; #s0012 there (BL_On check) → 0.
- q-dev-038 (flicker): lines and other picture faults stay 0; the query still has no grade 1.
### Batch 8 (q-dev-039 … 045)
- q-dev-045 (set 16°C, still warm): card:air_conditioner:noisy#s0002 (sign and fix match, same content as not-cooling#s0004) → 2; stricter 1.
- q-dev-042 (Samsung app error): samsung-vn-tv-update#s0001 (intro, says updates fix app problems) → 1 here, although 0 for the update how-to query; dmx-lg-tv-31-faults#s0023 (LG YouTube error: date, network, reinstall) → 1; generic resets in unrelated iFixit guides → 0 (1 arguable).
- q-dev-043 (AC not cooling, no brand): fptshop-lg-ac-water-leak#s0004, #s0007 (dirty filter, low gas reduce cooling, in a leak article) → 1; could be 2. Six not-cooling sections with one cause and its fix → 2.
- q-dev-041: dmx-lg-tv-31-faults#s0023 → 0 (network only in passing). q-dev-040: ifixit-tv-no-sound#s0009 (update for a sound glitch) → 0; reading "trễ tiếng" kept. q-dev-044: card:air_conditioner:bad-smell#s0001 → 0.
### Batch 9 (q-dev-046, 047, 048, 049)
- q-dev-049 (sour smell): card:air_conditioner:not-cooling#s0002 (same filter and indoor-unit cleaning as bad-smell#s0001, never names smell) → 1; dmc-ac-water-leak#s0012 (periodic service removes mould) → 1; 0 defensible for both.
- q-dev-048 (burning smell, AC): iFixit fridge sections with a burnt relay or capacitor (ifixit-ref-not-cooling#s0015, ifixit-ref-compressor-not-running#s0011) → 0 (other device); fptshop-lg-ac-water-leak#s0003, #s0004 → 0 (no electrical-safety advice, unlike #s0009).
- q-dev-047 (AC clanking): fptshop-ref-loud sections (mechanical rattle on a fridge) → 0; still no grade-2 section.
- q-dev-046 (Daikin ECONO): generic weak-cooling cards → 0.
### Batch 10 (q-dev-050)
- q-dev-050: fptshop-daikin-ac-e5#s0001 (intro that ties a sudden stop to E5) → 1; 0 defensible. #s0004, #s0007 (one cause each, no fix) → 1.
- q-dev-050: rows of other Daikin codes (daikin-vn-error-codes#s0025 H3, #s0007 C4, #s0042 P4, #s0057 UA, #s0058 UH; dmx-daikin-ac-codes#s0003, no E5 row) → 0; H3 could be 1.
- q-dev-050: panasonic-vn-ac-not-cooling#s0007 (generic fixes, no self-shutoff) → 0; card:air_conditioner:not-cooling#s0004 (undersized unit, runs non-stop) → 0; 1 arguable for both.

## Pool extension 4 (2026-12-13, K4 runs; 72 pairs: 1 grade 2, 4 grade 1, 67 grade 0)

- q-dev-016 (TV turns itself off): card:television:red-light-blinking#s0005 (screen lights then goes off; backlight or inverter board) → 1, like dmc-sony-tv-codes#s0005; 2 or 0 both arguable.
- q-dev-030 (fridge sides hot): ifixit-ref-compressor-not-running#s0005 (failed condenser fan, compressor can overheat) → 1; the near-identical fan text without the overheating clause (compressor-running-not-cooling#s0007, fridge-warm-freezer-ok#s0008, not-cooling#s0010) → 0; card:refrigerator:not-cooling#s0003 (door seal) → 0.
- q-dev-024 (door locked): card:washer:no-power#s0002 (turn off child lock, door not named) → 1, like fptshop-lg-washer-top-codes#s0009.
- q-dev-021: card:washer:no-spin#s0004 (lid not closed or latch not detected, with fixes) → 2. q-dev-045: fptshop-panasonic-ac-not-cooling#s0003 (wrong mode, cause only) → 1.
- q-dev-018: ifixit-wm-shaking#s0016 (balance-ring leak) → 0. q-dev-028: ifixit-ref-door-not-closing#s0002 (levelling, icemaker leaks in passing) → 0. q-dev-025: ifixit-wm-locked#s0007 → 0.

### Pool extension 2026-12-18 (C1/C2 chunking, Q1/S1 filter runs; 216 pairs)
- q-dev-020: dmx-lg-tv-31-faults#s0010 (LG, generic "check cord and outlet", no brand in query) → 2; 1 defensible.
- q-dev-008: samsung-vn-ref-demo-mode#s0002 (steps to leave demo mode; OF OF only in the heading) → 1; 2 arguable.
- q-dev-015 and q-dev-017: samsung-vn-wm-emergency-drain#s0001 → 1 (drain and filter steps; never names SUD or a top loader).
- q-dev-027: samsung-vn-ref-not-working#s0005 (keep vents clear or ice forms) → 2; 1 defensible.
- q-dev-028: samsung-vn-ref-frost-leak#s0005 (blocked defrost drain, water leaks out, cleaning fix) → 2; 1 defensible.
- q-dev-029: panasonic-vn-ref-not-cooling#s0004 (dusty fan is noisy, clean it) → 1, like the iFixit noisy-fan section; 2 arguable.
- q-dev-035: fptshop-samsung-tv-sound-no-picture#s0007 (fix only: call service) → 1; 2 arguable under rule 1.
- q-dev-044: panasonic-vn-ac-not-cold-enough#s0012 (moss in the drain pipe) → 1 because LG is named (2 for the brand-less q-dev-019).
- q-dev-050: Daikin rows for other codes (C7, CA, EA, AH, A6, C9) → 0 under the other-code rule.

### Pool extension 2026-12-18 (K6 LLM-reranker runs; 113 pairs)
- q-dev-006: ifixit-ref-compressor-not-running#s0006 (defrost timer, in the compressor guide, no frost named) → 0; 1 defensible. The identical thermistor text in compressor-running-not-cooling#s0015 and freezer-ice-buildup#s0014 → 1 for both (rule 4).
- q-dev-027: dmc-ref-lower-not-cold#s0010 (defrost failure, parts named, call a technician) → 2; 1 arguable. ifixit-ref-freezer-ice-buildup#s0013 (defrost timer test) → 2, like #s0012. fptshop-ref-warm-leaking#s0016 (water pooling, light frost) → 1.
- q-dev-023: ifixit-wm-no-water#s0001 ("No Power" step) → 1; 0 defensible. ifixit-wm-no-water#s0002 (supply valves closed) → 2.
- q-dev-021: card:washer:not-draining#s0004 (water-level sensor or board, technician) → 1.
- q-dev-022: ifixit-wm-leaking#s0013 (clean the door seal, written for leaks) → 0; 1 defensible. The query still has no grade-2 section.
- q-dev-030: ifixit-ref-not-cooling#s0004 (heat sources, with a fix) → 1; the near-identical fridge-warm-freezer-ok#s0002 has no fix → 0.
- q-dev-042: samsung-vn-tv-turns-on#s0003 (factory-reset path in an unrelated page) → 1, like apps-no-internet#s0005; 0 defensible.
- q-dev-045: dmc-panasonic-ac-not-cooling#s0006 (filter cleaning only, the cause is in #s0002) → 1; 2 arguable.
- q-dev-047: QUIET-mode, hissing-gas and low-gas sections that mention noise in passing → 0. The query still has no grade-2 section.
- q-dev-048: card:air_conditioner:daikin-e5#s0003 (loose wiring, technician) → 0; 1 defensible.
- q-dev-050: dmx-daikin-ac-codes#s0002 (how to read Daikin codes) → 1, like fptshop-daikin-ac-codes#s0002.
- q-dev-032: card:refrigerator:ice-buildup#s0001 (door seal, never names the ice maker) → 0; 1 defensible.
