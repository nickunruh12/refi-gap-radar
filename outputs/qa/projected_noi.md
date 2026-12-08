# Projected NOI basis: growth rates and results

Decided by Nick 2026-12-06. Projected basis = today's test NOI (and NCF, so the loan's own NCF / NOI ratio holds) grown from the snapshot date to the test date at the historical same-store NOI growth already in the data (hist_growth: median by type x CBSA with at least 10 loans, else type x state, else type national). The applied rate is winsorized at the 5th / 95th percentile within calibration type, using that snapshot's ranked loans only (within type, kept by Nick 2026-12-06). Negative growth is kept. Projected is the app default (Nick 2026-12-06); Flat basis = today's NOI held flat to the test date, the stress case. Growth tables leave out loans excluded from the screen. Hidden stress, stale value and NOI at risk use today's numbers on both bases; only refi-gap results change.

Growth is history, not a forecast: it is measured as recent NOI over the underwritten securitization NOI, which tends to be optimistic, so measured growth is biased down (conservative).

## Snapshot latest (as of 2026-12-01), 7,861 ranked loans

### Headline on each basis

|                       | Flat (stress)   | Projected (historical growth)   |
|:----------------------|:----------------|:--------------------------------|
| loans with a gap      | 3,811           | 3,419                           |
| total gap             | $32.93bn        | $32.50bn                        |
| balloons of gap loans | $140.8bn        | $130.9bn                        |
| band no gap           | 4,050           | 4,442                           |
| band 0-10%            | 1,338           | 1,169                           |
| band 10-25%           | 1,417           | 1,224                           |
| band over 25%         | 1,056           | 1,026                           |

Refi-gap flag: 3,317 on both bases, 494 flat only (projected growth closes the gap), 102 projected only (negative growth opens one).

Gap change from flat to projected by sign of the growth rate (gap floored at 0):

| growth_proj             |   loans |   gap change ($bn) |
|:------------------------|--------:|-------------------:|
| zero or positive growth |    6024 |              -2.3  |
| negative growth         |    1837 |               1.88 |

### Winsorizing bounds (5th / 95th percentile of the applied rate, within type, this snapshot's ranked loans)

| ctype   | lo     | hi    |
|:--------|:-------|:------|
| ALL     | 1.52%  | 2.16% |
| IN      | 1.97%  | 4.70% |
| LO      | -5.60% | 3.09% |
| MF      | -1.70% | 3.56% |
| MH      | 2.74%  | 5.73% |
| MU      | -0.55% | 2.11% |
| OF      | -2.21% | 1.48% |
| RT      | 0.08%  | 1.89% |
| SS      | -0.98% | 4.78% |

### Applied rate by type, before winsorizing (hist_growth)

|     |   loans | P5     | P25    | median   | P75    | P95   |
|:----|--------:|:-------|:-------|:---------|:-------|:------|
| ALL |     111 | 1.52%  | 1.52%  | 1.52%    | 1.73%  | 2.16% |
| IN  |     612 | 1.97%  | 2.11%  | 2.11%    | 2.49%  | 4.70% |
| LO  |     777 | -5.60% | -2.22% | -1.80%   | -0.62% | 3.09% |
| MF  |    1379 | -1.70% | 0.87%  | 0.89%    | 0.99%  | 3.56% |
| MH  |     217 | 2.74%  | 5.38%  | 5.38%    | 5.44%  | 5.73% |
| MU  |     599 | -0.55% | 0.36%  | 0.44%    | 0.55%  | 2.11% |
| OF  |    1246 | -2.21% | -1.33% | -0.78%   | 0.49%  | 1.48% |
| RT  |    2036 | 0.08%  | 0.50%  | 1.04%    | 1.46%  | 1.89% |
| SS  |     884 | -0.98% | 1.29%  | 2.55%    | 3.31%  | 4.78% |

### Applied rate by type, after winsorizing (growth_proj), with the NOI multiple (1+g)^years to the test date

