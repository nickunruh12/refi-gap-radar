# Backtest: flagged as of Dec 2023, outcomes tracked through Nov 2026

Flags computed with data known on 2023-12-29: Dec 2023 filings, the 2023-12-29 Treasury curve (forward rates), SOFR spot 2023-12-29 held flat for floating loans (labeled), and hurdles calibrated on loans originated in the 12 months before 2023-12-29. Nothing was tuned after seeing outcomes.

Outcome (bad) = after 2023-12-29: special servicing transfer, 60+ days delinquent or non-performing matured (status 2/3/5), matured or past ARD and still outstanding (including loans paid off more than 31 days after the test date), modification or extension, or left the pool by disposition / liquidation / DPO (codes 3/6/7). Codes from the SEC EDGAR ABS XML Technical Specification v1.4 (eis_ABS_CMBSAssetData.xsd).

Loans: 6,605 ranked in Dec 2023; outcomes: {'performing': 5861, 'bad': 426, 'clean': 274, 'unobserved': 44}. Unobserved loans are excluded from the rates below. Overall bad rate 6.5% of 6,561 observed loans.

Rollover is not a headline flag (it did not beat the unflagged base rate in the first run); its numbers are under Context.

## All observed loans

| flag                     |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |
|:-------------------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|
| Hidden stress            |       252 |     59 | 23.4%      | 5.8%                  | 4.02x  | 13.8%    |
| Refi gap (projected NOI) |      2189 |    220 | 10.1%      | 4.7%                  | 2.13x  | 51.6%    |
| Refi gap (flat NOI)      |      2647 |    235 | 8.9%       | 4.9%                  | 1.82x  | 55.2%    |
| Stale value              |      1710 |    177 | 10.4%      | 5.1%                  | 2.02x  | 41.5%    |
| NOI at risk              |      2253 |    185 | 8.2%       | 5.6%                  | 1.47x  | 43.4%    |

## Loans whose test date has already passed (on or before Nov 2026): 269 loans, bad rate 39.4%

These are the loans for which the refinance test has actually happened. The first run left 185 of them unobserved. Most were a reading error: the latest filing still lists them with a payoff code but a blank balance, and the old rule treated a blank balance as missing before checking the code (fixed). Every one of the 185 was also checked in its deal's own ABS-EE filings for the last month it appears and the month after (outputs/qa/maturity_resolution.csv, one accession per loan: paid off 173, still unknown 9, matured unpaid, then left 2, loss or liquidation 1); the two sources agree, and 4 loans could only be settled from that check. 18 loans paid off more than 31 days after their test date and count as bad (matured unpaid until the payoff); counted clean instead, refi-gap lift would be 1.47x.

| flag                     |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |
|:-------------------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|
| Hidden stress            |        10 |      7 | 70.0%      | 38.2%                 | 1.83x  | 6.6%     |
| Refi gap (projected NOI) |        80 |     40 | 50.0%      | 34.9%                 | 1.43x  | 37.7%    |
| Refi gap (flat NOI)      |        89 |     42 | 47.2%      | 35.6%                 | 1.33x  | 39.6%    |
| Stale value              |        70 |     34 | 48.6%      | 36.2%                 | 1.34x  | 32.1%    |
| NOI at risk              |        85 |     39 | 45.9%      | 36.4%                 | 1.26x  | 36.8%    |

7 loans whose test date passed are still unknown after the EDGAR check. Bounds with all of them bad / all clean:

All unknown bad:

| flag                     |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |
|:-------------------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|
| Hidden stress            |        10 |      7 | 70.0%      | 39.8%                 | 1.76x  | 6.2%     |
| Refi gap (projected NOI) |        82 |     42 | 51.2%      | 36.6%                 | 1.4x   | 37.2%    |
| Refi gap (flat NOI)      |        93 |     46 | 49.5%      | 36.6%                 | 1.35x  | 40.7%    |
| Stale value              |        72 |     36 | 50.0%      | 37.7%                 | 1.32x  | 31.9%    |
| NOI at risk              |        87 |     41 | 47.1%      | 38.1%                 | 1.24x  | 36.3%    |

All unknown clean:

| flag                     |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |
|:-------------------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|
| Hidden stress            |        10 |      7 | 70.0%      | 37.2%                 | 1.88x  | 6.6%     |
| Refi gap (projected NOI) |        82 |     40 | 48.8%      | 34.0%                 | 1.43x  | 37.7%    |
| Refi gap (flat NOI)      |        93 |     42 | 45.2%      | 35.0%                 | 1.29x  | 39.6%    |
| Stale value              |        72 |     34 | 47.2%      | 35.3%                 | 1.34x  | 32.1%    |
| NOI at risk              |        87 |     39 | 44.8%      | 35.4%                 | 1.26x  | 36.8%    |

## Bad rate by refi-gap band (Dec 2023 base case, flat NOI; projected bands are in the NOI basis section)

All observed:

| band     |   loans | bad_rate   |
|:---------|--------:|:-----------|
| no gap   |    3914 | 4.9%       |
| 0-10%    |     902 | 6.2%       |
| 10-25%   |    1012 | 6.7%       |
| over 25% |     733 | 15.1%      |

Test date passed:

| band     |   loans | bad_rate   |
|:---------|--------:|:-----------|
| no gap   |     180 | 35.6%      |
| 0-10%    |      30 | 50.0%      |
| 10-25%   |      33 | 33.3%      |
| over 25% |      26 | 61.5%      |

