# Calibration (snapshot 2026-12-01)

Window: loans originated 2025-12-01 to 2026-12-01 (one row per loan, pari passu collapsed; SE and co-ops out).
Hurdles: DSCR (NCF) and debt yield (NOI) = 10th percentile; LTV = 90th percentile (lender's limit, pending decision). Medians shown beside them. Spread (fixed: coupon minus matched-term Treasury on the origination date, both monthly-pay basis) and cap rate (NOI / value at securitization) = medians.
Industrial and warehouse are one bucket (IN). Healthcare, other and missing types use ALL.

| Type | N | DSCR min (P10) | DSCR median | DY min (P10) | DY median | LTV max (P90) | LTV median | Spread | Cap rate | Source | Public cross-check |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ALL All property | 903 | 1.25x | 1.44x | 8.13% | 10.41% | 70.6% | 62.9% | 242 bp | 6.44% | all-property, 903 loans originated in the 12 months before 2026-12-01 | CBRE Q3 2026 (all CBRE-closed): DSCR 1.32x, DY 9.5%, commercial LTV 64.3% (press release; CBRE reports an average LTV, ours is a maximum); Trepp 2026 conduit: 1.89x, 13.20%, 58.5% |
| MF Multifamily | 279 | 1.22x | 1.33x | 7.72% | 8.97% | 73.0% | 66.4% | 227 bp | 5.92% | calibrated: 279 loans originated in the 12 months before 2026-12-01 | CBRE Q3 2026: MF LTV 66.3%, spread 167 bp; Trepp YTD Jul 2026 MF (all CMBS): DY 8.20%, LTV 68.4%, DSCR 1.33x; CRED iQ conduit MF LTV 62.0% |
| RT Retail | 128 | 1.30x | 1.58x | 9.39% | 11.44% | 69.5% | 61.8% | 251 bp | 7.03% | calibrated: 128 loans originated in the 12 months before 2026-12-01 | CBRE commercial spread 197 bp; Scotsman/Trepp retail DY 11.37%; CRED iQ retail LTV 47.8%, DY 20.3% |
| OF Office | 94 | 1.42x | 1.76x | 11.07% | 13.42% | 66.0% | 59.3% | 275 bp | 7.80% | calibrated: 94 loans originated in the 12 months before 2026-12-01 | CBRE Q3 2026 commercial spread 197 bp; Scotsman/Trepp 2026 office DY 10.11%; CRED iQ office LTV 49.5%, DSCR 1.94x |
| LO Lodging | 81 | 1.49x | 1.75x | 13.43% | 15.09% | 67.6% | 61.0% | 318 bp | 9.07% | calibrated: 81 loans originated in the 12 months before 2026-12-01 | CBRE commercial spread 197 bp; Trepp 2026 lodging DY 12.69% (scotsmanguide.com); CRED iQ balance-weighted hotel CMBS DY about 14.3% (globest.com, 2026-04-29) |
| MU Mixed use | 70 | 1.25x | 1.37x | 7.85% | 10.21% | 71.9% | 62.7% | 242 bp | 6.21% | calibrated: 70 loans originated in the 12 months before 2026-12-01 | CBRE commercial spread 197 bp (Q3 2026) |
| IN Industrial | 65 | 1.30x | 1.53x | 9.36% | 11.33% | 67.6% | 62.2% | 253 bp | 6.60% | calibrated: 65 loans originated in the 12 months before 2026-12-01 | CBRE commercial spread 197 bp (Q3 2026) |
| SS Self storage | 98 | 1.28x | 1.48x | 8.54% | 9.70% | 69.6% | 59.8% | 211 bp | 5.95% | calibrated: 98 loans originated in the 12 months before 2026-12-01 | CBRE commercial spread 197 bp (Q3 2026) |
| MH Manufactured housing | 70 | 1.30x | 1.36x | 8.28% | 9.41% | 68.0% | 63.8% | 237 bp | 5.73% | calibrated: 70 loans originated in the 12 months before 2026-12-01 | CBRE commercial spread 197 bp (Q3 2026) |

## Out-of-range flags for Nick

Review ranges: DSCR 1.10-1.60x, LTV 55-80%, debt yield 6-12% except lodging 9-16% (Trepp 2026 lodging DY 12.69%, scotsmanguide.com; CRED iQ hotel CMBS DY about 14.3%, globest.com 2026-04-29).

- none

Floating spreads: no floating-rate originations and no ARM margins in the filings, so floating structures use public bridge / CRE CLO spreads (rgr/defaults_sources.md).
Sources for cross-checks: rgr/defaults_sources.md (CBRE Q3 2026 capital markets report 2026-11-05; TreppTalk 2026-08-11; CRED iQ 2026-09-17; Scotsman Guide Jul 2026).