|     |   loans |   clipped | P5     | P25    | median   | P75    | P95   |   years to test (median) |   multiple (median) |   multiple (min) |   multiple (max) |
|:----|--------:|----------:|:-------|:-------|:---------|:-------|:------|-------------------------:|--------------------:|-----------------:|-----------------:|
| ALL |     111 |         0 | 1.52%  | 1.52%  | 1.52%    | 1.73%  | 2.16% |                      3   |               1.05  |            1.003 |            1.156 |
| IN  |     612 |        29 | 1.97%  | 2.11%  | 2.11%    | 2.49%  | 4.70% |                      3.7 |               1.089 |            1     |            1.473 |
| LO  |     777 |        65 | -5.60% | -2.22% | -1.80%   | -0.62% | 3.09% |                      2.9 |               0.959 |            0.576 |            1.316 |
| MF  |    1379 |        97 | -1.70% | 0.87%  | 0.89%    | 0.99%  | 3.56% |                      3.3 |               1.03  |            0.864 |            1.323 |
| MH  |     217 |         0 | 2.74%  | 5.38%  | 5.38%    | 5.44%  | 5.73% |                      3.1 |               1.176 |            1.001 |            1.66  |
| MU  |     599 |        51 | -0.55% | 0.36%  | 0.44%    | 0.55%  | 2.11% |                      3.2 |               1.015 |            0.953 |            1.219 |
| OF  |    1246 |       109 | -2.21% | -1.33% | -0.78%   | 0.49%  | 1.48% |                      2.9 |               0.986 |            0.818 |            1.144 |
| RT  |    2036 |       156 | 0.08%  | 0.50%  | 1.04%    | 1.46%  | 1.89% |                      2.8 |               1.024 |            1     |            1.384 |
| SS  |     884 |        50 | -0.98% | 1.29%  | 2.55%    | 3.31%  | 4.78% |                      3.7 |               1.073 |            0.926 |            1.553 |

### Level the rate came from (loans)

| row_0   |   type national |   type x CBSA |   type x state |
|:--------|----------------:|--------------:|---------------:|
| ALL     |              70 |            18 |             23 |
| IN      |             287 |           144 |            181 |
| LO      |             134 |           259 |            384 |
| MF      |             216 |           655 |            508 |
| MH      |             146 |             0 |             71 |
| MU      |             128 |           362 |            109 |
| OF      |             127 |           840 |            279 |
| RT      |             238 |          1053 |            745 |
| SS      |             191 |           273 |            420 |

### Loan-level same-store growth measured in the filings (input to the medians)

Annualized growth of recent NOI over securitization NOI, loans with both at least one year apart.

|     |   loans | P5      | P25     | median   | P75   | P95    |
|:----|--------:|:--------|:--------|:---------|:------|:-------|
| ALL |      78 | -66.13% | -26.88% | 0.00%    | 2.82% | 8.79%  |
| IN  |     304 | -9.96%  | -0.58%  | 2.20%    | 5.21% | 10.30% |
| LO  |     855 | -20.41% | -6.70%  | -1.80%   | 2.19% | 10.29% |
| MF  |    1014 | -16.39% | -2.90%  | 0.86%    | 3.83% | 8.84%  |
| MH  |     223 | -6.05%  | 2.11%   | 5.66%    | 8.51% | 16.10% |
| MU  |     475 | -12.88% | -4.36%  | 0.54%    | 3.28% | 9.21%  |
| OF  |    1024 | -14.85% | -4.23%  | -0.54%   | 2.54% | 8.49%  |
| RT  |    1586 | -8.13%  | -1.05%  | 0.95%    | 3.00% | 7.89%  |
| SS  |     743 | -9.74%  | -1.50%  | 2.50%    | 5.34% | 10.21% |

### Types with a median applied rate outside -10% to +10%/yr

None.

### Largest gap increases on the projected basis ($M)

