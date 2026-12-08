# Stage 1 data gate

Snapshot: latest Schedule AL EX-102 per CMBS filing, EDGAR 2026 Q3-Q4 index; as-of 2026-12-01.

| Check | Result | Detail |
|---|---|---|
| Count within 2% of 12/2 pull: deals | PASS | 364.0 vs 364.0 after removing the seed's 8 depositor duplicate filings (+0.00%); vs raw seed 372 (-2.15%) |
| Count within 2% of 12/2 pull: loan rows | PASS | 27,538.0 vs 27,538.0 after removing the seed's 8 depositor duplicate filings (+0.00%); vs raw seed 28,103 (-2.01%) |
| Count within 2% of 12/2 pull: active rows | PASS | 15,461.0 vs 15,461.0 after removing the seed's 8 depositor duplicate filings (+0.00%); vs raw seed 15,776 (-2.00%) |
| Count within 2% of 12/2 pull: active balance $bn (trust pieces) | PASS | 284.7 vs 284.7 after removing the seed's 8 depositor duplicate filings (+0.00%); vs raw seed 290.3 (-1.93%) |
| Zero duplicate loans across deals (city|orig date|maturity date|rate; same name or note-style) | PASS | 0 duplicate keys; 16 other same-day matches are different properties with different names and NOI (listed below) |
| Pari passu: whole balance identical across each group's rows | PASS | 1,268 groups, 4,350 rows |
| Pari passu: whole balance >= sum of public pieces | PASS | all groups |
| Grand Canal Shoppes whole balance $766.8M +/- 1% (full year on 365/360; accepted by Nick 2026-12-03) | PASS | Grand Canal Shoppes: whole $766.8M, NOI $86.6M, 20 pieces |
| Aventura Mall: one consistent whole-loan view | PASS | Aventura Mall: whole $880.0M, NOI $186.7M, 19 pieces in 13 deals, view from Benchmark 2018-B7 Mortgage Trust |
| MGM Grand: one consistent whole-loan view | PASS | MGM Grand: whole $2,842.3M, NOI $557.0M, 16 pieces in 15 deals, view from BBCMS Mortgage Trust 2021-C10 |
| WL reported vs payment-implied debt service, 5th-95th pct within 0.97-1.03 | PASS | 5th 0.9973, 95th 1.0090, median 1.0000, N 7,936 |
| Blank property type < 3% of in-scope balance | PASS | 0.09% of in-scope whole-loan balance; sources: {'reported': 8702, 'from another piece of the same pari passu loan': 14, 'backfilled from first filing (same deal, asset)': 4, 'missing': 1} |
| Every in-scope loan has a test date | PASS | 0 missing |
| Every in-scope loan has a balloon or a named reason | PASS | 0 missing |

## Universe

| bucket            |   loans |   whole_bal_bn |   public_bal_bn |
|:------------------|--------:|---------------:|----------------:|
| distressed        |     807 |           34.4 |            26.8 |
| excluded          |    3658 |           77.2 |            61.5 |
| insufficient data |      58 |            1.6 |             1.6 |
| ranked            |    7856 |          253.9 |           194.9 |

Excluded by reason: {'full defeasance (X)': 1941, 'co-op (CH)': 794, "defeased (collateral renamed 'Defeased' by servicer)": 509, 'defeased Treasury collateral (SE)': 404, 'co-op (excluded like code CH)': 5, 'fully amortizes by the test date': 5}

Ranked by type: {'RT': 2036, 'MF': 1374, 'OF': 1246, 'SS': 884, 'LO': 777, 'MU': 599, 'IN': 526, 'MH': 217, 'OT': 101, 'WH': 86, 'HC': 8, 'ZZ': 2}

## Explanations

- Grand Canal Shoppes: the 12/2 figure ($752.4M) divided the reported annual debt service by one month's interest x 12; that month had 31 days, so it overstates annual interest by 31/30.42 = 1.9%. On a true annual Actual/360 basis (balance x rate x 365/360) the whole loan is $766.8M. This build keeps the 365/360 basis. Nick accepted $766.8M as the gate figure on 2026-12-03. All 15 pieces carry the same whole-loan view and NOI ($86.6M).

