# Base case summary (forward curve, like-for-like refinance, calibrated hurdles), data as of 2026-12-01

- Ranked loans: 8,394; whole-loan balance $261.0bn.
- Loans with a refi gap: 4,043 (48%); total gap $35.7bn on $145.6bn of balloons.
- Gap loans with a test date by 2028-12-31: 979, total gap $9.8bn.
- Binding test on gap loans: DSCR 3,816, LTV 208, Debt yield 19.
- Median gap among gap loans: 15.0% of the balloon.
- With median hurdles instead (toggle 'Typical lender'): 5,701 loans with a gap (68%), total gap $55.8bn.
- Separate buckets: 831 already distressed, 16 insufficient data.

## By band

| band            |   loans |   balloon_bn |
|:----------------|--------:|-------------:|
| no gap          |    4345 |        111.8 |
| 0-10%           |    1396 |         40.5 |
| 10-25%          |    1464 |         44.2 |
| over 25%        |    1183 |         60.9 |
| fully amortizes |       6 |          0   |

## By property type

| ptype   |   loans |   with_gap |   gap_bn |
|:--------|--------:|-----------:|---------:|
| OF      |    1309 |        833 |     17.2 |
| MF      |    1469 |        803 |      4.4 |
| RT      |    2148 |        985 |      4   |
| LO      |     815 |        405 |      3.6 |
| MU      |     616 |        319 |      3.4 |
| IN      |     594 |        208 |      1.2 |
| SS      |     976 |        342 |      1   |
| OT      |     109 |         52 |      0.6 |
| WH      |      87 |         29 |      0.2 |
| MH      |     259 |         65 |      0.1 |
| HC      |       8 |          0 |      0   |
| ZZ      |       4 |          2 |      0   |

## Total gap / total balloon by current coupon

| rate   | gap / balloon   |
|:-------|:----------------|
| <3%    | 23.4%           |
| 3-4%   | 16.9%           |
| 4-5%   | 13.3%           |
| 5-6%   | 13.2%           |
| 6-7%   | 10.3%           |
| 7%+    | 7.4%            |

## Total gap / total balloon by origination year

|   orig_date | gap / balloon   |
|------------:|:----------------|
|        2016 | 10.8%           |
|        2017 | 13.4%           |
|        2018 | 11.0%           |
|        2019 | 16.3%           |
|        2020 | 19.1%           |
|        2021 | 19.5%           |
|        2022 | 17.0%           |
|        2023 | 5.9%            |
|        2024 | 11.1%           |
|        2025 | 10.5%           |
|        2026 | 13.9%           |
