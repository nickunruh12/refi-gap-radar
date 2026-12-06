# Base case summary (forward curve, like-for-like refinance, calibrated hurdles, Projected NOI basis), data as of 2026-12-01

Projected NOI basis (default): today's NOI grown to the test date at historical same-store growth by type and metro. Flat (stress) basis, today's NOI held flat: 3,952 loans with a gap (47%), total gap $33.4bn on $142.9bn of balloons.

- Ranked loans: 8,351; whole-loan balance $260.1bn.
- Loans with a refi gap: 3,551 (43%); total gap $32.9bn on $132.9bn of balloons.
- Gap loans with a test date by 2028-12-31: 939, total gap $9.6bn.
- Binding test on gap loans: DSCR 3,328, LTV 197, None: cash flow can't support any debt 22, Debt yield 4.
- Median gap among gap loans: 15.4% of the balloon.
- With median hurdles instead (toggle 'Typical lender'): 5,224 loans with a gap (63%), total gap $51.7bn.
- Separate buckets: 831 already distressed, 58 insufficient data.

## By band

| band            |   loans |   balloon_bn |
|:----------------|--------:|-------------:|
| no gap          |    4794 |        123.6 |
| 0-10%           |    1218 |         32   |
| 10-25%          |    1274 |         44.5 |
| over 25%        |    1059 |         56.4 |
| fully amortizes |       6 |          0   |

## By property type

| ptype   |   loans |   with_gap |   gap_bn |
|:--------|--------:|-----------:|---------:|
| OF      |    1305 |        824 |     17.5 |
| LO      |     812 |        455 |      4.1 |
| MF      |    1458 |        717 |      3.7 |
| RT      |    2145 |        851 |      3.1 |
| MU      |     613 |        297 |      2.8 |
| IN      |     590 |        119 |      0.6 |
| SS      |     966 |        208 |      0.5 |
| OT      |     107 |         44 |      0.4 |
| MH      |     256 |         19 |      0.1 |
| WH      |      87 |         16 |      0.1 |
| HC      |       8 |          0 |      0   |
| ZZ      |       4 |          1 |      0   |

## Total gap / total balloon by current coupon

| rate   | gap / balloon   |
|:-------|:----------------|
| <3%    | 23.0%           |
| 3-4%   | 16.4%           |
| 4-5%   | 12.8%           |
| 5-6%   | 12.2%           |
| 6-7%   | 7.1%            |
| 7%+    | 7.1%            |

## Total gap / total balloon by origination year

|   orig_date | gap / balloon   |
|------------:|:----------------|
|        2016 | 10.9%           |
|        2017 | 13.2%           |
|        2018 | 10.4%           |
|        2019 | 16.5%           |
|        2020 | 18.3%           |
|        2021 | 18.0%           |
|        2022 | 15.8%           |
|        2023 | 5.6%            |
|        2024 | 10.5%           |
|        2025 | 9.7%            |
|        2026 | 5.1%            |
