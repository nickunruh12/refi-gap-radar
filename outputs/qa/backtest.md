# Backtest: flagged as of Dec 2023, outcomes tracked through Nov 2026

Flags computed with data known on 2023-12-29: Dec 2023 filings, the 2023-12-29 Treasury curve (forward rates), SOFR spot 2023-12-29 held flat for floating loans (labeled), and hurdles calibrated on loans originated in the 12 months before 2023-12-29. Nothing was tuned after seeing outcomes.

Outcome (bad) = after 2023-12-29: special servicing transfer, 60+ days delinquent or non-performing matured (status 2/3/5), matured or past ARD and still outstanding (including loans paid off more than 31 days after the test date), modification or extension, or left the pool by disposition / liquidation / DPO (codes 3/6/7). Codes from the SEC EDGAR ABS XML Technical Specification v1.4 (eis_ABS_CMBSAssetData.xsd).

Loans: 6,856 ranked in Dec 2023; outcomes: {'performing': 6064, 'bad': 426, 'clean': 321, 'unobserved': 45}. Unobserved loans are excluded from the rates below. Overall bad rate 6.3% of 6,811 observed loans.

Rollover is not a headline flag (it did not beat the unflagged base rate in the first run); its numbers are under Context.

## All observed loans

| flag                |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |
|:--------------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|
| Hidden stress       |       244 |     55 | 22.5%      | 5.6%                  | 3.99x  | 12.9%    |
| Refi gap (flat NOI) |      2767 |    250 | 9.0%       | 4.4%                  | 2.08x  | 58.7%    |
| Stale value         |      1788 |    185 | 10.3%      | 4.8%                  | 2.16x  | 43.4%    |
| NOI at risk         |      2254 |    185 | 8.2%       | 5.3%                  | 1.55x  | 43.4%    |

## Loans whose test date has already passed (on or before Nov 2026): 307 loans, bad rate 34.5%

These are the loans for which the refinance test has actually happened. The first run left 185 of them unobserved. Most were a reading error: the latest filing still lists them with a payoff code but a blank balance, and the old rule treated a blank balance as missing before checking the code (fixed). Every one of the 185 was also checked in its deal's own ABS-EE filings for the last month it appears and the month after (outputs/qa/maturity_resolution.csv, one accession per loan: paid off 173, still unknown 9, matured unpaid, then left 2, loss or liquidation 1); the two sources agree, and 4 loans could only be settled from that check. 18 loans paid off more than 31 days after their test date and count as bad (matured unpaid until the payoff); counted clean instead, refi-gap lift would be 2.04x.

| flag                |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |
|:--------------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|
| Hidden stress       |        10 |      7 | 70.0%      | 33.3%                 | 2.1x   | 6.6%     |
| Refi gap (flat NOI) |       104 |     50 | 48.1%      | 27.6%                 | 1.74x  | 47.2%    |
| Stale value         |        77 |     37 | 48.1%      | 30.0%                 | 1.6x   | 34.9%    |
| NOI at risk         |        85 |     39 | 45.9%      | 30.2%                 | 1.52x  | 36.8%    |

7 loans whose test date passed are still unknown after the EDGAR check. Bounds with all of them bad / all clean:

All unknown bad:

| flag                |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |
|:--------------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|
| Hidden stress       |        10 |      7 | 70.0%      | 34.9%                 | 2.01x  | 6.2%     |
| Refi gap (flat NOI) |       108 |     54 | 50.0%      | 28.6%                 | 1.75x  | 47.8%    |
| Stale value         |        79 |     39 | 49.4%      | 31.5%                 | 1.57x  | 34.5%    |
| NOI at risk         |        87 |     41 | 47.1%      | 31.7%                 | 1.49x  | 36.3%    |

All unknown clean:

| flag                |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |
|:--------------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|
| Hidden stress       |        10 |      7 | 70.0%      | 32.6%                 | 2.15x  | 6.6%     |
| Refi gap (flat NOI) |       108 |     50 | 46.3%      | 27.2%                 | 1.7x   | 47.2%    |
| Stale value         |        79 |     37 | 46.8%      | 29.4%                 | 1.6x   | 34.9%    |
| NOI at risk         |        87 |     39 | 44.8%      | 29.5%                 | 1.52x  | 36.8%    |

## Bad rate by refi-gap band (Dec 2023 base case)

All observed:

| band     |   loans | bad_rate   |
|:---------|--------:|:-----------|
| no gap   |    4038 | 4.4%       |
| 0-10%    |     958 | 6.6%       |
| 10-25%   |    1045 | 6.5%       |
| over 25% |     764 | 15.6%      |

Test date passed:

| band     |   loans | bad_rate   |
|:---------|--------:|:-----------|
| no gap   |     203 | 27.6%      |
| 0-10%    |      34 | 50.0%      |
| 10-25%   |      40 | 32.5%      |
| over 25% |      30 | 66.7%      |

## Refi gap on each NOI basis: flat vs projected

