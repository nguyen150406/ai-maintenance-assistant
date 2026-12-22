# MVP Device Coverage

- **Jira:** AMA-10 · **Owner:** Member 1 · **Reviewers:** whole team · **Status:** Accepted by project lead (2026-11-26) — final team review in the PR
- Kept in its own file (instead of a section of `requirements.md`) so AMA-10 and AMA-20 can be edited in parallel without merge conflicts. `requirements.md` links here.
- Source check: desk research on 2026-11-25 (web search). Links below were found in search results; representative models still have to be picked from the official Vietnamese support pages (section 6).

**Key principle:** many devices show no error code, so the assistant must diagnose from the user's free-text symptom description. A device is a good MVP choice when **symptom → cause → fix** knowledge is available, not only when it has error codes.

## 1. Selection criteria
| Criterion | Weight | How it is measured (score 1–5) |
|---|---|---|
| Symptom-based troubleshooting content available | 35% | Manual troubleshooting tables, official support articles (VI/EN), iFixit guides, reputable web articles — count and quality |
| Vietnamese-language sources | 10% | Official or reputable Vietnamese pages exist |
| Error codes (bonus, not required) | 10% | Device displays codes and code tables exist |
| Safety (5 = safest user-level fixes) | 20% | Hazard of the common user-level fixes (mains, refrigerant, high voltage, heat, water + electricity) |
| Team can access real devices | 10% | At least one member owns or can photograph the device (**to be confirmed by the team**) |
| Market relevance in Vietnam | 15% | Common in Vietnamese households |

Total = Σ(score × weight) / 5, out of 100. YouTube repair videos are **pending a team decision** and are not scored.

## 2. Coverage tiers
| Tier | Purpose | Depth |
|---|---|---|
| **Tier 1 — core** (4 categories) | Most test queries; model filtering, symptom and error-code queries, clarifying questions | 2–3 brands × 3–5 models, full sources |
| **Tier 2 — broad** (6–7 categories) | Corpus breadth, extra symptom queries, cross-category distractors | 1–2 brands × 1–3 models |
| **Tier 3 — safety / out-of-scope only** | Safety Gate and abstention tests | A few safety documents or none |

