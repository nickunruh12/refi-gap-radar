# Projected NOI basis: growth rates and results

Decided by Nick 2026-12-06. Projected basis = today's test NOI (and NCF, so the loan's own NCF / NOI ratio holds) grown from the snapshot date to the test date at the historical same-store NOI growth already in the data (hist_growth: median by type x CBSA with at least 10 loans, else type x state, else type national). The applied rate is winsorized at the 5th / 95th percentile within calibration type, using that snapshot's ranked loans only (my choice of 'within type': a pooled clip would cut whole property types). Negative growth is kept. Flat basis = today's NOI held flat to the test date (the stress case and the app default). Hidden stress, stale value and NOI at risk use today's numbers on both bases; only refi-gap results change.

Growth is history, not a forecast: it is measured as recent NOI over the underwritten securitization NOI, so it also carries any underwriting optimism or conservatism at origination.

## Snapshot latest (as of 2026-12-01), 8,351 ranked loans

### Headline on each basis

|                       | Flat (stress)   | Projected (historical growth)   |
|:----------------------|:----------------|:--------------------------------|
| loans with a gap      | 3,955           | 3,568                           |
| total gap             | $33.49bn        | $33.73bn                        |
| balloons of gap loans | $143.0bn        | $133.6bn                        |
| band no gap           | 4,390           | 4,777                           |
| band 0-10%            | 1,397           | 1,209                           |
| band 10-25%           | 1,467           | 1,283                           |
| band over 25%         | 1,091           | 1,076                           |

Refi-gap flag: 3,451 on both bases, 504 flat only (projected growth closes the gap), 117 projected only (negative growth opens one).

Gap change from flat to projected by sign of the growth rate (gap floored at 0):

| growth_proj             |   loans |   gap change ($bn) |
|:------------------------|--------:|-------------------:|
| zero or positive growth |    6421 |              -2.26 |
| negative growth         |    1930 |               2.5  |

### Winsorizing bounds (5th / 95th percentile of the applied rate, within type, this snapshot's ranked loans)

| ctype   | lo      | hi    |
|:--------|:--------|:------|
| ALL     | -29.21% | 1.56% |
| IN      | 1.97%   | 5.11% |
| LO      | -5.19%  | 1.71% |
| MF      | -1.74%  | 3.26% |
| MH      | 5.19%   | 6.04% |
| MU      | 0.26%   | 1.80% |
| OF      | -2.38%  | 1.84% |
| RT      | -0.06%  | 2.02% |
| SS      | -0.46%  | 4.69% |

### Applied rate by type, before winsorizing (hist_growth)

|     |   loans | P5      | P25    | median   | P75    | P95   |
|:----|--------:|:--------|:-------|:---------|:-------|:------|
| ALL |     119 | -29.21% | 0.00%  | 0.00%    | 0.00%  | 1.56% |
| IN  |     677 | 1.97%   | 2.20%  | 2.20%    | 3.30%  | 5.11% |
| LO  |     812 | -5.19%  | -1.91% | -1.72%   | -0.76% | 1.71% |
| MF  |    1458 | -1.74%  | 0.41%  | 0.85%    | 1.00%  | 3.26% |
| MH  |     256 | 5.19%   | 5.66%  | 5.66%    | 5.66%  | 6.04% |
| MU  |     613 | 0.26%   | 0.35%  | 0.54%    | 0.68%  | 1.80% |
| OF  |    1305 | -2.38%  | -1.38% | -0.65%   | 0.45%  | 1.84% |
| RT  |    2145 | -0.06%  | 0.76%  | 1.00%    | 1.29%  | 2.02% |
| SS  |     966 | -0.46%  | 1.38%  | 2.50%    | 3.39%  | 4.69% |

### Applied rate by type, after winsorizing (growth_proj), with the NOI multiple (1+g)^years to the test date

