# MVP Device Coverage

- **Jira:** AMA-10 · **Owner:** Member 1 · **Reviewers:** whole team · **Status:** Draft
- Kept in its own file (instead of a section of `requirements.md`) so AMA-10 and AMA-20 can be edited in parallel without merge conflicts. `requirements.md` links here.

> Fill each section, then delete the `> TODO` lines. Every claim about source availability needs a link.

**Key principle:** many devices show no error code, so the assistant must diagnose from the user's free-text symptom description. A device is a good MVP choice when **symptom → cause → fix** knowledge is available, not only when it has error codes.

## 1. Selection criteria
| Criterion | Weight | How it is measured (score 1–5) |
|---|---|---|
| Symptom-based troubleshooting content available | 35% | Manual troubleshooting tables, official support articles (VI/EN), iFixit guides, reputable web articles — count and quality, with links |
| Vietnamese-language sources | 10% | Official VN manuals / support pages exist |
| Error codes (bonus, not required) | 10% | Device displays codes and an official code table exists |
| Safety risk (lower is better for Tier 1) | 20% | Hazard of the common user-level fixes (mains, refrigerant, high voltage, heat, water + electricity) |
| Team can access real devices | 10% | At least one member owns or can photograph the device |
| Market relevance in Vietnam | 15% | Common in Vietnamese households |

YouTube repair videos: **pending a team decision**. Note in the table whether good videos exist, but do not score them yet.

## 2. Coverage tiers
| Tier | Purpose | Depth |
|---|---|---|
| **Tier 1 — core** (3–4 categories) | Most test queries; model filtering, symptom and error-code queries, clarifying questions | 2–3 brands × 3–5 models, full sources |
| **Tier 2 — broad** (6–8 categories) | Corpus breadth, extra symptom queries, cross-category distractors | 1–2 brands × 1–3 models |
| **Tier 3 — safety / out-of-scope only** | Safety Gate and abstention tests | A few safety documents or none |

## 3. Candidate long list
| Group | Category | Candidate brands (VN) | Error codes? | Hazard | Symptom sources (links) | Videos exist? | Proposed tier |
|---|---|---|---|---|---|---|---|
| Cooling / air | Air conditioner | > TODO (e.g. Daikin, Panasonic, LG, Samsung, Casper) | Yes | High | | | > TODO |
| | Electric fan | > TODO (e.g. Panasonic, Senko, Asia, KDK) | No | Low–Med | | | |
| | Air purifier / dehumidifier | > TODO | Some | Low | | | |
| Laundry / cleaning | Washing machine | > TODO (e.g. LG, Samsung, Panasonic, Electrolux, Toshiba, AQUA) | Yes | Low–Med | | | |
| | Robot vacuum | > TODO (e.g. Xiaomi, Roborock, Ecovacs, Dreame) | Yes | Low | | | |
| | Clothes dryer / dishwasher | > TODO | Yes | Med | | | |
| Kitchen | Refrigerator | > TODO (e.g. Samsung, LG, Panasonic, Toshiba, Hitachi) | Some | Med | | | |
| | Induction / infrared cooktop | > TODO (e.g. Kangaroo, Sunhouse, Electrolux, Bosch) | Yes | Med–High | | | |
| | Rice cooker / air fryer | > TODO | Some | Med | | | |
| | Microwave oven | > TODO | Few | Very high (casing) | | | |
| Water | Electric water heater | > TODO (e.g. Ariston, Ferroli, Rossi) | Some | High | | | |
| | RO water purifier | > TODO (e.g. Karofi, Kangaroo) | Some | Low | | | |
| Electronics | Television | > TODO (e.g. Samsung, LG, Sony, TCL) | Few | Low (never open casing) | | | |
| | Wi-Fi router | > TODO | Indicator lights | Low | | | |
| Lighting / mains | Light bulb, switch, socket, circuit breaker | — | No | Very high (mains wiring) | | | Tier 3 |

## 4. Scoring
| Candidate | Symptom content (35) | VI sources (10) | Codes (10) | Safety (20) | Access (10) | Relevance (15) | Total |
|---|---|---|---|---|---|---|---|
| > TODO | | | | | | | |

## 5. Final MVP selection
> TODO: Tier 1 (3–4 categories) and Tier 2 (6–8 categories), with brands, representative models (Vietnamese-market model codes), at least one official source and one symptom-based source each.

## 6. Not supported in MVP (future expansion)
| Category | Reason | Possible later? |
|---|---|---|
| Gas appliances (gas stove, gas water heater) | High hazard — escalation-only test cases | No |
| Mains wiring, circuit breakers, sockets | Electrical hazard — only "reset breaker / call electrician" guidance | No |
| Industrial machinery, vehicles | Outside household scope | > TODO |
