# Backtest: flagged as of Dec 2023, outcomes tracked through Nov 2026

Flags computed with data known on 2023-12-29: Dec 2023 filings, the 2023-12-29 Treasury curve (forward rates), SOFR spot 2023-12-29 held flat for floating loans (labeled), and hurdles calibrated on loans originated in the 12 months before 2023-12-29. Nothing was tuned after seeing outcomes.

Outcome (bad) = after 2023-12-29: special servicing transfer, 60+ days delinquent or non-performing matured (status 2/3/5), matured or past ARD and still outstanding (including loans paid off more than 31 days after the test date), modification or extension, or left the pool by disposition / liquidation / DPO (codes 3/6/7). Codes from the SEC EDGAR ABS XML Technical Specification v1.4 (eis_ABS_CMBSAssetData.xsd).

Loans: 6,856 ranked in Dec 2023; outcomes: {'performing': 6064, 'bad': 426, 'clean': 321, 'unobserved': 45}. Unobserved loans are excluded from the rates below. Overall bad rate 6.3% of 6,811 observed loans.

Rollover is not a headline flag (it did not beat the unflagged base rate in the first run); its numbers are under Context.

## All observed loans

| flag                     |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |
|:-------------------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|
| Hidden stress            |       244 |     55 | 22.5%      | 5.6%                  | 3.99x  | 12.9%    |
| Refi gap (projected NOI) |      2282 |    230 | 10.1%      | 4.3%                  | 2.33x  | 54.0%    |
| Refi gap (flat NOI)      |      2764 |    248 | 9.0%       | 4.4%                  | 2.04x  | 58.2%    |
| Stale value              |      1787 |    185 | 10.4%      | 4.8%                  | 2.16x  | 43.4%    |
| NOI at risk              |      2254 |    185 | 8.2%       | 5.3%                  | 1.55x  | 43.4%    |

## Loans whose test date has already passed (on or before Nov 2026): 307 loans, bad rate 34.5%

These are the loans for which the refinance test has actually happened. The first run left 185 of them unobserved. Most were a reading error: the latest filing still lists them with a payoff code but a blank balance, and the old rule treated a blank balance as missing before checking the code (fixed). Every one of the 185 was also checked in its deal's own ABS-EE filings for the last month it appears and the month after (outputs/qa/maturity_resolution.csv, one accession per loan: paid off 173, still unknown 9, matured unpaid, then left 2, loss or liquidation 1); the two sources agree, and 4 loans could only be settled from that check. 18 loans paid off more than 31 days after their test date and count as bad (matured unpaid until the payoff); counted clean instead, refi-gap lift would be 2.01x.

| flag                     |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |
|:-------------------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|
| Hidden stress            |        10 |      7 | 70.0%      | 33.3%                 | 2.1x   | 6.6%     |
| Refi gap (projected NOI) |        94 |     47 | 50.0%      | 27.7%                 | 1.81x  | 44.3%    |
| Refi gap (flat NOI)      |       102 |     49 | 48.0%      | 27.8%                 | 1.73x  | 46.2%    |
| Stale value              |        77 |     37 | 48.1%      | 30.0%                 | 1.6x   | 34.9%    |
| NOI at risk              |        85 |     39 | 45.9%      | 30.2%                 | 1.52x  | 36.8%    |

7 loans whose test date passed are still unknown after the EDGAR check. Bounds with all of them bad / all clean:

All unknown bad:

| flag                     |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |
|:-------------------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|
| Hidden stress            |        10 |      7 | 70.0%      | 34.9%                 | 2.01x  | 6.2%     |
| Refi gap (projected NOI) |        96 |     49 | 51.0%      | 29.4%                 | 1.74x  | 43.4%    |
| Refi gap (flat NOI)      |       106 |     53 | 50.0%      | 28.8%                 | 1.73x  | 46.9%    |
| Stale value              |        79 |     39 | 49.4%      | 31.5%                 | 1.57x  | 34.5%    |
| NOI at risk              |        87 |     41 | 47.1%      | 31.7%                 | 1.49x  | 36.3%    |

All unknown clean:

| flag                     |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |
|:-------------------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|
| Hidden stress            |        10 |      7 | 70.0%      | 32.6%                 | 2.15x  | 6.6%     |
| Refi gap (projected NOI) |        96 |     47 | 49.0%      | 27.1%                 | 1.81x  | 44.3%    |
| Refi gap (flat NOI)      |       106 |     49 | 46.2%      | 27.4%                 | 1.69x  | 46.2%    |
| Stale value              |        79 |     37 | 46.8%      | 29.4%                 | 1.6x   | 34.9%    |
| NOI at risk              |        87 |     39 | 44.8%      | 29.5%                 | 1.52x  | 36.8%    |

## Bad rate by refi-gap band (Dec 2023 base case, flat NOI; projected bands are in the NOI basis section)

All observed:

| band     |   loans | bad_rate   |
|:---------|--------:|:-----------|
| no gap   |    4041 | 4.4%       |
| 0-10%    |     955 | 6.4%       |
| 10-25%   |    1046 | 6.5%       |
| over 25% |     763 | 15.6%      |

Test date passed:

| band     |   loans | bad_rate   |
|:---------|--------:|:-----------|
| no gap   |     205 | 27.8%      |
| 0-10%    |      32 | 50.0%      |
| 10-25%   |      39 | 33.3%      |
| over 25% |      31 | 64.5%      |

## Refi gap on each NOI basis: flat vs projected

Projected (the app default) = today's NOI grown to the test date at the historical same-store growth measured only in the Dec 2023 filings (latest financials end 2023-10-31; type x CBSA, else type x state, else type national, min 10 loans), winsorized at the 5th / 95th percentile within type using the Dec 2023 ranked loans only (outputs/qa/projected_noi.md); growth tables leave out loans excluded from the screen (co-ops, defeased collateral, full defeasance). Flat (stress) = today's NOI held to the test date. No data after 2023-12-29 enters the growth rate. One loan's property type was backfilled from a later filing (type only). Same observed loans on both bases; nothing tuned.

All observed loans:

| flag                     |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |
|:-------------------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|
| Refi gap (flat NOI)      |      2764 |    248 | 9.0%       | 4.4%                  | 2.04x  | 58.2%    |
| Refi gap (projected NOI) |      2282 |    230 | 10.1%      | 4.3%                  | 2.33x  | 54.0%    |

|                          |   flagged, went bad |   flagged, did not |   not flagged, went bad |   not flagged, did not |
|:-------------------------|--------------------:|-------------------:|------------------------:|-----------------------:|
| Refi gap (flat NOI)      |                 248 |               2516 |                     178 |                   3869 |
| Refi gap (projected NOI) |                 230 |               2052 |                     196 |                   4333 |

Maturity test (test date passed by Nov 2026, 307 loans):

| flag                     |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |
|:-------------------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|
| Refi gap (flat NOI)      |       102 |     49 | 48.0%      | 27.8%                 | 1.73x  | 46.2%    |
| Refi gap (projected NOI) |        94 |     47 | 50.0%      | 27.7%                 | 1.81x  | 44.3%    |

|                          |   flagged, went bad |   flagged, did not |   not flagged, went bad |   not flagged, did not |
|:-------------------------|--------------------:|-------------------:|------------------------:|-----------------------:|
| Refi gap (flat NOI)      |                  49 |                 53 |                      57 |                    148 |
| Refi gap (projected NOI) |                  47 |                 47 |                      59 |                    154 |

Where the bases disagree (bad rate by cell). All observed:

|                |   loans | bad_rate   |
|:---------------|--------:|:-----------|
| both bases     |    2179 | 10.2%      |
| flat only      |     585 | 4.3%       |
| projected only |     103 | 6.8%       |
| neither        |    3944 | 4.3%       |

Test date passed:

|                |   loans | bad_rate   |
|:---------------|--------:|:-----------|
| both bases     |      94 | 50.0%      |
| flat only      |       8 | 25.0%      |
| projected only |     nan | nan        |
| neither        |     205 | 27.8%      |

Bounds for the 7 unknown loans (test date passed): Refi gap (flat NOI) lift 1.69x-1.73x; Refi gap (projected NOI) lift 1.74x-1.81x.

Late-payoff sensitivity (payoffs more than 31 days after the test date counted clean), refi-gap lift on matured loans: Refi gap (flat NOI) 2.01x, Refi gap (projected NOI) 2.07x.

Bad rate by projected-basis band (all observed):

| band_proj   |   loans | bad_rate   |
|:------------|--------:|:-----------|
| no gap      |    4523 | 4.3%       |
| 0-10%       |     725 | 6.3%       |
| 10-25%      |     844 | 8.4%       |
| over 25%    |     713 | 15.8%      |

Bad rate by projected-basis band (test date passed):

| band_proj   |   loans | bad_rate   |
|:------------|--------:|:-----------|
| no gap      |     213 | 27.7%      |
| 0-10%       |      25 | 56.0%      |
| 10-25%      |      40 | 35.0%      |
| over 25%    |      29 | 65.5%      |

Which basis predicted better: all observed loans, lift Refi gap (projected NOI) (2.33x vs 2.04x); share of bad loans caught Refi gap (flat NOI) (58.2% vs 54.0%). Maturity test, lift Refi gap (projected NOI) (1.81x vs 1.73x); share of bad loans caught Refi gap (flat NOI) (46.2% vs 44.3%). On matured loans the two bases differ by 8 flagged and 2 bad loans out of 307: too few to call a winner there. Verdict (all observed loans): Projected predicted better. Loans only the flat basis flags went bad at 4.3% (585 loans) vs 4.3% for loans neither basis flags; loans only the projected basis flags went bad at 6.8% (103 loans).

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
