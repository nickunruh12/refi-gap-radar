# Public sources for defaults not calibrated from Schedule AL

Researched 2026-12-02 (web, via Exa search). Each value: source URL, as-of date, quoted line. Public web only; no licensed data.
Calibrated defaults (conduit spreads, DSCR / debt yield / LTV hurdles, cap rates) come from the filings themselves: see outputs/qa/calibration.md.

## Floating bridge (3-year floating structure)
| Metric | Value used | Type | Source | As-of | Quote |
|---|---|---|---|---|---|
| Spread over SOFR | 2.75% | Multifamily | https://piccardfinancial.com/insights/commercial-loan-quotes-summer-2026 | pub. 2026-08-25 (quotes May-Jul 2026) | "Floating bridge and lease-up, multifamily \| 50 \| SOFR + 2.75% (2.50 to 2.98) \| 6.40% \| 75%" |
| Spread over SOFR | 2.70% | Industrial / warehouse | same | same | "Floating bridge and lease-up, industrial \| 18 \| SOFR + 2.70% ... \| 66%" |
| Spread over SOFR | 4.70% | Office (8 quotes, directional) | same | same | "Floating bridge and lease-up, office \| 8 \| SOFR + 4.70% ... \| 70%" |
| Spread over SOFR | 4.25% | Lodging (7 quotes, directional) | same | same | "Floating bridge and lease-up, hotel \| 7 \| SOFR + 4.25% ... \| 63%" |
| Spread over SOFR | 3.03% | All other types (CRE CLO weighted average) | https://commercialobserver.com/2026/07/multifamily-cre-clo-collateral-cred-iq/ | 2026-07-27 | "weighted-average spread of 303 basis points over the [SOFR]" |
| Max LTV | 75% MF, 66% industrial, 70% office, 63% lodging, 70% other | by type | piccard (above) | 2026-08-25 | "Bridge loans ran a median 70% of as-is value" |
| Min debt yield | 7.5% MF, 8.8% industrial, 12.5% office, 12.0% lodging; other types use the conduit calibrated value | by type | piccard (above) | 2026-08-25 | "median stabilized debt yields of 12.5% on office and 12% on hotels, against 7.5% for apartments and 8.8% for industrial" |
| Amortization | Full-term interest-only | all | commercialobserver (above) | 2026-07-27 | "95% full-term interest-only" |
| Term | 3 years (24-36 months) | MF, industrial | https://www.clscre.com/research/lender-pricing-report-q2-2026-mid.html | 2026-05-28 | "Light value-add multifamily ... 70 to 75% \| 24 to 36 months" |
| DSCR | No public bridge DSCR found: the tool applies the conduit calibrated DSCR (labeled) | | | | |

## Agency fixed (multifamily only)
| Metric | Value used | Source | As-of | Quote |
|---|---|---|---|---|
| Min DSCR | 1.25x | https://multifamily.fanniemae.com/financing-options/conventional-properties-term-sheet | page undated, read 2026-12-02 | "Maximum LTV 80%. Minimum DSCR 1.25x." |
| Max LTV | 80% | same | same | same |
| Amortization | 30 years; DSCR sized on the amortizing payment even with IO | https://mfguide.fanniemae.com/fnmf-pdf/download/10786 | guide effective 2026-11-16 | "For a Mortgage Loan with an interest only period, you must use the same level debt service payment, including amortization" |
| Freddie cross-check | > 7-year term: 1.25x / 80% amortizing | https://mf.freddiemac.com/docs/product/fixed_rate.pdf | term sheet 4/26 | "> 7-Year Term 1.25x 80% 1.25x 70%" |
| 10-year spread over Treasury | 1.45% (midpoint of Fannie 130-160 bp at 80% / 1.25x) | https://www.northmarq.com/insights/rates-spreads | 2026-11-29 | "10-Year \| 80% \| 1.25 \| 130 - 160 \| 6.24% - 6.54%" |
| Spread cross-check | Freddie 115-135 bp; CLS broker average +168 bp | northmarq (above); clscre (above) | 2026-11-29; 2026-05-28 | "10-Year \| 80% \| 1.25 \| 115 - 135"; "+168 bps avg" |
| Debt yield | No agency debt-yield hurdle found: agency structure sizes on DSCR and LTV only (debt yield test switched off) | | | |

