# Backtest: flagged as of Dec 2023, outcomes tracked through Nov 2026

Flags computed with data known on 2023-12-29: Dec 2023 filings, the 2023-12-29 Treasury curve (forward rates), SOFR spot 2023-12-29 held flat for floating loans (labeled), and hurdles calibrated on loans originated in the 12 months before 2023-12-29. Nothing was tuned after seeing outcomes.

Outcome (bad) = after 2023-12-29: special servicing transfer, 60+ days delinquent or non-performing matured (status 2/3/5), matured or past ARD and still outstanding (including loans paid off more than 31 days after the test date), modification or extension, or left the pool by disposition / liquidation / DPO (codes 3/6/7). Codes from the SEC EDGAR ABS XML Technical Specification v1.4 (eis_ABS_CMBSAssetData.xsd).

Loans: 6,605 ranked in Dec 2023; outcomes: {'performing': 5861, 'bad': 426, 'clean': 274, 'unobserved': 44}. Unobserved loans are excluded from the rates below. Overall bad rate 6.5% of 6,561 observed loans.

Rollover is not a headline flag (it did not beat the unflagged base rate in the first run); its numbers are under Context.

## All observed loans

| flag                     |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |
|:-------------------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|
| Hidden stress            |       252 |     59 | 23.4%      | 5.8%                  | 4.02x  | 13.8%    |
| Refi gap (projected NOI) |      2238 |    230 | 10.3%      | 4.5%                  | 2.27x  | 54.0%    |
| Refi gap (flat NOI)      |      2712 |    249 | 9.2%       | 4.6%                  | 2.0x   | 58.5%    |
| Stale value              |      1755 |    185 | 10.5%      | 5.0%                  | 2.1x   | 43.4%    |
| NOI at risk              |      2252 |    185 | 8.2%       | 5.6%                  | 1.47x  | 43.4%    |

## Loans whose test date has already passed (on or before Nov 2026): 269 loans, bad rate 39.4%

These are the loans for which the refinance test has actually happened. The first run left 185 of them unobserved. Most were a reading error: the latest filing still lists them with a payoff code but a blank balance, and the old rule treated a blank balance as missing before checking the code (fixed). Every one of the 185 was also checked in its deal's own ABS-EE filings for the last month it appears and the month after (outputs/qa/maturity_resolution.csv, one accession per loan: paid off 173, still unknown 9, matured unpaid, then left 2, loss or liquidation 1); the two sources agree, and 4 loans could only be settled from that check. 18 loans paid off more than 31 days after their test date and count as bad (matured unpaid until the payoff); counted clean instead, refi-gap lift would be 1.72x.

| flag                     |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |
|:-------------------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|
| Hidden stress            |        10 |      7 | 70.0%      | 38.2%                 | 1.83x  | 6.6%     |
| Refi gap (projected NOI) |        91 |     47 | 51.6%      | 33.1%                 | 1.56x  | 44.3%    |
| Refi gap (flat NOI)      |        99 |     49 | 49.5%      | 33.5%                 | 1.48x  | 46.2%    |
| Stale value              |        74 |     37 | 50.0%      | 35.4%                 | 1.41x  | 34.9%    |
| NOI at risk              |        85 |     39 | 45.9%      | 36.4%                 | 1.26x  | 36.8%    |

7 loans whose test date passed are still unknown after the EDGAR check. Bounds with all of them bad / all clean:

All unknown bad:

| flag                     |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |
|:-------------------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|
| Hidden stress            |        10 |      7 | 70.0%      | 39.8%                 | 1.76x  | 6.2%     |
| Refi gap (projected NOI) |        93 |     49 | 52.7%      | 35.0%                 | 1.51x  | 43.4%    |
| Refi gap (flat NOI)      |       103 |     53 | 51.5%      | 34.7%                 | 1.48x  | 46.9%    |
| Stale value              |        76 |     39 | 51.3%      | 37.0%                 | 1.39x  | 34.5%    |
| NOI at risk              |        87 |     41 | 47.1%      | 38.1%                 | 1.24x  | 36.3%    |

All unknown clean:

| flag                     |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |
|:-------------------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|
| Hidden stress            |        10 |      7 | 70.0%      | 37.2%                 | 1.88x  | 6.6%     |
| Refi gap (projected NOI) |        93 |     47 | 50.5%      | 32.2%                 | 1.57x  | 44.3%    |
| Refi gap (flat NOI)      |       103 |     49 | 47.6%      | 32.9%                 | 1.44x  | 46.2%    |
| Stale value              |        76 |     37 | 48.7%      | 34.5%                 | 1.41x  | 34.9%    |
| NOI at risk              |        87 |     39 | 44.8%      | 35.4%                 | 1.26x  | 36.8%    |

## Bad rate by refi-gap band (Dec 2023 base case, flat NOI; projected bands are in the NOI basis section)

All observed:

