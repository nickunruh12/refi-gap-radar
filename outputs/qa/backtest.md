# Backtest: flagged as of Dec 2023, outcomes tracked through Nov 2026

Flags computed with data known on 2023-12-29: Dec 2023 filings, the 2023-12-29 Treasury curve (forward rates), SOFR spot 2023-12-29 held flat for floating loans (labeled), and hurdles calibrated on loans originated in the 12 months before 2023-12-29. Nothing was tuned after seeing outcomes.

Outcome (bad) = after 2023-12-29: special servicing transfer, 60+ days delinquent or non-performing matured (status 2/3/5), matured or past ARD and still outstanding (including loans paid off more than 31 days after the test date), modification or extension, or left the pool by disposition / liquidation / DPO (codes 3/6/7). Codes from the SEC EDGAR ABS XML Technical Specification v1.4 (eis_ABS_CMBSAssetData.xsd).

Loans: 6,525 ranked in Dec 2023; outcomes: {'performing': 5800, 'bad': 411, 'clean': 270, 'unobserved': 44}. Unobserved loans are excluded from the rates below. Overall bad rate 6.3% of 6,481 observed loans.

Rollover is not a headline flag (it did not beat the unflagged base rate in the first run); its numbers are under Context.

## All observed loans

| flag                     |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |
|:-------------------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|
| Hidden stress            |       238 |     53 | 22.3%      | 5.7%                  | 3.88x  | 12.9%    |
| Refi gap (projected NOI) |      2170 |    216 | 10.0%      | 4.5%                  | 2.2x   | 52.6%    |
| Refi gap (flat NOI)      |      2624 |    230 | 8.8%       | 4.7%                  | 1.87x  | 56.0%    |
| Stale value              |      1686 |    171 | 10.1%      | 5.0%                  | 2.03x  | 41.6%    |
| NOI at risk              |      2230 |    181 | 8.1%       | 5.4%                  | 1.5x   | 44.0%    |

## Loans whose test date has already passed (on or before Nov 2026): 260 loans, bad rate 38.5%

These are the loans for which the refinance test has actually happened. The first run left 185 of them unobserved. Most were a reading error: the latest filing still lists them with a payoff code but a blank balance, and the old rule treated a blank balance as missing before checking the code (fixed). Every one of the 185 was also checked in its deal's own ABS-EE filings for the last month it appears and the month after (outputs/qa/maturity_resolution.csv, one accession per loan: paid off 173, still unknown 9, matured unpaid, then left 2, loss or liquidation 1); the two sources agree, and 4 loans could only be settled from that check. 17 loans paid off more than 31 days after their test date and count as bad (matured unpaid until the payoff); counted clean instead, refi-gap lift would be 1.50x.

| flag                     |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |
|:-------------------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|
| Hidden stress            |         9 |      6 | 66.7%      | 37.5%                 | 1.78x  | 6.0%     |
| Refi gap (projected NOI) |        80 |     40 | 50.0%      | 33.3%                 | 1.5x   | 40.0%    |
| Refi gap (flat NOI)      |        88 |     41 | 46.6%      | 34.3%                 | 1.36x  | 41.0%    |
| Stale value              |        69 |     33 | 47.8%      | 35.1%                 | 1.36x  | 33.0%    |
| NOI at risk              |        82 |     36 | 43.9%      | 36.0%                 | 1.22x  | 36.0%    |

7 loans whose test date passed are still unknown after the EDGAR check. Bounds with all of them bad / all clean:

All unknown bad:

| flag                     |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |
|:-------------------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|
| Hidden stress            |         9 |      6 | 66.7%      | 39.1%                 | 1.7x   | 5.6%     |
| Refi gap (projected NOI) |        82 |     42 | 51.2%      | 35.1%                 | 1.46x  | 39.3%    |
| Refi gap (flat NOI)      |        92 |     45 | 48.9%      | 35.4%                 | 1.38x  | 42.1%    |
| Stale value              |        71 |     35 | 49.3%      | 36.7%                 | 1.34x  | 32.7%    |
| NOI at risk              |        84 |     38 | 45.2%      | 37.7%                 | 1.2x   | 35.5%    |

All unknown clean:

| flag                     |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |
|:-------------------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|
| Hidden stress            |         9 |      6 | 66.7%      | 36.4%                 | 1.83x  | 6.0%     |
| Refi gap (projected NOI) |        82 |     40 | 48.8%      | 32.4%                 | 1.5x   | 40.0%    |
| Refi gap (flat NOI)      |        92 |     41 | 44.6%      | 33.7%                 | 1.32x  | 41.0%    |
| Stale value              |        71 |     33 | 46.5%      | 34.2%                 | 1.36x  | 33.0%    |
| NOI at risk              |        84 |     36 | 42.9%      | 35.0%                 | 1.23x  | 36.0%    |

## Bad rate by refi-gap band (Dec 2023 base case, flat NOI; projected bands are in the NOI basis section)

All observed:

| band     |   loans | bad_rate   |
|:---------|--------:|:-----------|
| no gap   |    3857 | 4.7%       |
| 0-10%    |     893 | 6.3%       |
| 10-25%   |    1006 | 6.6%       |
| over 25% |     725 | 14.9%      |

Test date passed:

| band     |   loans | bad_rate   |
|:---------|--------:|:-----------|
| no gap   |     172 | 34.3%      |
| 0-10%    |      30 | 50.0%      |
| 10-25%   |      33 | 33.3%      |
| over 25% |      25 | 60.0%      |

