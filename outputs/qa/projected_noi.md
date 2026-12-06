# Projected NOI basis: growth rates and results

Decided by Nick 2026-12-06. Projected basis = today's test NOI (and NCF, so the loan's own NCF / NOI ratio holds) grown from the snapshot date to the test date at the historical same-store NOI growth already in the data (hist_growth: median by type x CBSA with at least 10 loans, else type x state, else type national). The applied rate is winsorized at the 5th / 95th percentile within calibration type, using that snapshot's ranked loans only (within type, kept by Nick 2026-12-06). Negative growth is kept. Projected is the app default (Nick 2026-12-06); Flat basis = today's NOI held flat to the test date, the stress case. Growth tables leave out loans excluded from the screen. Hidden stress, stale value and NOI at risk use today's numbers on both bases; only refi-gap results change.

Growth is history, not a forecast: it is measured as recent NOI over the underwritten securitization NOI, which tends to be optimistic, so measured growth is biased down (conservative).

## Snapshot latest (as of 2026-12-01), 8,351 ranked loans

### Headline on each basis

|                       | Flat (stress)   | Projected (historical growth)   |
|:----------------------|:----------------|:--------------------------------|
| loans with a gap      | 3,952           | 3,551                           |
| total gap             | $33.37bn        | $32.92bn                        |
| balloons of gap loans | $142.9bn        | $132.9bn                        |
| band no gap           | 4,393           | 4,794                           |
| band 0-10%            | 1,395           | 1,218                           |
| band 10-25%           | 1,468           | 1,274                           |
| band over 25%         | 1,089           | 1,059                           |

Refi-gap flag: 3,446 on both bases, 506 flat only (projected growth closes the gap), 105 projected only (negative growth opens one).

Gap change from flat to projected by sign of the growth rate (gap floored at 0):

| growth_proj             |   loans |   gap change ($bn) |
|:------------------------|--------:|-------------------:|
| zero or positive growth |    6412 |              -2.33 |
| negative growth         |    1939 |               1.88 |

### Winsorizing bounds (5th / 95th percentile of the applied rate, within type, this snapshot's ranked loans)

| ctype   | lo     | hi    |
|:--------|:-------|:------|
| ALL     | 1.52%  | 2.16% |
| IN      | 1.97%  | 4.44% |
| LO      | -5.60% | 3.09% |
| MF      | -1.70% | 3.56% |
| MH      | 2.74%  | 5.73% |
| MU      | -0.55% | 2.11% |
| OF      | -2.21% | 1.48% |
| RT      | 0.08%  | 1.89% |
| SS      | -0.66% | 4.78% |

### Applied rate by type, before winsorizing (hist_growth)

|     |   loans | P5     | P25    | median   | P75    | P95   |
|:----|--------:|:-------|:-------|:---------|:-------|:------|
| ALL |     119 | 1.52%  | 1.52%  | 1.52%    | 1.73%  | 2.16% |
| IN  |     677 | 1.97%  | 2.10%  | 2.10%    | 2.49%  | 4.44% |
| LO  |     812 | -5.60% | -2.22% | -1.80%   | -0.62% | 3.09% |
| MF  |    1458 | -1.70% | 0.87%  | 0.89%    | 0.99%  | 3.56% |
| MH  |     256 | 2.74%  | 5.38%  | 5.38%    | 5.38%  | 5.73% |
| MU  |     613 | -0.55% | 0.36%  | 0.44%    | 0.55%  | 2.11% |
| OF  |    1305 | -2.21% | -1.33% | -0.63%   | 0.49%  | 1.48% |
| RT  |    2145 | 0.08%  | 0.50%  | 1.04%    | 1.46%  | 1.89% |
| SS  |     966 | -0.66% | 1.39%  | 2.55%    | 3.31%  | 4.78% |

### Applied rate by type, after winsorizing (growth_proj), with the NOI multiple (1+g)^years to the test date