## Same-day matches reviewed (different properties, not duplicates)

| k                                            | deal                                                 | name                                 |   balance_public |          noi_ann |
|:---------------------------------------------|:-----------------------------------------------------|:-------------------------------------|-----------------:|-----------------:|
| FRESNO|2025-09-08|2030-09-06|0.0635          | Wells Fargo Commercial Mortgage Trust 2025-5C6       | Landing At Fancher Creek Apartments  |      4.6e+07     |      3.67857e+06 |
| LAS VEGAS|2019-10-30|2029-11-01|0.03391      | Wells Fargo Commercial Mortgage Trust 2020-C56       | SOLITUDE AT CENTENNIAL               |      3.55e+07    |      3.41218e+06 |
| CHARLOTTE|2019-12-06|2030-01-01|0.03455      | BANK 2020-BNK25                                      | SPRINGHILL SUITES - CHARLOTTE UPTOWN |      2.95e+07    |      4.18733e+06 |
| FRESNO|2025-09-08|2030-09-06|0.0635          | BBCMS Mortgage Trust 2025-5C38                       | ASCENT TOWNHOMES                     |      2.6e+07     |      2.18766e+06 |
| CHARLOTTE|2019-12-06|2030-01-01|0.03455      | BANK 2020-BNK26                                      | EMBASSY SUITES - CHARLOTTE           |      2.55e+07    |      2.82615e+06 |
| LAS VEGAS|2019-10-30|2029-11-01|0.03391      | CSAIL 2019-C18 Commercial Mortgage Trust             | The Sunstone Apartments              |      2.35e+07    |      2.27766e+06 |
| BROOKLYN|2021-10-28|2031-11-01|0.03662       | BBCMS Mortgage Trust 2022-C14                        | 26 Quincy Street                     |      2.32e+07    |    nan           |
| DALLAS|2017-06-30|2027-07-01|0.0416          | CITIGROUP COMMERCIAL MORTGAGE TRUST 2017-B1          | THE DORAL                            |      2.25225e+07 |      1.98302e+06 |
| BROOKLYN|2021-10-28|2031-11-01|0.03662       | BBCMS Mortgage Trust 2021-C12                        | 445 Vanderbilt                       |      2.2e+07     |      1.50095e+06 |
| ONTARIO|2017-02-10|2027-02-11|0.0499         | BANK 2017-BNK4                                       | EMPIRE TOWER I                       |      2.08792e+07 |      3.71234e+06 |
| AUSTIN|2023-08-16|2033-09-06|0.07419         | BBCMS Mortgage Trust 2023-C21                        | Residence Inn Austin Northwest       |      2.085e+07   |      2.10953e+06 |
| AUSTIN|2023-08-16|2033-09-06|0.07419         | BBCMS Mortgage Trust 2023-C22                        | TownePlace Suites Austin Northwest   |      1.9075e+07  |      1.52676e+06 |
| OAKLAND|2020-02-05|2030-02-06|0.0331         | Wells Fargo Commercial Mortgage Trust 2020-C56       | TELEGRAPH LOFTS                      |      1.88e+07    |      1.60981e+06 |
| MILWAUKEE|2024-10-18|2034-11-01|0.06789      | BMO 2025-C11 Mortgage Trust                          | Michigan & Mitchell                  |      1.81851e+07 |      1.84909e+06 |
| DALLAS|2017-06-30|2027-07-01|0.0416          | BANK 2017-BNK7                                       | MONTFORT VALLEY                      |      1.4625e+07  |      1.64375e+06 |
| ONTARIO|2019-12-10|2029-12-11|0.03772        | BANK 2020-BNK25                                      | WATERSIDE CENTER 3110                |      1.44511e+07 |      1.30651e+06 |
| ONTARIO|2019-12-10|2029-12-11|0.03772        | Wells Fargo Commercial Mortgage Trust 2020-C55       | WATERSIDE CENTER 3200                |      1.11496e+07 |      1.44175e+06 |
| MILWAUKEE|2024-10-18|2034-11-01|0.06789      | BBCMS Mortgage Trust 2025-C32                        | Merrill & Garden                     |      1.09867e+07 |      1.00775e+06 |
| SAN BERNARDINO|2016-10-11|2026-11-06|0.04269 | BBCMS Mortgage Trust 2017-C1                         | CASA DEL SOL (SIERRA SPRINGS)        |      8.97927e+06 |      2.46221e+06 |
| ONTARIO|2017-02-10|2027-02-11|0.0499         | Wells Fargo Commercial Mortgage Trust 2017-RB1       | EMPIRE TOWER II                      |      8.96064e+06 |      1.00083e+06 |
| OAKLAND|2020-02-05|2030-02-06|0.0331         | Wells Fargo Commercial Mortgage Trust 2020-C56       | EXCHANGE STUDIOS                     |      8.5e+06     | 656776           |
| FLORENCE|2019-11-22|2029-12-06|0.04369       | BBCMS Mortgage Trust 2022-C14                        | Comfort Suites - Florence            |      6.19925e+06 |    nan           |
| OAKLAND|2020-02-05|2030-02-06|0.0331         | CSAIL 2020-C19 Commercial Mortgage Trust             | 1080 Lofts                           |      5.4e+06     | 379805           |
| ALAMOGORDO|2020-03-02|2030-04-01|0.0418      | GS Mortgage Securities Trust 2020-GSA2               | Hampton Inn Alamogordo               |      4.5778e+06  |      1.79655e+06 |
| ALAMOGORDO|2020-03-02|2030-04-01|0.0418      | BBCMS Mortgage Trust 2021-C11                        | HOLIDAY INN EXPRESS ALAMOGORDO       |      4.5778e+06  |      1.24157e+06 |
| FLORENCE|2019-11-22|2029-12-06|0.04369       | UBS Commercial Mortgage Trust 2019-C18               | DAYS INN BY WYNDHAM - FLORENCE       |      3.88486e+06 | 641490           |
| SEATTLE|2025-08-05|2030-08-06|0.0685         | Wells Fargo Commercial Mortgage Trust 2025-5C6       | Lauren May Apartments                |      3.45e+06    | 365581           |
| SEATTLE|2025-08-05|2030-08-06|0.0685         | BMO 2025-5C12 Mortgage Trust                         | Kenneth Apartments                   |      2.685e+06   | 186924           |
| MANSFIELD|2022-03-24|2032-04-06|0.0528       | BBCMS Mortgage Trust 2022-C16                        | Cvs Fourth Street                    |      2.58966e+06 | 247383           |
| SAN BERNARDINO|2016-10-11|2026-11-06|0.04269 | Wells Fargo Commercial Mortgage Trust 2016-C37       | MOUNTAIN GATE                        |      2.28541e+06 | 459845           |
| MANSFIELD|2022-03-24|2032-04-06|0.0528       | Citigroup Commercial Mortgage Trust 2022-GC48        | CVS Ashland Road                     |      1.88975e+06 | 180536           |
| JERSEY CITY|2019-10-25|2029-11-01|0.0462     | JPMDB Commercial Mortgage Securities Trust 2019-COR6 | Jersey City Group 2                  |      3.22177e+07 |    nan           |
| JERSEY CITY|2019-10-25|2029-11-01|0.0462     | Benchmark 2019-B14 Mortgage Trust                    | 92-96 Highland Avenue                |      3.12227e+07 |    nan           |
| JERSEY CITY|2019-10-25|2029-11-01|0.0462     | Benchmark 2019-B14 Mortgage Trust                    | 3143-3149 Kennedy Boulevard          |      3.0307e+07  |    nan           |

Rate type (in scope): {'fixed': 8626, 'floating': 95}; ARD loans: 189; NOI source: {'reported': 7697, 'estimated': 955, 'not found': 69}