| name                                | ptype   | cbsa_title                                   | state    | test_date   | growth_proj   | hist_growth_level   |   gap |   gap_proj |   dgap |
|:------------------------------------|:--------|:---------------------------------------------|:---------|:------------|:--------------|:--------------------|------:|-----------:|-------:|
| Century Plaza Towers                | OF      | Los Angeles-Long Beach-Anaheim, CA           | CA       | 2029-11-09  | -1.33%        | type x CBSA         | 198.4 |      283.7 |   85.3 |
| 299 Park Avenue                     | OF      | New York-Newark-Jersey City, NY-NJ           | NY       | 2035-02-06  | -0.98%        | type x CBSA         |  85.3 |      156.3 |   71   |
| Atrium Hotel Portfolio 24 Pack      | LO      | nan                                          | Multiple | 2029-11-06  | -1.80%        | type national       | 502.4 |      544.3 |   41.8 |
| Rogers (bentonville) Embassy Suites | LO      | Fayetteville-Springdale-Rogers, AR           | AR       | 2029-11-06  | -1.80%        | type national       | 502.4 |      544.3 |   41.8 |
| Midtown Center                      | OF      | Washington-Arlington-Alexandria, DC-VA-MD-WV | DC       | 2033-09-30  | -0.78%        | type x CBSA         | 366.8 |      402.7 |   35.9 |
| PARK AVENUE PLAZA                   | OF      | nan                                          | NY       | 2031-11-05  | -1.71%        | type x state        |  64.9 |       97.1 |   32.2 |
| 1633 Broadway                       | OF      | New York-Newark-Jersey City, NY-NJ           | NY       | 2029-12-06  | -0.98%        | type x CBSA         |  72.5 |       99.4 |   27   |
| 47071 Bayside Parkway               | OF      | San Francisco-Oakland-Fremont, CA            | CA       | 2034-06-11  | -1.47%        | type x CBSA         |   6.6 |       31.3 |   24.7 |

### Odd: growth cells below -10%/yr

Loans excluded from the screen do not feed the growth tables (Nick 2026-12-06): 1042 such loans with both NOI figures left out (RT 266, MF 190, OF 148, LO 126, SS 102, MH 75, MU 62, IN 39, CH 24, WH 5, OT 4, HC 1).

- none

### New York 'other' (ALL x CBSA 35620), the cell co-ops used to drive

Median 1.73% from 10 loans; 60 Hudson: growth 1.73% (type x CBSA), gap flat $-469.9M, projected $-563.3M (negative = no gap).

## Snapshot 2023 (as of 2023-12-29), 6,608 ranked loans

### Headline on each basis

|                       | Flat (stress)   | Projected (historical growth)   |
|:----------------------|:----------------|:--------------------------------|
| loans with a gap      | 2,737           | 2,252                           |
| total gap             | $26.76bn        | $26.56bn                        |
| balloons of gap loans | $117.7bn        | $109.0bn                        |
| band no gap           | 3,870           | 4,355                           |
| band 0-10%            | 942             | 705                             |
| band 10-25%           | 1,032           | 833                             |
| band over 25%         | 763             | 714                             |

Refi-gap flag: 2,153 on both bases, 584 flat only (projected growth closes the gap), 99 projected only (negative growth opens one).

Gap change from flat to projected by sign of the growth rate (gap floored at 0):

| growth_proj             |   loans |   gap change ($bn) |
|:------------------------|--------:|-------------------:|
| zero or positive growth |    5157 |              -3.14 |
| negative growth         |    1451 |               2.95 |

### Winsorizing bounds (5th / 95th percentile of the applied rate, within type, this snapshot's ranked loans)

| ctype   | lo     | hi     |
|:--------|:-------|:-------|
| ALL     | 0.12%  | 0.71%  |
| IN      | -0.08% | 5.91%  |
| LO      | -4.63% | 4.42%  |
| MF      | -0.52% | 6.05%  |
| MH      | 3.50%  | 6.98%  |
| MU      | -0.92% | 2.29%  |
| OF      | -2.23% | 2.82%  |
| RT      | 0.07%  | 1.95%  |
| SS      | 1.82%  | 10.86% |