|     |   loans |   clipped | P5     | P25    | median   | P75    | P95   |   years to test (median) |   multiple (median) |   multiple (min) |   multiple (max) |
|:----|--------:|----------:|:-------|:-------|:---------|:-------|:------|-------------------------:|--------------------:|-----------------:|-----------------:|
| ALL |     119 |         0 | 1.52%  | 1.52%  | 1.52%    | 1.73%  | 2.16% |                      2.8 |               1.047 |            1.003 |            1.156 |
| IN  |     677 |        45 | 1.97%  | 2.10%  | 2.10%    | 2.49%  | 4.44% |                      3.3 |               1.083 |            1     |            1.473 |
| LO  |     812 |        65 | -5.60% | -2.22% | -1.80%   | -0.62% | 3.09% |                      2.8 |               0.96  |            0.576 |            1.316 |
| MF  |    1458 |        97 | -1.70% | 0.87%  | 0.89%    | 0.99%  | 3.56% |                      3.2 |               1.029 |            0.864 |            1.323 |
| MH  |     256 |         0 | 2.74%  | 5.38%  | 5.38%    | 5.38%  | 5.73% |                      2.9 |               1.162 |            1.001 |            1.66  |
| MU  |     613 |        52 | -0.55% | 0.36%  | 0.44%    | 0.55%  | 2.11% |                      3.2 |               1.015 |            0.953 |            1.219 |
| OF  |    1305 |       110 | -2.21% | -1.33% | -0.63%   | 0.49%  | 1.48% |                      2.8 |               0.988 |            0.81  |            1.144 |
| RT  |    2145 |       157 | 0.08%  | 0.50%  | 1.04%    | 1.46%  | 1.89% |                      2.8 |               1.023 |            1     |            1.384 |
| SS  |     966 |        69 | -0.66% | 1.39%  | 2.55%    | 3.31%  | 4.78% |                      3.4 |               1.069 |            0.854 |            1.553 |

### Level the rate came from (loans)

| row_0   |   type national |   type x CBSA |   type x state |
|:--------|----------------:|--------------:|---------------:|
| ALL     |              78 |            18 |             23 |
| IN      |             350 |           144 |            183 |
| LO      |             166 |           259 |            387 |
| MF      |             280 |           654 |            524 |
| MH      |             184 |             0 |             72 |
| MU      |             140 |           362 |            111 |
| OF      |             187 |           835 |            283 |
| RT      |             338 |          1051 |            756 |
| SS      |             263 |           275 |            428 |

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

| name                                | ptype   | cbsa_title                                   | state   | test_date   | growth_proj   | hist_growth_level   |   gap |   gap_proj |   dgap |
|:------------------------------------|:--------|:---------------------------------------------|:--------|:------------|:--------------|:--------------------|------:|-----------:|-------:|
| Century Plaza Towers                | OF      | Los Angeles-Long Beach-Anaheim, CA           | CA      | 2029-11-09  | -1.33%        | type x CBSA         | 198.4 |      283.7 |   85.3 |
| 299 Park Avenue                     | OF      | New York-Newark-Jersey City, NY-NJ           | NY      | 2035-02-06  | -0.98%        | type x CBSA         |  85.3 |      156.3 |   71   |
| Atrium Hotel Portfolio 24 Pack      | LO      | nan                                          | nan     | 2029-11-06  | -1.80%        | type national       | 502.4 |      544.3 |   41.9 |
| Rogers (bentonville) Embassy Suites | LO      | Fayetteville-Springdale-Rogers, AR           | AR      | 2029-11-06  | -1.80%        | type national       | 502.4 |      544.3 |   41.9 |
| Midtown Center                      | OF      | Washington-Arlington-Alexandria, DC-VA-MD-WV | DC      | 2033-09-30  | -0.78%        | type x CBSA         | 366.8 |      402.7 |   35.9 |
| PARK AVENUE PLAZA                   | OF      | nan                                          | NY      | 2031-11-05  | -1.67%        | type x state        |  64.9 |       96.3 |   31.3 |
| 1633 Broadway                       | OF      | New York-Newark-Jersey City, NY-NJ           | NY      | 2029-12-06  | -0.98%        | type x CBSA         |  72.5 |       99.4 |   27   |
| 47071 Bayside Parkway               | OF      | San Francisco-Oakland-Fremont, CA            | CA      | 2034-06-11  | -1.50%        | type x CBSA         |   6.6 |       31.8 |   25.2 |