|     |   loans |   clipped | P5      | P25    | median   | P75    | P95   |   years to test (median) |   multiple (median) |   multiple (min) |   multiple (max) |
|:----|--------:|----------:|:--------|:-------|:---------|:-------|:------|-------------------------:|--------------------:|-----------------:|-----------------:|
| ALL |     119 |         0 | -29.21% | 0.00%  | 0.00%    | 0.00%  | 1.56% |                      2.8 |               1     |            0.054 |            1.072 |
| IN  |     677 |        45 | 1.97%   | 2.20%  | 2.20%    | 3.30%  | 5.11% |                      3.3 |               1.087 |            1     |            1.554 |
| LO  |     812 |        67 | -5.19%  | -1.91% | -1.72%   | -0.76% | 1.71% |                      2.8 |               0.961 |            0.6   |            1.164 |
| MF  |    1458 |       111 | -1.74%  | 0.41%  | 0.85%    | 1.00%  | 3.26% |                      3.2 |               1.026 |            0.861 |            1.363 |
| MH  |     256 |         9 | 5.19%   | 5.66%  | 5.66%    | 5.66%  | 6.04% |                      2.9 |               1.176 |            1.001 |            1.694 |
| MU  |     613 |        35 | 0.26%   | 0.35%  | 0.54%    | 0.68%  | 1.80% |                      3.2 |               1.015 |            1     |            1.15  |
| OF  |    1305 |        84 | -2.38%  | -1.38% | -0.65%   | 0.45%  | 1.84% |                      2.8 |               0.989 |            0.797 |            1.183 |
| RT  |    2145 |       142 | -0.06%  | 0.76%  | 1.00%    | 1.29%  | 2.02% |                      2.8 |               1.024 |            0.994 |            1.415 |
| SS  |     966 |        70 | -0.46%  | 1.38%  | 2.50%    | 3.39%  | 4.69% |                      3.4 |               1.068 |            0.896 |            1.541 |

### Level the rate came from (loans)

| row_0   |   type national |   type x CBSA |   type x state |
|:--------|----------------:|--------------:|---------------:|
| ALL     |              78 |            18 |             23 |
| IN      |             292 |           144 |            241 |
| LO      |             131 |           289 |            392 |
| MF      |             251 |           662 |            545 |
| MH      |             172 |             9 |             75 |
| MU      |             140 |           371 |            102 |
| OF      |             146 |           835 |            324 |
| RT      |             301 |          1112 |            732 |
| SS      |             245 |           303 |            418 |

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

| name                                | ptype   | cbsa_title                         | state   | test_date   | growth_proj   | hist_growth_level   |    gap |   gap_proj |   dgap |
|:------------------------------------|:--------|:-----------------------------------|:--------|:------------|:--------------|:--------------------|-------:|-----------:|-------:|
| 60 HUDSON                           | OT      | New York-Newark-Jersey City, NY-NJ | NY      | 2033-10-01  | -29.21%       | type x CBSA         | -468.7 |      210.5 |  210.5 |
| 299 Park Avenue                     | OF      | New York-Newark-Jersey City, NY-NJ | NY      | 2035-02-06  | -1.38%        | type x CBSA         |   85.3 |      184.4 |   99.1 |
| 32 OLD SLIP - LEASED FEE            | OT      | New York-Newark-Jersey City, NY-NJ | NY      | 2035-05-06  | -29.21%       | type x CBSA         |   74.3 |      162.9 |   88.6 |
| Century Plaza Towers                | OF      | Los Angeles-Long Beach-Anaheim, CA | CA      | 2029-11-09  | -0.97%        | type x CBSA         |  198.4 |      261.1 |   62.7 |
| EQUINIX DATA CENTER                 | OT      | New York-Newark-Jersey City, NY-NJ | NJ      | 2029-10-06  | -29.21%       | type x CBSA         |   18   |       69.7 |   51.7 |
| PARK AVENUE PLAZA                   | OF      | nan                                | NY      | 2031-11-05  | -2.38%        | type x state        |   64.9 |      109.1 |   44.2 |
| Atrium Hotel Portfolio 24 Pack      | LO      | nan                                | nan     | 2029-11-06  | -1.80%        | type national       |  502.4 |      544.3 |   41.8 |
| Rogers (bentonville) Embassy Suites | LO      | Fayetteville-Springdale-Rogers, AR | AR      | 2029-11-06  | -1.80%        | type national       |  502.4 |      544.3 |   41.8 |

### Odd: growth cells below -10%/yr, and excluded loans in the growth tables