### Applied rate by type, before winsorizing (hist_growth)

|     |   loans | P5     | P25    | median   | P75    | P95    |
|:----|--------:|:-------|:-------|:---------|:-------|:-------|
| ALL |     113 | 0.12%  | 0.71%  | 0.71%    | 0.71%  | 0.71%  |
| IN  |     542 | -0.08% | 2.45%  | 2.45%    | 2.81%  | 5.91%  |
| LO  |     591 | -4.63% | -1.78% | -0.92%   | -0.32% | 4.42%  |
| MF  |     936 | -0.52% | 1.26%  | 1.90%    | 2.56%  | 6.05%  |
| MH  |     187 | 3.50%  | 4.82%  | 4.82%    | 4.82%  | 6.98%  |
| MU  |     460 | -0.92% | -0.92% | -0.56%   | 0.09%  | 2.29%  |
| OF  |    1201 | -2.23% | -1.30% | -0.17%   | 1.41%  | 2.82%  |
| RT  |    1880 | 0.07%  | 0.52%  | 0.86%    | 1.23%  | 1.95%  |
| SS  |     698 | 1.82%  | 4.85%  | 6.85%    | 7.67%  | 10.86% |

### Applied rate by type, after winsorizing (growth_proj), with the NOI multiple (1+g)^years to the test date

|     |   loans |   clipped | P5     | P25    | median   | P75    | P95    |   years to test (median) |   multiple (median) |   multiple (min) |   multiple (max) |
|:----|--------:|----------:|:-------|:-------|:---------|:-------|:-------|-------------------------:|--------------------:|-----------------:|-----------------:|
| ALL |     113 |         0 | 0.12%  | 0.71%  | 0.71%    | 0.71%  | 0.71%  |                      5.4 |               1.031 |            1.001 |            1.06  |
| IN  |     542 |        35 | -0.08% | 2.45%  | 2.45%    | 2.81%  | 5.82%  |                      5.8 |               1.16  |            0.992 |            1.737 |
| LO  |     591 |        49 | -4.63% | -1.78% | -0.92%   | -0.32% | 4.42%  |                      5   |               0.966 |            0.626 |            1.538 |
| MF  |     936 |        58 | -0.52% | 1.26%  | 1.90%    | 2.56%  | 6.05%  |                      5.9 |               1.1   |            0.95  |            1.744 |
| MH  |     187 |         0 | 3.50%  | 4.82%  | 4.82%    | 4.82%  | 6.98%  |                      5.2 |               1.284 |            1.024 |            1.714 |
| MU  |     460 |        40 | -0.92% | -0.92% | -0.56%   | 0.09%  | 2.29%  |                      5.4 |               0.976 |            0.906 |            1.241 |
| OF  |    1201 |        79 | -2.23% | -1.30% | -0.17%   | 1.41%  | 2.82%  |                      5.2 |               0.994 |            0.802 |            1.265 |
| RT  |    1880 |       147 | 0.07%  | 0.52%  | 0.86%    | 1.23%  | 1.95%  |                      5   |               1.043 |            1.001 |            1.211 |
| SS  |     698 |        37 | 1.82%  | 4.85%  | 6.85%    | 7.67%  | 10.86% |                      5.8 |               1.389 |            1.041 |            2.393 |

### Level the rate came from (loans)

| row_0   |   type national |   type x CBSA |   type x state |
|:--------|----------------:|--------------:|---------------:|
| ALL     |              89 |             0 |             24 |
| IN      |             222 |           117 |            203 |
| LO      |              95 |           166 |            330 |
| MF      |             136 |           404 |            396 |
| MH      |             116 |             0 |             71 |
| MU      |             119 |           266 |             75 |
| OF      |             122 |           797 |            282 |
| RT      |             240 |           970 |            670 |
| SS      |             175 |           198 |            325 |