### Odd: growth cells below -10%/yr

Loans excluded from the screen do not feed the growth tables (Nick 2026-12-06): 1040 such loans with both NOI figures left out (RT 266, MF 190, OF 148, LO 125, SS 102, MH 75, MU 62, IN 39, CH 24, WH 4, OT 4, HC 1).

- none

### New York 'other' (ALL x CBSA 35620), the cell co-ops used to drive

Median 1.73% from 10 loans; 60 Hudson: growth 1.73% (type x CBSA), gap flat $-468.7M, projected $-562.0M (negative = no gap).

## Snapshot 2023 (as of 2023-12-29), 6,856 ranked loans

### Headline on each basis

|                       | Flat (stress)   | Projected (historical growth)   |
|:----------------------|:----------------|:--------------------------------|
| loans with a gap      | 2,790           | 2,297                           |
| total gap             | $26.90bn        | $26.71bn                        |
| balloons of gap loans | $118.5bn        | $109.7bn                        |
| band no gap           | 4,060           | 4,553                           |
| band 0-10%            | 967             | 727                             |
| band 10-25%           | 1,052           | 849                             |
| band over 25%         | 771             | 721                             |

Refi-gap flag: 2,194 on both bases, 596 flat only (projected growth closes the gap), 103 projected only (negative growth opens one).

Gap change from flat to projected by sign of the growth rate (gap floored at 0):

| growth_proj             |   loans |   gap change ($bn) |
|:------------------------|--------:|-------------------:|
| zero or positive growth |    5395 |              -3.15 |
| negative growth         |    1461 |               2.96 |

### Winsorizing bounds (5th / 95th percentile of the applied rate, within type, this snapshot's ranked loans)

| ctype   | lo     | hi    |
|:--------|:-------|:------|
| ALL     | 0.12%  | 0.71% |
| IN      | 0.15%  | 4.10% |
| LO      | -4.63% | 4.42% |
| MF      | -0.52% | 6.05% |
| MH      | 3.50%  | 6.98% |
| MU      | -0.92% | 2.29% |
| OF      | -2.30% | 2.82% |
| RT      | 0.07%  | 1.95% |
| SS      | 2.15%  | 9.87% |

### Applied rate by type, before winsorizing (hist_growth)

|     |   loans | P5     | P25    | median   | P75    | P95   |
|:----|--------:|:-------|:-------|:---------|:-------|:------|
| ALL |     115 | 0.12%  | 0.71%  | 0.71%    | 0.71%  | 0.71% |
| IN  |     575 | 0.15%  | 2.45%  | 2.45%    | 2.81%  | 4.10% |
| LO  |     602 | -4.63% | -1.78% | -0.92%   | -0.32% | 4.42% |
| MF  |     986 | -0.52% | 1.26%  | 1.91%    | 3.36%  | 6.05% |
| MH  |     211 | 3.50%  | 4.82%  | 4.82%    | 4.82%  | 6.98% |
| MU  |     470 | -0.92% | -0.92% | -0.56%   | 0.09%  | 2.29% |
| OF  |    1240 | -2.30% | -1.39% | -0.17%   | 1.41%  | 2.82% |
| RT  |    1912 | 0.07%  | 0.52%  | 0.86%    | 1.23%  | 1.95% |
| SS  |     745 | 2.15%  | 4.85%  | 6.85%    | 7.67%  | 9.87% |

### Applied rate by type, after winsorizing (growth_proj), with the NOI multiple (1+g)^years to the test date