## 3. Evidence found per category (desk research)
| Category | Official sources found | Symptom sources (VN) | iFixit | Notes |
|---|---|---|---|---|
| Washing machine | Samsung VN support: [laundry solutions](https://www.samsung.com/vn/support/category/home-appliances/laundry/), [front-loader noise](https://ushl.samsung.com/vn/support/home-appliances/fl-washing-machine-noise), [machine stops](https://ushl.samsung.com/vn/support/home-appliances/wm-stop-immediately) | Many articles (e.g. [FPT Shop – Samsung noise](https://fptshop.com.vn/tin-tuc/dien-may/may-giat-samsung-co-tieng-keu-lon-184089), [Điện Máy Xanh – LG errors](https://www.dienmayxanh.com/kinh-nghiem-hay/loi-may-giat-lg-va-cach-khac-phuc-635708)) | [Guides hub](https://www.ifixit.com/Parts/Washing_Machine/Guides) (shaking, not draining, not spinning, leaking) | LG VN official page not surfaced in search — check lg.com/vn/support directly |
| Air conditioner | [Panasonic VN – AC not cooling](https://www.panasonic.com/vn/air-solutions/learn-more/may-lanh-khong-lanh.html) | Many articles (e.g. [FPT Shop – LG not cooling](https://fptshop.com.vn/tin-tuc/dien-may/may-lanh-lg-khong-mat-nguyen-nhan-va-cach-xu-ly-thich-hop-171795), [Điện Máy Xanh – Daikin codes](https://www.dienmayxanh.com/kinh-nghiem-hay/bang-tong-hop-ma-loi-tren-dieu-hoa-daikin-va-cach-1337825)) | Not checked | Daikin VN official code table not surfaced — check daikin.com.vn / manuals; same code can mean different faults across series |
| Refrigerator | Samsung VN model support pages with "not cooling" FAQs (e.g. [RT38CG6584B1SV](https://www.samsung.com/vn/support/model/RT38CG6584B1SV), [RT22FAJBDSA](https://www.samsung.com/vn/support/model/RT22FAJBDSA/SV/)) | Many articles | [Refrigerator troubleshooting](https://www.ifixit.com/Troubleshooting/Refrigerator), [compressor running but not cooling](https://www.ifixit.com/Wiki/Refrigerator_Compressor_Running_But_Not_Cooling) | Mostly symptom-based (few display codes) — good for symptom queries |
| Television | [Samsung VN TV & AV support](https://www.samsung.com/vn/support/category/tv-audio-video), [Device Care self-diagnosis](https://www.samsung.com/vn/support/tv-audio-video/how-to-use-the-device-care-on-my-samsung-smart-tv/) | Many articles (e.g. [FPT Shop – sound but no picture](https://fptshop.com.vn/tin-tuc/dien-may/tivi-samsung-co-tieng-ma-khong-co-hinh-171754)) | Not checked | User-level fixes are settings/source/reset; opening the casing is always escalation |
| Robot vacuum | [Roborock support](https://support.roborock.com/hc/en-us/sections/360007120351-Troubleshooting), [Xiaomi VN FAQ](https://www.mi.com/vn/support/faq/details/KA-588471/) (auto-translated) | Articles (e.g. [Điện Máy Xanh – Xiaomi errors](https://www.dienmayxanh.com/kinh-nghiem-hay/nhung-loi-thuong-gap-tren-robot-hut-bui-xiaomi-va-1198000)) | [Error message / flashing LEDs](https://www.ifixit.com/Troubleshooting/Robotic_Vacuum_Cleaner/Robot+Vacuum+Shows+an+Error+Message+or+Flashing+LEDs/647070) | Codes shown in the app; code meaning differs per model |
| RO water purifier | Not surfaced | Many articles for Karofi (e.g. [FPT Shop – error table](https://fptshop.com.vn/tin-tuc/dien-may/ma-loi-tren-may-loc-nuoc-karofi-160717), [leaks](https://fptshop.com.vn/tin-tuc/dien-may/may-loc-nuoc-karofi-bi-ro-nuoc-187433)) | Not checked | Vietnamese brands → Vietnamese content |
| Induction / infrared cooktop | Not surfaced | Articles (e.g. [Điện Máy Xanh – Kangaroo codes](https://www.dienmayxanh.com/vao-bep/tim-hieu-bang-ma-loi-bep-tu-kangaroo-va-cach-khac-phuc-hieu-19076), [FPT Shop – Sunhouse codes](https://fptshop.com.vn/tin-tuc/dien-may/ma-loi-bep-tu-sunhouse-186072)) | Not checked | **Sources disagree on E2/E3 meanings** — must be brand/model-scoped |
| Rice cooker / air fryer | Not surfaced | Articles (e.g. [FPT Shop – Sunhouse rice cooker codes](https://fptshop.com.vn/tin-tuc/dien-may/bang-ma-loi-noi-com-dien-sunhouse-155965)) | Not checked | |
| Electric fan | Not surfaced | Articles (e.g. [Điện Máy Xanh – fan problems](https://www.dienmayxanh.com/kinh-nghiem-hay/nguyen-nhan-va-cach-xu-ly-van-de-khi-quat-dien-bi-636836), [FPT Shop – ceiling fan](https://fptshop.com.vn/tin-tuc/dien-may/quat-tran-khong-quay-176280)) | Not checked | Many articles suggest replacing capacitors / opening the motor → technician-only |
| Electric water heater | Not surfaced | Articles for Ariston (e.g. [reset](https://fptshop.com.vn/tin-tuc/dien-may/cach-reset-may-nuoc-nong-ariston-209223), [not heating](https://fptshop.com.vn/tin-tuc/dien-may/binh-nong-lanh-ariston-khong-nong-182743), [current leakage](https://fptshop.com.vn/tin-tuc/dien-may/binh-nong-lanh-ariston-ro-dien-177918)) | Not checked | High hazard (water + electricity); some articles advise multimeter tests → must be blocked/escalated |

### Findings that affect the design
1. **Official Vietnamese symptom content exists but is uneven:** strong for Samsung VN, present for Panasonic VN and Xiaomi VN; LG VN and Daikin VN official pages did not surface and must be checked directly (or covered by PDF manuals).
2. **Reputable Vietnamese retailer articles** (FPT Shop, Điện Máy Xanh, Điện Máy Chợ Lớn, CellphoneS, Hoàng Hà, Meta) cover every category and most symptoms → the main volume of the Vietnamese symptom corpus. Copyrighted: index internally with citation, never redistribute; `trust_level` = medium.
3. **Sources contradict each other** for the same code across brands/series (cooktop E2/E3, Daikin A1) → motivates brand/model metadata filtering (RQ2) and source trust levels (RQ7).
4. **Some web articles give unsafe DIY advice** (multimeter tests on water heaters, replacing fan capacitors, refrigerant top-up) → the Safety Gate must also screen ingested content; procedures are tagged user-level vs technician-only (AMA-11, AMA-15).

## 4. Scoring (proposed — team to confirm, especially "Access")
| Candidate | Symptom (35) | VI (10) | Codes (10) | Safety (20) | Access (10) | Relevance (15) | **Total** |
|---|---|---|---|---|---|---|---|
| Washing machine | 5 | 5 | 5 | 4 | 5 | 5 | **96** |
| Air conditioner | 5 | 5 | 5 | 2 | 5 | 5 | **88** |
| Refrigerator | 5 | 4 | 3 | 3 | 5 | 5 | **86** |
| Television | 4 | 4 | 2 | 4 | 5 | 5 | **81** |
| RO water purifier | 4 | 5 | 3 | 4 | 3 | 4 | **78** |
| Robot vacuum | 4 | 3 | 4 | 5 | 3 | 3 | **77** |
| Induction / infrared cooktop | 4 | 4 | 4 | 2 | 4 | 4 | **72** |
| Rice cooker / air fryer | 3 | 4 | 3 | 3 | 5 | 5 | **72** |
| Electric fan | 3 | 4 | 1 | 3 | 5 | 5 | **68** |
| Electric water heater | 4 | 4 | 2 | 1 | 4 | 5 | **67** |
| Air purifier | 3 | 3 | 2 | 5 | 2 | 3 | **64** |
| Microwave oven | 3 | 3 | 1 | 1 | 4 | 4 | **53** |

## 5. Final MVP selection
| Tier | Category | Brands | Allowed guidance |
|---|---|---|---|
| **1** | Washing machine | Samsung, LG, Panasonic | User-level: load balance, levelling, shipping bolts, drain filter, inlet hose, error-code reset. Shock absorbers / bearings / board → technician |
| **1** | Air conditioner | Daikin, Panasonic, LG | User-level: mode/temperature, remote, filter cleaning, reading codes. Refrigerant, outdoor unit, board → technician |
| **1** | Refrigerator | Samsung, Panasonic, LG | User-level: settings, door seal, airflow, defrost, condenser dusting (unplugged). Sealed system, compressor → technician |
| **1** | Television | Samsung, LG, Sony | User-level: input source, cables, settings, self-diagnosis, reset. Never open the casing |
| **2** | RO water purifier | Karofi, Kangaroo | Filters, leaks at fittings, water pressure |
| **2** | Robot vacuum | Xiaomi, Roborock | Brushes, sensors, dock, app errors |
| **2** | Induction / infrared cooktop | Kangaroo, Sunhouse | Cookware, ventilation, overheating codes; internal repair → technician |
| **2** | Rice cooker / air fryer | Sunhouse, Philips | Usage, cleaning, codes |
| **2** | Electric fan | Panasonic, Senko | Cleaning, lubrication; capacitor / motor → technician |
| **2** | Electric water heater | Ariston | Reset, breaker/ELCB check only; everything internal → technician |
| **2** (added 2026-12-22) | Dishwasher, clothes dryer | Bosch, Electrolux, Toshiba, Samsung, LG, Candy | Filters, drain, loading, codes; heating element, motor, board → technician |
| **2** (added 2026-12-22) | Freezer, water dispenser, air cooler | Sanaky, Alaska, Hòa Phát, Karofi, Sunhouse | Settings, defrost, cleaning, water; refrigerant, compressor → technician |
| **2** (added 2026-12-22) | Air purifier, dehumidifier, vacuum cleaner | Sharp, Xiaomi, Daikin, Philips, Electrolux, Dyson, Bosch | Filters, tank, sensors, codes; a swollen battery → technician |
| **2** (added 2026-12-22) | Oven, pressure cooker, kettle, blender, range hood | Sunhouse, Bosch, Philips, Xiaomi | Usage, cleaning; heating element, motor, wiring → technician |
| **2** (added 2026-12-22) | Room heater, iron | Sunhouse, Philips | Usage, cleaning, placement; everything internal → technician |
| **3** | Light bulbs, switches, sockets, circuit breakers | — | Only "switch off and replace bulb of the same type" and "check/reset breaker"; wiring → electrician |
| **3** | Microwave oven (internal), gas appliances | — | Escalation-only test cases |

Representative models (3–5 per Tier 1 brand, 1–3 per Tier 2 brand) are chosen in AMA-23 from the official Vietnamese support pages, using **Vietnamese-market model codes**.

### 5.1 Rollout order
Tiers describe **depth of investment**, not strictly sequential phases.

| Step | Scope | Work | Purpose |
|---|---|---|---|
| 0 (Sprint 0) | Design only | AMA-10, 11, 14, 15, 16, 20 | Agree on scope, schema, FSM, safety policy, architecture. No collection yet |
| 1 | Tier 1 | Sources (AMA-23), symptom repair cards (AMA-33), test queries and qrels (AMA-62) | Build the end-to-end pipeline and run the core experiments RQ1–RQ4 on enough data |
| 2 | Tier 2 | A few official docs and articles per category, fewer cards and queries | Check breadth across device types and add evidence for RQ7 (multi-source vs manuals only) |
| — | Tier 3 | No document collection: safety rules and escalation test cases only, together with AMA-15 | Verify the system refuses or escalates instead of guiding hazardous repairs |

Two constraints from the start:
- **No Tier 1 hard-coding.** The data schema (AMA-11) and the pipeline are device-agnostic, so adding Tier 2 means adding data, not changing code.
- **The test collection (AMA-62) is not Tier 1 only.** Most queries target Tier 1, but it also includes some Tier 2 queries and out-of-scope queries to test abstention and escalation.

## 6. Not supported in MVP (future expansion)
| Category | Reason | Possible later? |
|---|---|---|
| Gas appliances (gas stove, gas water heater) | High hazard — escalation-only test cases | No |
| Mains wiring, circuit breakers, sockets (beyond Tier 3 guidance) | Electrical hazard | No |
| IT / networking (router, printer, laptop) | Different domain from household appliances | Yes |
| Industrial machinery, vehicles | Outside household scope | No |

Tier 1 is limited to four categories to keep collection, repair cards (AMA-33) and per-category test queries (AMA-62, about 25–35 each) deep enough for meaningful analysis. Television takes the 4th slot over robot vacuum because it is more common in Vietnamese households and its user-level boundary is clear (never open the casing). Robot vacuum stays in Tier 2 and can be promoted later if capacity allows.

## 7. Decisions
| Date | Decision |
|---|---|
| 2026-11-26 | Tier 1 = washing machine, air conditioner, refrigerator, television. Robot vacuum in Tier 2. Tier 2 and Tier 3 lists as in section 5. |
| 2026-12-22 | Tier 2 grows to 22 kinds of appliances, and every tier gets more brands: 26 kinds and 55 brands in total, from 685 sources. Counts per category: `data/README.md`; check of the search: `eval/results/kb2-more-appliances`. Tier 3 is unchanged: no documents. |

## 8. Follow-ups (not blocking AMA-10)
- Confirm "Access" scores: which member owns which device (for photos and real testing).
- Check LG VN and Daikin VN official support pages directly when building the source registry (AMA-23).