Flat = today's NOI held to the test date (the app default). Projected = today's NOI grown to the test date at the historical same-store growth measured only in the Dec 2023 filings (latest financials end 2023-10-31; type x CBSA, else type x state, else type national, min 10 loans), winsorized at the 5th / 95th percentile within type using the Dec 2023 ranked loans only (outputs/qa/projected_noi.md). No data after 2023-12-29 enters the growth rate. One loan's property type was backfilled from a later filing (type only). Same observed loans on both bases; nothing tuned.

All observed loans:

| flag                     |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |
|:-------------------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|
| Refi gap (flat NOI)      |      2767 |    250 | 9.0%       | 4.4%                  | 2.08x  | 58.7%    |
| Refi gap (projected NOI) |      2281 |    234 | 10.3%      | 4.2%                  | 2.42x  | 54.9%    |

|                          |   flagged, went bad |   flagged, did not |   not flagged, went bad |   not flagged, did not |
|:-------------------------|--------------------:|-------------------:|------------------------:|-----------------------:|
| Refi gap (flat NOI)      |                 250 |               2517 |                     176 |                   3868 |
| Refi gap (projected NOI) |                 234 |               2047 |                     192 |                   4338 |

Maturity test (test date passed by Nov 2026, 307 loans):

| flag                     |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |
|:-------------------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|
| Refi gap (flat NOI)      |       104 |     50 | 48.1%      | 27.6%                 | 1.74x  | 47.2%    |
| Refi gap (projected NOI) |        96 |     48 | 50.0%      | 27.5%                 | 1.82x  | 45.3%    |

|                          |   flagged, went bad |   flagged, did not |   not flagged, went bad |   not flagged, did not |
|:-------------------------|--------------------:|-------------------:|------------------------:|-----------------------:|
| Refi gap (flat NOI)      |                  50 |                 54 |                      56 |                    147 |
| Refi gap (projected NOI) |                  48 |                 48 |                      58 |                    153 |

Where the bases disagree (bad rate by cell). All observed:

|                |   loans | bad_rate   |
|:---------------|--------:|:-----------|
| both bases     |    2172 | 10.4%      |
| flat only      |     595 | 4.2%       |
| projected only |     109 | 8.3%       |
| neither        |    3935 | 4.2%       |

Test date passed:

|                |   loans | bad_rate   |
|:---------------|--------:|:-----------|
| both bases     |      95 | 49.5%      |
| flat only      |       9 | 33.3%      |
| projected only |       1 | 100.0%     |
| neither        |     202 | 27.2%      |

Bounds for the 7 unknown loans (test date passed): Refi gap (flat NOI) lift 1.70x-1.75x; Refi gap (projected NOI) lift 1.79x-1.80x.

Late-payoff sensitivity (payoffs more than 31 days after the test date counted clean), refi-gap lift on matured loans: Refi gap (flat NOI) 2.04x, Refi gap (projected NOI) 2.01x.

Bad rate by projected-basis band (test date passed):

| band_proj   |   loans | bad_rate   |
|:------------|--------:|:-----------|
| no gap      |     211 | 27.5%      |
| 0-10%       |      25 | 48.0%      |
| 10-25%      |      38 | 42.1%      |
| over 25%    |      33 | 60.6%      |

Which basis predicted better: all observed loans, lift Refi gap (projected NOI) (2.42x vs 2.08x); share of bad loans caught Refi gap (flat NOI) (58.7% vs 54.9%). Maturity test, lift Refi gap (projected NOI) (1.82x vs 1.74x); share of bad loans caught Refi gap (flat NOI) (47.2% vs 45.3%). On matured loans the two bases differ by 8 flagged and 2 bad loans out of 307: too few to call a winner there. Verdict (all observed loans): Projected predicted better. Loans only the flat basis flags went bad at 4.2% (595 loans) vs 4.2% for loans neither basis flags; loans only the projected basis flags went bad at 8.3% (109 loans).

## Context: rollover (not predictive in backtest)

|                  | flag               |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |
|:-----------------|:-------------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|
| all observed     | Rollover (context) |      1607 |    109 | 6.8%       | 6.1%                  | 1.11x  | 25.6%    |
| test date passed | Rollover (context) |        67 |     21 | 31.3%      | 35.4%                 | 0.88x  | 19.8%    |

## Definitions

- Hit rate = bad outcomes among flagged loans. Base rate = bad outcomes among loans without that flag. Lift = hit rate / base rate. Recall = share of all bad outcomes that carried the flag in Dec 2023.
- Loans that left the pool with no liquidation code count as clean when the payoff date is on or before the test date (labeled 'clean (inferred)').

## Limits

- Public asset-level data starts with deals issued from late 2016, so most Dec 2023 loans have 10-year maturities in 2027 or later: only 314 reached their test date by Nov 2026. The all-loan table therefore mostly measures early distress, not the refinance itself.

## Flags that did not beat the unflagged base rate

- none