The growth tables are built from every loan with both NOI figures, including 1040 loans excluded from the screen (RT 266, MF 190, OF 148, LO 125, SS 102, MH 75, MU 62, IN 39, CH 24, WH 4, OT 4, HC 1). Not changed here (it also feeds the flat basis's stale-NOI growth).

- ALL x CBSA 35620: median -29.21% from 34 loans, of which 24 are excluded from the screen (CH 24); without them: 1.73% (10 loans). Ranked loans on this rate: 18.

## Snapshot 2023 (as of 2023-12-29), 6,856 ranked loans

### Headline on each basis

|                       | Flat (stress)   | Projected (historical growth)   |
|:----------------------|:----------------|:--------------------------------|
| loans with a gap      | 2,792           | 2,298                           |
| total gap             | $26.96bn        | $27.28bn                        |
| balloons of gap loans | $118.6bn        | $110.0bn                        |
| band no gap           | 4,058           | 4,552                           |
| band 0-10%            | 969             | 697                             |
| band 10-25%           | 1,051           | 860                             |
| band over 25%         | 772             | 741                             |

Refi-gap flag: 2,189 on both bases, 603 flat only (projected growth closes the gap), 109 projected only (negative growth opens one).

Gap change from flat to projected by sign of the growth rate (gap floored at 0):

| growth_proj             |   loans |   gap change ($bn) |
|:------------------------|--------:|-------------------:|
| zero or positive growth |    5502 |              -3.11 |
| negative growth         |    1354 |               3.43 |

### Winsorizing bounds (5th / 95th percentile of the applied rate, within type, this snapshot's ranked loans)

| ctype   | lo      | hi    |
|:--------|:--------|:------|
| ALL     | -16.85% | 2.51% |
| IN      | 0.15%   | 3.89% |
| LO      | -4.73%  | 5.41% |
| MF      | -0.31%  | 5.44% |
| MH      | 3.75%   | 6.98% |
| MU      | -1.06%  | 1.01% |
| OF      | -2.31%  | 2.08% |
| RT      | 0.03%   | 2.04% |
| SS      | 2.04%   | 9.94% |

### Applied rate by type, before winsorizing (hist_growth)

|     |   loans | P5      | P25    | median   | P75   | P95   |
|:----|--------:|:--------|:-------|:---------|:------|:------|
| ALL |     115 | -16.85% | 0.13%  | 0.13%    | 0.13% | 2.51% |
| IN  |     575 | 0.15%   | 2.21%  | 2.25%    | 2.73% | 3.89% |
| LO  |     602 | -4.73%  | -1.65% | -0.43%   | 0.76% | 5.41% |
| MF  |     986 | -0.31%  | 0.93%  | 1.67%    | 2.88% | 5.44% |
| MH  |     211 | 3.75%   | 5.01%  | 5.01%    | 5.83% | 6.98% |
| MU  |     470 | -1.06%  | -1.06% | -0.57%   | 0.08% | 1.01% |
| OF  |    1240 | -2.31%  | -1.39% | -0.03%   | 1.46% | 2.08% |
| RT  |    1912 | 0.03%   | 0.50%  | 0.87%    | 1.26% | 2.04% |
| SS  |     745 | 2.04%   | 4.60%  | 6.69%    | 7.48% | 9.94% |

### Applied rate by type, after winsorizing (growth_proj), with the NOI multiple (1+g)^years to the test date

|     |   loans |   clipped | P5      | P25    | median   | P75   | P95   |   years to test (median) |   multiple (median) |   multiple (min) |   multiple (max) |
|:----|--------:|----------:|:--------|:-------|:---------|:------|:------|-------------------------:|--------------------:|-----------------:|-----------------:|
| ALL |     115 |         0 | -16.85% | 0.13%  | 0.13%    | 0.13% | 2.51% |                      5.4 |               1.006 |            0.165 |            1.202 |
| IN  |     575 |        36 | 0.15%   | 2.21%  | 2.25%    | 2.73% | 3.89% |                      5.7 |               1.137 |            1.004 |            1.442 |
| LO  |     602 |        57 | -4.73%  | -1.65% | -0.43%   | 0.76% | 5.41% |                      5   |               0.982 |            0.628 |            1.689 |
| MF  |     986 |        64 | -0.31%  | 0.93%  | 1.67%    | 2.88% | 5.44% |                      5.8 |               1.092 |            0.971 |            1.642 |
| MH  |     211 |        18 | 3.75%   | 5.01%  | 5.01%    | 5.83% | 6.98% |                      5.1 |               1.29  |            1.025 |            1.739 |
| MU  |     470 |        41 | -1.06%  | -1.06% | -0.57%   | 0.08% | 1.01% |                      5.4 |               0.98  |            0.893 |            1.101 |
| OF  |    1240 |       103 | -2.31%  | -1.39% | -0.03%   | 1.46% | 2.08% |                      5.1 |               0.999 |            0.795 |            1.204 |
| RT  |    1912 |       172 | 0.03%   | 0.50%  | 0.87%    | 1.26% | 2.04% |                      5   |               1.042 |            1.001 |            1.22  |
| SS  |     745 |        65 | 2.05%   | 4.60%  | 6.69%    | 7.48% | 9.94% |                      5.6 |               1.37  |            1.001 |            2.638 |

### Level the rate came from (loans)

| row_0   |   type national |   type x CBSA |   type x state |
|:--------|----------------:|--------------:|---------------:|
| ALL     |              76 |            18 |             21 |
| IN      |             203 |           129 |            243 |
| LO      |              76 |           193 |            333 |
| MF      |             142 |           434 |            410 |
| MH      |              98 |             0 |            113 |
| MU      |             125 |           265 |             80 |
| OF      |             122 |           819 |            299 |
| RT      |             207 |          1006 |            699 |
| SS      |             167 |           227 |            351 |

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

| name                    | ptype   | cbsa_title                         | state   | test_date   | growth_proj   | hist_growth_level   |    gap |   gap_proj |   dgap |
|:------------------------|:--------|:-----------------------------------|:--------|:------------|:--------------|:--------------------|-------:|-----------:|-------:|
| Century Plaza Towers    | OF      | Los Angeles-Long Beach-Anaheim, CA | CA      | 2029-11-09  | -1.39%        | type x CBSA         |  187.7 |      363.2 |  175.5 |
| 60 Hudson               | OT      | New York-Newark-Jersey City, NY-NJ | NY      | 2033-10-01  | -16.85%       | type x CBSA         | -418   |      164.9 |  164.9 |
| One Manhattan West      | OF      | New York-Newark-Jersey City, NY-NJ | NY      | 2027-09-06  | -1.95%        | type x CBSA         |  799.3 |      955.1 |  155.8 |
| 410 Tenth Avenue        | OF      | New York-Newark-Jersey City, NY-NJ | NY      | 2028-01-01  | -1.95%        | type x CBSA         |  608.8 |      744.3 |  135.5 |
| 30 Hudson Yards         | OF      | New York-Newark-Jersey City, NY-NJ | NY      | 2029-07-06  | -1.95%        | type x CBSA         |  313.5 |      440.8 |  127.3 |
| 55 HUDSON YARDS         | OF      | New York-Newark-Jersey City, NY-NJ | NY      | 2029-12-06  | -1.95%        | type x CBSA         |  275.9 |      383.7 |  107.8 |
| 26 Broadway             | OF      | New York-Newark-Jersey City, NY-NJ | NY      | 2032-02-06  | -1.95%        | type x CBSA         |  493.9 |      593.4 |   99.5 |
| GENERAL MOTORS BUILDING | MU      | New York-Newark-Jersey City, NY-NJ | NY      | 2027-06-09  | -1.06%        | type x CBSA         |  296.5 |      368.5 |   72   |

### Odd: growth cells below -10%/yr, and excluded loans in the growth tables

The growth tables are built from every loan with both NOI figures, including 799 loans excluded from the screen (RT 254, OF 138, LO 113, MF 90, SS 75, MU 51, MH 34, IN 31, CH 8, OT 3, WH 1, HC 1). Not changed here (it also feeds the flat basis's stale-NOI growth).

- ALL x CBSA 35620: median -16.85% from 16 loans, of which 8 are excluded from the screen (CH 8); without them: under 10 loans (8 loans). Ranked loans on this rate: 18.