### Loan-level same-store growth measured in the filings (input to the medians)

Annualized growth of recent NOI over securitization NOI, loans with both at least one year apart.

|     |   loans | P5      | P25    | median   | P75    | P95    |
|:----|--------:|:--------|:-------|:---------|:-------|:-------|
| ALL |      54 | -52.76% | -3.93% | 0.13%    | 2.52%  | 8.76%  |
| IN  |     304 | -6.64%  | -0.54% | 2.25%    | 5.96%  | 11.41% |
| LO  |     770 | -15.75% | -5.74% | -0.21%   | 4.46%  | 13.96% |
| MF  |     776 | -11.59% | -1.68% | 2.27%    | 5.58%  | 11.58% |
| MH  |     186 | -8.30%  | 1.13%  | 5.01%    | 8.83%  | 15.79% |
| MU  |     392 | -16.08% | -4.16% | 0.08%    | 3.04%  | 13.56% |
| OF  |     981 | -16.10% | -3.72% | -0.03%   | 3.17%  | 9.73%  |
| RT  |    1503 | -7.21%  | -1.35% | 0.87%    | 2.83%  | 7.88%  |
| SS  |     656 | -6.34%  | 2.40%  | 6.69%    | 10.87% | 19.34% |

### Types with a median applied rate outside -10% to +10%/yr

None.

### Largest gap increases on the projected basis ($M)

| name                  | ptype   | cbsa_title                         | state   | test_date   | growth_proj   | hist_growth_level   |   gap |   gap_proj |   dgap |
|:----------------------|:--------|:-----------------------------------|:--------|:------------|:--------------|:--------------------|------:|-----------:|-------:|
| Century Plaza Towers  | OF      | Los Angeles-Long Beach-Anaheim, CA | CA      | 2029-11-09  | -1.30%        | type x CBSA         | 187.7 |      352.5 |  164.9 |
| One Manhattan West    | OF      | New York-Newark-Jersey City, NY-NJ | NY      | 2027-09-06  | -1.89%        | type x CBSA         | 799.3 |      949.9 |  150.6 |
| 410 Tenth Avenue      | OF      | New York-Newark-Jersey City, NY-NJ | NY      | 2028-01-01  | -1.89%        | type x CBSA         | 608.8 |      739.8 |  131   |
| 30 Hudson Yards       | OF      | New York-Newark-Jersey City, NY-NJ | NY      | 2029-07-06  | -1.89%        | type x CBSA         | 313.5 |      436.7 |  123.2 |
| 55 HUDSON YARDS       | OF      | New York-Newark-Jersey City, NY-NJ | NY      | 2029-12-06  | -1.89%        | type x CBSA         | 275.9 |      380.2 |  104.3 |
| 26 Broadway           | OF      | New York-Newark-Jersey City, NY-NJ | NY      | 2032-02-06  | -1.89%        | type x CBSA         | 493.9 |      590.2 |   96.4 |
| PARK AVENUE PLAZA     | OF      | nan                                | NY      | 2031-11-05  | -2.23%        | type x state        |  38.4 |      106.7 |   68.3 |
| Pacific Design Center | OF      | Los Angeles-Long Beach-Anaheim, CA | CA      | 2033-02-06  | -1.30%        | type x CBSA         | 152.7 |      215.9 |   63.3 |

### Odd: growth cells below -10%/yr

Loans excluded from the screen do not feed the growth tables (Nick 2026-12-06): 802 such loans with both NOI figures left out (RT 254, OF 139, LO 113, MF 90, SS 75, MU 51, MH 34, IN 32, CH 8, OT 3, WH 2, HC 1).

- none

### New York 'other' (ALL x CBSA 35620), the cell co-ops used to drive

No cell (under 10 loans): falls back to type x state; 60 Hudson: growth 0.12% (type x state), gap flat $-418.0M, projected $-426.5M (negative = no gap).

