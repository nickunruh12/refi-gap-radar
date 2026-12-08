# Base case summary (forward curve, like-for-like refinance, calibrated hurdles, Projected NOI basis), data as of 2026-12-01

Projected NOI basis (default): today's NOI grown to the test date at historical same-store growth by type and metro. Flat (stress) basis, today's NOI held flat: 3,811 loans with a gap (48%), total gap $32.9bn on $140.8bn of balloons.

- Ranked loans: 7,861; whole-loan balance $254.0bn.
- Loans with a refi gap: 3,419 (43%); total gap $32.5bn on $130.9bn of balloons.
- Gap loans with a test date by 2028-12-31: 852, total gap $9.4bn.
- Binding test on gap loans: DSCR 3,199, LTV 194, None: cash flow can't support any debt 22, Debt yield 4.
- Median gap among gap loans: 15.4% of the balloon.
- With median hurdles instead (toggle 'Typical lender'): 4,975 loans with a gap (63%), total gap $50.9bn.
- Separate buckets: 807 already distressed, 58 insufficient data.

## By band

| band            |   loans |   balloon_bn |
|:----------------|--------:|-------------:|
| no gap          |    4442 |        119.9 |
| 0-10%           |    1169 |         31.2 |
| 10-25%          |    1224 |         43.9 |
| over 25%        |    1026 |         55.8 |
| fully amortizes |     nan |        nan   |

## By property type

| ptype   |   loans |   with_gap |   gap_bn |
|:--------|--------:|-----------:|---------:|
| OF      |    1246 |        779 |     17.3 |
| LO      |     777 |        436 |      4   |
| MF      |    1379 |        700 |      3.7 |
| RT      |    2036 |        830 |      3.1 |
| MU      |     599 |        292 |      2.8 |
| IN      |     526 |        109 |      0.6 |
| SS      |     884 |        199 |      0.5 |
| OT      |     101 |         43 |      0.4 |
| WH      |      86 |         16 |      0.1 |
| HC      |       8 |          0 |      0   |
| MH      |     217 |         14 |      0   |
| ZZ      |       2 |          1 |      0   |

## Total gap / total balloon by current coupon

| rate   | gap / balloon   |
|:-------|:----------------|
| <3%    | 23.0%           |
| 3-4%   | 16.5%           |
| 4-5%   | 13.3%           |
| 5-6%   | 12.4%           |
| 6-7%   | 7.1%            |
| 7%+    | 7.0%            |

## Total gap / total balloon by origination year

|   orig_date | gap / balloon   |
|------------:|:----------------|
|        2016 | 10.5%           |
|        2017 | 14.0%           |
|        2018 | 10.7%           |
|        2019 | 16.7%           |
|        2020 | 18.3%           |
|        2021 | 18.1%           |
|        2022 | 15.8%           |
|        2023 | 5.6%            |
|        2024 | 10.5%           |
|        2025 | 9.7%            |
|        2026 | 5.1%            |