## Refi gap on each NOI basis: flat vs projected

Projected (the app default) = today's NOI grown to the test date at the historical same-store growth measured only in the Dec 2023 filings (latest financials end 2023-10-31; type x CBSA, else type x state, else type national, min 10 loans), winsorized at the 5th / 95th percentile within type using the Dec 2023 ranked loans only (outputs/qa/projected_noi.md); growth tables leave out loans excluded from the screen (co-ops, defeased collateral, full defeasance). Flat (stress) = today's NOI held to the test date. No data after 2023-12-29 enters the growth rate. One loan's property type was backfilled from a later filing (type only). Same observed loans on both bases; nothing tuned.

All observed loans:

| flag                     |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |
|:-------------------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|
| Refi gap (flat NOI)      |      2647 |    235 | 8.9%       | 4.9%                  | 1.82x  | 55.2%    |
| Refi gap (projected NOI) |      2189 |    220 | 10.1%      | 4.7%                  | 2.13x  | 51.6%    |

|                          |   flagged, went bad |   flagged, did not |   not flagged, went bad |   not flagged, did not |
|:-------------------------|--------------------:|-------------------:|------------------------:|-----------------------:|
| Refi gap (flat NOI)      |                 235 |               2412 |                     191 |                   3723 |
| Refi gap (projected NOI) |                 220 |               1969 |                     206 |                   4166 |

Maturity test (test date passed by Nov 2026, 269 loans):

| flag                     |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |
|:-------------------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|
| Refi gap (flat NOI)      |        89 |     42 | 47.2%      | 35.6%                 | 1.33x  | 39.6%    |
| Refi gap (projected NOI) |        80 |     40 | 50.0%      | 34.9%                 | 1.43x  | 37.7%    |

|                          |   flagged, went bad |   flagged, did not |   not flagged, went bad |   not flagged, did not |
|:-------------------------|--------------------:|-------------------:|------------------------:|-----------------------:|
| Refi gap (flat NOI)      |                  42 |                 47 |                      64 |                    116 |
| Refi gap (projected NOI) |                  40 |                 40 |                      66 |                    123 |

Where the bases disagree (bad rate by cell). All observed:

|                |   loans | bad_rate   |
|:---------------|--------:|:-----------|
| both bases     |    2086 | 10.1%      |
| flat only      |     561 | 4.5%       |
| projected only |     103 | 9.7%       |
| neither        |    3811 | 4.7%       |

Test date passed:

|                |   loans | bad_rate   |
|:---------------|--------:|:-----------|
| both bases     |      80 | 50.0%      |
| flat only      |       9 | 22.2%      |
| projected only |     nan | nan        |
| neither        |     180 | 35.6%      |

Bounds for the 7 unknown loans (test date passed): Refi gap (flat NOI) lift 1.29x-1.35x; Refi gap (projected NOI) lift 1.40x-1.43x.

Late-payoff sensitivity (payoffs more than 31 days after the test date counted clean), refi-gap lift on matured loans: Refi gap (flat NOI) 1.47x, Refi gap (projected NOI) 1.56x.

Bad rate by projected-basis band (all observed):

| band_proj   |   loans | bad_rate   |
|:------------|--------:|:-----------|
| no gap      |    4372 | 4.7%       |
| 0-10%       |     711 | 7.2%       |
| 10-25%      |     795 | 7.9%       |
| over 25%    |     683 | 15.5%      |

Bad rate by projected-basis band (test date passed):

| band_proj   |   loans | bad_rate   |
|:------------|--------:|:-----------|
| no gap      |     189 | 34.9%      |
| 0-10%       |      22 | 63.6%      |
| 10-25%      |      33 | 30.3%      |
| over 25%    |      25 | 64.0%      |

Which basis predicted better: all observed loans, lift Refi gap (projected NOI) (2.13x vs 1.82x); share of bad loans caught Refi gap (flat NOI) (55.2% vs 51.6%). Maturity test, lift Refi gap (projected NOI) (1.43x vs 1.33x); share of bad loans caught Refi gap (flat NOI) (39.6% vs 37.7%). On matured loans the two bases differ by 9 flagged and 2 bad loans out of 269: too few to call a winner there. Verdict (all observed loans): Projected predicted better. Loans only the flat basis flags went bad at 4.5% (561 loans) vs 4.7% for loans neither basis flags; loans only the projected basis flags went bad at 9.7% (103 loans).

## Context: rollover (not predictive in backtest)

|                  | flag               |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |
|:-----------------|:-------------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|
| all observed     | Rollover (context) |      1606 |    109 | 6.8%       | 6.4%                  | 1.06x  | 25.6%    |
| test date passed | Rollover (context) |        67 |     21 | 31.3%      | 42.1%                 | 0.74x  | 19.8%    |

## Definitions

- Hit rate = bad outcomes among flagged loans. Base rate = bad outcomes among loans without that flag. Lift = hit rate / base rate. Recall = share of all bad outcomes that carried the flag in Dec 2023.
- Loans that left the pool with no liquidation code count as clean when the payoff date is on or before the test date (labeled 'clean (inferred)').

## Limits

- Public asset-level data starts with deals issued from late 2016, so most Dec 2023 loans have 10-year maturities in 2027 or later: only 276 reached their test date by Nov 2026. The all-loan table therefore mostly measures early distress, not the refinance itself.

## Flags that did not beat the unflagged base rate

- none