## Reserves for the private path (NOI to NCF)
Source: S&P Global Ratings CMBS criteria, https://www.spglobal.com/ratings/en/regulatory/article/-/view/type/HTML/id/3448479 (2025-08-21, republished 2025-09-26). Value used = low end of the range unless noted.
| Type | Default | Quote |
|---|---|---|
| Multifamily, manufactured housing | $300 / unit / year | "Multifamily \| $300-$350/unit" |
| Office | $0.35 / SF / year | "CBD properties \| $0.35-0.40/sq. ft." (suburban $0.30-0.35) |
| Retail, mixed use | $0.20 / SF / year | "All retail properties except malls and lifestyle centers \| $0.20/sq. ft." |
| Industrial / warehouse | $0.15 / SF / year | "All industrial \| $0.15/sq. ft." |
| Lodging | 4% of total revenue | "Full service \| 4%-5% of total revenue" |
| Self storage | $0.15 / SF / year | "Self-storage \| $0.15/sq. ft." |
| Healthcare, other | $0.25 / SF / year (estimated: midpoint of the S&P commercial range; no type-specific line found) | |
Cross-check: Fitch multiborrower CMBS criteria (effective 2026-01-30): "the typical minimum amount is $300 per unit for multifamily or $0.15psf-$0.30psf for commercial properties, and 5% of revenue for hotels". TI/LC reserves not included (no public $/SF found): NCF on the private path is before TI/LC, labeled.

## Cross-checks shown beside calibrated defaults
| Source | Figure | URL | As-of | Quote |
|---|---|---|---|---|
| CBRE Lending Momentum (Q3 2026 capital markets report) | Spreads: commercial 197 bp, multifamily 167 bp over matching Treasury (5-10 yr fixed permanent) | https://www.cbre.com/insights/figures/q3-2026-us-capital-markets-report | 2026-11-05 | "Commercial mortgage spreads narrowed by 24 basis points ... to 197 bps, while multifamily spreads tightened by 7 bps to 167 bps" |
| same | LTV commercial 59.3%, multifamily 66.3%; DSCR 1.32x; debt yield 9.5% | same | 2026-11-05 | "Commercial loan-to-value (LTV) ratios averaged 59.3% in Q3 ... multifamily LTVs fell to 66.3%"; "The debt service coverage ratio eased to 1.32 from 1.38, while the debt yield fell to 9.5% from 9.9%" |
| CBRE press release (conflicts with report) | Commercial LTV 64.3% | https://www.cbre.com/press-releases/commercial-real-estate-lending-market-in-transition-q3-2026 | 2026-11-09 | "Commercial loan-to-value ratios averaged 64.3% in Q3 2026, down from 66.9%" |
| Trepp (TreppTalk, public blog) | 2026 conduit book: LTV 58.5%, debt yield 13.20%, DSCR 1.89x; multifamily all CMBS: DY 8.20%, LTV 68.4%, DSCR 1.33x | https://www.trepp.com/trepptalk/office-deals-led-cmbs-growth-through-july-2026 | 2026-08-11 | "the conduit channel underwrote ... at a lower 58.5% LTV, a wider 13.20% debt yield, and a higher 1.89x DSCR"; "multifamily arrived with the thinnest debt yield of any major type at 8.20%" |
| CRED iQ conduit (Jun-Aug 2026) | MF LTV 62.0%; office LTV 49.5% / DSCR 1.94x; retail LTV 47.8% / DY 20.3%; hotel DY 22.4% | https://cred-iq.com/blog/2026/09/17/ (state of conduit CMBS) | 2026-09-17 | "Retail's LTV fell 10.2 points, to 47.8%, while its debt yield jumped 8.1 points, to 20.3%" |
| Scotsman Guide quoting Trepp (vault page) | 2026 YTD DY: lodging 12.69%, retail 11.37%, office 10.11% | https://www.scotsmanguide.com/news/cmbs-issuance-passes-76-billion-in-the-first-seven-months-of-2026/ | Jul 2026 | (from CRE Vault refi-gap-radar page) |

Caveat shown in the app: forward curves are market-implied expectations including a term premium, not forecasts; Chatham notes the forward curve "has historically been a poor predictor of actual future rates" (cf.com/insights/interest-rate-cap-payout-mechanics, per the CRE Vault page).
