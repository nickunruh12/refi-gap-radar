# Base case summary (forward curve, like-for-like refinance, calibrated hurdles), data as of 2026-12-01

- Ranked loans: 8,351; whole-loan balance $260.1bn.
- Loans with a refi gap: 3,955 (47%); total gap $33.5bn on $143.0bn of balloons.
- Gap loans with a test date by 2028-12-31: 968, total gap $9.6bn.
- Binding test on gap loans: DSCR 3,730, LTV 206, Debt yield 19.
- Median gap among gap loans: 14.5% of the balloon.
- With median hurdles instead (toggle 'Typical lender'): 5,615 loans with a gap (67%), total gap $53.4bn.
- Separate buckets: 831 already distressed, 58 insufficient data.

## By band

| band            |   loans |   balloon_bn |
|:----------------|--------:|-------------:|
| no gap          |    4390 |        113.5 |
| 0-10%           |    1397 |         41.5 |
| 10-25%          |    1467 |         43.7 |
| over 25%        |    1091 |         57.7 |
| fully amortizes |       6 |          0   |

## By property type

| ptype   |   loans |   with_gap |   gap_bn |
|:--------|--------:|-----------:|---------:|
| OF      |    1305 |        819 |     16.6 |
| MF      |    1458 |        786 |      4.1 |
| RT      |    2145 |        970 |      3.6 |
| LO      |     812 |        397 |      3.5 |
| MU      |     613 |        317 |      3   |
| IN      |     590 |        199 |      1   |
| SS      |     966 |        326 |      0.7 |
| OT      |     107 |         50 |      0.5 |
| WH      |      87 |         28 |      0.2 |
| MH      |     256 |         61 |      0.1 |
| HC      |       8 |          0 |      0   |
| ZZ      |       4 |          2 |      0   |

## Total gap / total balloon by current coupon

| rate   | gap / balloon   |
|:-------|:----------------|
| <3%    | 21.8%           |
| 3-4%   | 16.8%           |
| 4-5%   | 13.2%           |
| 5-6%   | 12.5%           |
| 6-7%   | 7.7%            |
| 7%+    | 6.6%            |

## Total gap / total balloon by origination year

|   orig_date | gap / balloon   |
|------------:|:----------------|
|        2016 | 10.9%           |
|        2017 | 13.3%           |
|        2018 | 10.7%           |
|        2019 | 16.2%           |
|        2020 | 18.2%           |
|        2021 | 18.8%           |
|        2022 | 16.7%           |
|        2023 | 5.6%            |
|        2024 | 10.6%           |
|        2025 | 10.1%           |
|        2026 | 5.7%            |