## Refi gap on each NOI basis: flat vs projected

Projected (the app default) = today's NOI grown to the test date at the historical same-store growth measured only in the Dec 2023 filings (latest financials end 2023-10-31; type x CBSA, else type x state, else type national, min 10 loans), winsorized at the 5th / 95th percentile within type using the Dec 2023 ranked loans only (outputs/qa/projected_noi.md); growth tables leave out loans excluded from the screen (co-ops, defeased collateral, full defeasance). Flat (stress) = today's NOI held to the test date. No data after 2023-12-29 enters the growth rate. One loan's property type was backfilled from a later filing (type only). Same observed loans on both bases; nothing tuned.

All observed loans:

| flag                     |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |
|:-------------------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|
| Refi gap (flat NOI)      |      2624 |    230 | 8.8%       | 4.7%                  | 1.87x  | 56.0%    |
| Refi gap (projected NOI) |      2170 |    216 | 10.0%      | 4.5%                  | 2.2x   | 52.6%    |

|                          |   flagged, went bad |   flagged, did not |   not flagged, went bad |   not flagged, did not |
|:-------------------------|--------------------:|-------------------:|------------------------:|-----------------------:|
| Refi gap (flat NOI)      |                 230 |               2394 |                     181 |                   3676 |
| Refi gap (projected NOI) |                 216 |               1954 |                     195 |                   4116 |

Maturity test (test date passed by Nov 2026, 260 loans):

| flag                     |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |
|:-------------------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|
| Refi gap (flat NOI)      |        88 |     41 | 46.6%      | 34.3%                 | 1.36x  | 41.0%    |
| Refi gap (projected NOI) |        80 |     40 | 50.0%      | 33.3%                 | 1.5x   | 40.0%    |

|                          |   flagged, went bad |   flagged, did not |   not flagged, went bad |   not flagged, did not |
|:-------------------------|--------------------:|-------------------:|------------------------:|-----------------------:|
| Refi gap (flat NOI)      |                  41 |                 47 |                      59 |                    113 |
| Refi gap (projected NOI) |                  40 |                 40 |                      60 |                    120 |

Where the bases disagree (bad rate by cell). All observed:

|                |   loans | bad_rate   |
|:---------------|--------:|:-----------|
| both bases     |    2064 | 9.9%       |
| flat only      |     560 | 4.5%       |
| projected only |     106 | 10.4%      |
| neither        |    3751 | 4.5%       |

Test date passed:

|                |   loans | bad_rate   |
|:---------------|--------:|:-----------|
| both bases     |      79 | 49.4%      |
| flat only      |       9 | 22.2%      |
| projected only |       1 | 100.0%     |
| neither        |     171 | 33.9%      |

Bounds for the 7 unknown loans (test date passed): Refi gap (flat NOI) lift 1.32x-1.38x; Refi gap (projected NOI) lift 1.46x-1.50x.

Late-payoff sensitivity (payoffs more than 31 days after the test date counted clean), refi-gap lift on matured loans: Refi gap (flat NOI) 1.50x, Refi gap (projected NOI) 1.64x.

Bad rate by projected-basis band (all observed):

| band_proj   |   loans | bad_rate   |
|:------------|--------:|:-----------|
| no gap      |    4311 | 4.5%       |
| 0-10%       |     708 | 7.2%       |
| 10-25%      |     785 | 7.9%       |
| over 25%    |     677 | 15.2%      |

Bad rate by projected-basis band (test date passed):

| band_proj   |   loans | bad_rate   |
|:------------|--------:|:-----------|
| no gap      |     180 | 33.3%      |
| 0-10%       |      23 | 65.2%      |
| 10-25%      |      33 | 30.3%      |
| over 25%    |      24 | 62.5%      |

Which basis predicted better: all observed loans, lift Refi gap (projected NOI) (2.20x vs 1.87x); share of bad loans caught Refi gap (flat NOI) (56.0% vs 52.6%). Maturity test, lift Refi gap (projected NOI) (1.50x vs 1.36x); share of bad loans caught Refi gap (flat NOI) (41.0% vs 40.0%). On matured loans the two bases differ by 8 flagged and 1 bad loans out of 260: too few to call a winner there. Verdict (all observed loans): Projected predicted better. Loans only the flat basis flags went bad at 4.5% (560 loans) vs 4.5% for loans neither basis flags; loans only the projected basis flags went bad at 10.4% (106 loans).

## Context: rollover (not predictive in backtest)

|                  | flag               |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |
|:-----------------|:-------------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|
| all observed     | Rollover (context) |      1597 |    108 | 6.8%       | 6.2%                  | 1.09x  | 26.3%    |
| test date passed | Rollover (context) |        65 |     20 | 30.8%      | 41.0%                 | 0.75x  | 20.0%    |

## Definitions

- Hit rate = bad outcomes among flagged loans. Base rate = bad outcomes among loans without that flag. Lift = hit rate / base rate. Recall = share of all bad outcomes that carried the flag in Dec 2023.
- Loans that left the pool with no liquidation code count as clean when the payoff date is on or before the test date (labeled 'clean (inferred)').

## Limits

- Public asset-level data starts with deals issued from late 2016, so most Dec 2023 loans have 10-year maturities in 2027 or later: only 267 reached their test date by Nov 2026. The all-loan table therefore mostly measures early distress, not the refinance itself.

## Flags that did not beat the unflagged base rate

- none