|     |   loans |   clipped | P5     | P25    | median   | P75    | P95   |   years to test (median) |   multiple (median) |   multiple (min) |   multiple (max) |
|:----|--------:|----------:|:-------|:-------|:---------|:-------|:------|-------------------------:|--------------------:|-----------------:|-----------------:|
| ALL |     115 |         0 | 0.12%  | 0.71%  | 0.71%    | 0.71%  | 0.71% |                      5.4 |               1.031 |            1.001 |            1.06  |
| IN  |     575 |        36 | 0.15%  | 2.45%  | 2.45%    | 2.81%  | 4.10% |                      5.7 |               1.152 |            1.004 |            1.47  |
| LO  |     602 |        49 | -4.63% | -1.78% | -0.92%   | -0.32% | 4.42% |                      5   |               0.966 |            0.626 |            1.538 |
| MF  |     986 |        64 | -0.52% | 1.26%  | 1.91%    | 3.36%  | 6.05% |                      5.8 |               1.101 |            0.95  |            1.744 |
| MH  |     211 |         0 | 3.50%  | 4.82%  | 4.82%    | 4.82%  | 6.98% |                      5.1 |               1.277 |            1.024 |            1.714 |
| MU  |     470 |        42 | -0.92% | -0.92% | -0.56%   | 0.09%  | 2.29% |                      5.4 |               0.978 |            0.906 |            1.241 |
| OF  |    1240 |        65 | -2.30% | -1.39% | -0.17%   | 1.41%  | 2.82% |                      5.1 |               0.994 |            0.797 |            1.265 |
| RT  |    1912 |       150 | 0.07%  | 0.52%  | 0.86%    | 1.23%  | 1.95% |                      5   |               1.043 |            1.001 |            1.211 |
| SS  |     745 |        73 | 2.15%  | 4.85%  | 6.85%    | 7.67%  | 9.87% |                      5.6 |               1.381 |            1.001 |            2.701 |

### Level the rate came from (loans)

| row_0   |   type national |   type x CBSA |   type x state |
|:--------|----------------:|--------------:|---------------:|
| ALL     |              91 |             0 |             24 |
| IN      |             235 |           118 |            222 |
| LO      |              96 |           165 |            341 |
| MF      |             146 |           403 |            437 |
| MH      |             134 |             0 |             77 |
| MU      |             125 |           265 |             80 |
| OF      |             134 |           790 |            316 |
| RT      |             245 |           970 |            697 |
| SS      |             180 |           199 |            366 |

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
| Century Plaza Towers  | OF      | Los Angeles-Long Beach-Anaheim, CA | CA      | 2029-11-09  | -1.39%        | type x CBSA         | 187.7 |      363.2 |  175.5 |
| One Manhattan West    | OF      | New York-Newark-Jersey City, NY-NJ | NY      | 2027-09-06  | -1.89%        | type x CBSA         | 799.3 |      950.1 |  150.7 |
| 410 Tenth Avenue      | OF      | New York-Newark-Jersey City, NY-NJ | NY      | 2028-01-01  | -1.89%        | type x CBSA         | 608.8 |      740   |  131.2 |
| 30 Hudson Yards       | OF      | New York-Newark-Jersey City, NY-NJ | NY      | 2029-07-06  | -1.89%        | type x CBSA         | 313.5 |      436.8 |  123.3 |
| 55 HUDSON YARDS       | OF      | New York-Newark-Jersey City, NY-NJ | NY      | 2029-12-06  | -1.89%        | type x CBSA         | 275.9 |      380.3 |  104.4 |
| 26 Broadway           | OF      | New York-Newark-Jersey City, NY-NJ | NY      | 2032-02-06  | -1.89%        | type x CBSA         | 493.9 |      590.3 |   96.5 |
| PARK AVENUE PLAZA     | OF      | nan                                | NY      | 2031-11-05  | -2.30%        | type x state        |  38.4 |      108.5 |   70.1 |
| Pacific Design Center | OF      | Los Angeles-Long Beach-Anaheim, CA | CA      | 2033-02-06  | -1.39%        | type x CBSA         | 152.7 |      219.9 |   67.3 |

### Odd: growth cells below -10%/yr

Loans excluded from the screen do not feed the growth tables (Nick 2026-12-06): 799 such loans with both NOI figures left out (RT 254, OF 138, LO 113, MF 90, SS 75, MU 51, MH 34, IN 31, CH 8, OT 3, WH 1, HC 1).

- none

### New York 'other' (ALL x CBSA 35620), the cell co-ops used to drive

No cell (under 10 loans): falls back to type x state; 60 Hudson: growth 0.12% (type x state), gap flat $-418.0M, projected $-426.5M (negative = no gap).

