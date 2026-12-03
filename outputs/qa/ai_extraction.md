# AI features: live test, 2026-12-03

Model `claude-sonnet-5-5` (server-side refusal fallback on; it never triggered). Script: `scripts/qa_ai.py`; raw responses with usage fields: `data/interim/ai_test_raw.json` (not committed: data/interim is gitignored). Cost = API usage fields x the published Sonnet 5.5 price ($2 per 1M input tokens, $10 per 1M output; Claude API reference pricing table, cached 2026-11-03). No prompt caching was used.

## 1. Document extraction

Document: `09_1020_Kenilworth_Cleveland_OH_OM.pdf` from `../OMs.zip` (copied to `data/raw/oms/`; the original zip is untouched). 30-page Cushman & Wakefield | CRESCO offering memorandum for a 6-unit multifamily property. I chose it because it is the only full OM in the zip that is not password-protected, so I could read its text locally to check every value. The Walgreens and Hajoca OMs are encrypted.

**Error found and fixed.** The first live call failed with HTTP 400: "The compiled grammar is too large, which would cause performance issues." The schema had one object per field (22 objects). It now asks for one list of `{field, value, document, page, quote}` items, and `rgr/ai.py` turns that list back into the per-field shape the Private loan screen already uses. Test: `tests/test_app_logic.py::test_extract_parses_json_and_handles_refusal`.

Extracted vs correct (correct = my reading of the PDF text, page given):

| Field | Extracted | Page / quote returned | Correct | Match |
|---|---|---|---|---|
| Property name | 1020 Kenilworth | p1 "1020 KENILWORTH" | 1020 Kenilworth (p1) | yes |
| Address | 1020 Kenilworth Avenue | p6 "Address 1020 Kenilworth Avenue" | same (p6) | yes |
| City / state / zip | Cleveland / OH / 44113 | p1 "1020 Kenilworth Avenue, Cleveland, Ohio 44113" | same (p1) | yes |
| Property type | MF | p4 "a 6-unit multifamily property" | MF (p4) | yes |
| NRA (SF) | 4,770; alternative 5,000 (p21) | p6 "Building SF 4,770 SF" | 4,770 on p6; the p21 rent roll totals 5,000 SF. The OM conflicts with itself, and the tool showed both | yes |
| Units | 6 | p6 "Units Six (6)" | 6 (p6) | yes |
| Total revenue | 104,400; alternative 112,860 | p22 "Total Operating Income $104,400 ... $112,860" | $104,400 rent roll annualized; $112,860 Year 1 pro forma EGI (p22) | yes (both shown) |
| NOI candidate 1 | 64,180, kind "other", 12 months | p22 "Net Operating Income $64,180 ..." | $64,180, rent roll annualized. This is not a trailing actual, so "other" is the right label | yes |
| NOI candidate 2 | 81,217, kind "OM pro forma" | p22 same line | $81,217 Year 1 pro forma | yes |
| Loan terms (13 fields: dates, balances, coupon, rate type, spread, term, IO, amortization, ARD) | not found | none | the OM has no loan terms | yes (none invented) |
| Appraised value | not found | none | no price or value in the OM | yes |
| Other debt at maturity | not found | none | none | yes |
| Tenants | none | none | residential units only; no commercial rent roll | yes |

Result: 22 of 22 fields correct, including 15 correctly returned as "not found". Both NOI figures were found and labeled correctly, so the Private loan screen would require explicit acceptance before using the $81,217 pro forma figure. One conflict the schema has no field for: year built is 1900 on p6 and 1885 on p27.

Usage and cost (one call): 57,116 input tokens, 1,448 output tokens, 17.1 s. **$0.13 per document** (30 pages). Input tokens scale with page count, so a 100-page OM would cost roughly $0.40 (estimated, not measured).

## 2. Query box (5 questions, run twice)

| Question | Filters applied (second run) | Correct? | Cost |
|---|---|---|---|
| 2021 multifamily loans in Texas maturing before 2029 | type MF; state TX; vintage 2021-2021; test date to 2028-12 | yes | $0.0069 |
| office loans over $50M with hidden stress | type OF; balance >= $50M; flag Hidden stress | yes | $0.0069 |
| retail loans in the New York metro with a refi gap over 25% of the balloon | type RT; CBSA contains "New York"; band over 25%; **deal contains " nu ll"** | first run yes; second run no (fixed) | $0.0088 |
| hotel loans maturing in the next 24 months with stale value | type LO; test date 2026-12 to 2028-12; flag Stale value | yes | $0.0069 |
| loans whose sponsor is Blackstone | none. Reply: "The screen has no sponsor or borrower field. Deal or issuer name is the closest filter, and that isn't the same thing as the sponsor." | yes (changed nothing) | $0.0036 |

**Error found and fixed.** On the second run the model returned the text " nu ll" as the deal filter instead of leaving it empty. That would have emptied the screen. `rgr/ai.py` now drops blank or null-like text values (`_clean`), with a test: `tests/test_app_logic.py::test_query_drops_null_like_text`. The screen also always shows the filters it applied, so a bad mapping is visible.

Usage per question: about 1,450-1,465 input tokens and 55-585 output tokens, 1.7-7.4 s. **Average $0.0066 per query** (second run).

## Total spent on this test

About $0.20: two query runs (10 questions, about $0.07) plus one successful extraction ($0.13). The failed 400 call is not billed.