| band     |   loans | bad_rate   |
|:---------|--------:|:-----------|
| no gap   |    3849 | 4.6%       |
| 0-10%    |     930 | 6.7%       |
| 10-25%   |    1027 | 6.5%       |
| over 25% |     755 | 15.9%      |

Test date passed:

| band     |   loans | bad_rate   |
|:---------|--------:|:-----------|
| no gap   |     170 | 33.5%      |
| 0-10%    |      31 | 51.6%      |
| 10-25%   |      38 | 34.2%      |
| over 25% |      30 | 66.7%      |

## Refi gap on each NOI basis: flat vs projected

Projected (the app default) = today's NOI grown to the test date at the historical same-store growth measured only in the Dec 2023 filings (latest financials end 2023-10-31; type x CBSA, else type x state, else type national, min 10 loans), winsorized at the 5th / 95th percentile within type using the Dec 2023 ranked loans only (outputs/qa/projected_noi.md); growth tables leave out loans excluded from the screen (co-ops, defeased collateral, full defeasance). Flat (stress) = today's NOI held to the test date. No data after 2023-12-29 enters the growth rate. One loan's property type was backfilled from a later filing (type only). Same observed loans on both bases; nothing tuned.

All observed loans:

| flag                     |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |
|:-------------------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|
| Refi gap (flat NOI)      |      2712 |    249 | 9.2%       | 4.6%                  | 2.0x   | 58.5%    |
| Refi gap (projected NOI) |      2238 |    230 | 10.3%      | 4.5%                  | 2.27x  | 54.0%    |

|                          |   flagged, went bad |   flagged, did not |   not flagged, went bad |   not flagged, did not |
|:-------------------------|--------------------:|-------------------:|------------------------:|-----------------------:|
| Refi gap (flat NOI)      |                 249 |               2463 |                     177 |                   3672 |
| Refi gap (projected NOI) |                 230 |               2008 |                     196 |                   4127 |

Maturity test (test date passed by Nov 2026, 269 loans):

| flag                     |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |
|:-------------------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|
| Refi gap (flat NOI)      |        99 |     49 | 49.5%      | 33.5%                 | 1.48x  | 46.2%    |
| Refi gap (projected NOI) |        91 |     47 | 51.6%      | 33.1%                 | 1.56x  | 44.3%    |

|                          |   flagged, went bad |   flagged, did not |   not flagged, went bad |   not flagged, did not |
|:-------------------------|--------------------:|-------------------:|------------------------:|-----------------------:|
| Refi gap (flat NOI)      |                  49 |                 50 |                      57 |                    113 |
| Refi gap (projected NOI) |                  47 |                 44 |                      59 |                    119 |

Where the bases disagree (bad rate by cell). All observed:

|                |   loans | bad_rate   |
|:---------------|--------:|:-----------|
| both bases     |    2138 | 10.4%      |
| flat only      |     574 | 4.5%       |
| projected only |     100 | 7.0%       |
| neither        |    3749 | 4.5%       |

Test date passed:

|                |   loans | bad_rate   |
|:---------------|--------:|:-----------|
| both bases     |      91 | 51.6%      |
| flat only      |       8 | 25.0%      |
| projected only |     nan | nan        |
| neither        |     170 | 33.5%      |

Bounds for the 7 unknown loans (test date passed): Refi gap (flat NOI) lift 1.44x-1.48x; Refi gap (projected NOI) lift 1.51x-1.57x.

Late-payoff sensitivity (payoffs more than 31 days after the test date counted clean), refi-gap lift on matured loans: Refi gap (flat NOI) 1.72x, Refi gap (projected NOI) 1.79x.

Bad rate by projected-basis band (all observed):

| band_proj   |   loans | bad_rate   |
|:------------|--------:|:-----------|
| no gap      |    4323 | 4.5%       |
| 0-10%       |     707 | 6.5%       |
| 10-25%      |     828 | 8.6%       |
| over 25%    |     703 | 16.1%      |

Bad rate by projected-basis band (test date passed):

| band_proj   |   loans | bad_rate   |
|:------------|--------:|:-----------|
| no gap      |     178 | 33.1%      |
| 0-10%       |      24 | 58.3%      |
| 10-25%      |      38 | 36.8%      |
| over 25%    |      29 | 65.5%      |

Which basis predicted better: all observed loans, lift Refi gap (projected NOI) (2.27x vs 2.00x); share of bad loans caught Refi gap (flat NOI) (58.5% vs 54.0%). Maturity test, lift Refi gap (projected NOI) (1.56x vs 1.48x); share of bad loans caught Refi gap (flat NOI) (46.2% vs 44.3%). On matured loans the two bases differ by 8 flagged and 2 bad loans out of 269: too few to call a winner there. Verdict (all observed loans): Projected predicted better. Loans only the flat basis flags went bad at 4.5% (574 loans) vs 4.5% for loans neither basis flags; loans only the projected basis flags went bad at 7.0% (100 loans).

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
