# Backtest: flagged as of Dec 2023, outcomes tracked through Nov 2026

Flags computed with data known on 2023-12-29: Dec 2023 filings, the 2023-12-29 Treasury curve (forward rates), SOFR spot 2023-12-29 held flat for floating loans (labeled), and hurdles calibrated on loans originated in the 12 months before 2023-12-29. Nothing was tuned after seeing outcomes.

Outcome (bad) = after 2023-12-29: special servicing transfer, 60+ days delinquent or non-performing matured (status 2/3/5), matured or past ARD and still outstanding (including loans paid off more than 31 days after the test date), modification or extension, or left the pool by disposition / liquidation / DPO (codes 3/6/7). Codes from the SEC EDGAR ABS XML Technical Specification v1.4 (eis_ABS_CMBSAssetData.xsd).

Loans: 6,856 ranked in Dec 2023; outcomes: {'performing': 6064, 'bad': 426, 'clean': 321, 'unobserved': 45}. Unobserved loans are excluded from the rates below. Overall bad rate 6.3% of 6,811 observed loans.

Rollover is not a headline flag (it did not beat the unflagged base rate in the first run); its numbers are under Context.

## All observed loans

| flag          |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |
|:--------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|
| Hidden stress |       244 |     55 | 22.5%      | 5.6%                  | 3.99x  | 12.9%    |
| Refi gap      |      2767 |    250 | 9.0%       | 4.4%                  | 2.08x  | 58.7%    |
| Stale value   |      1788 |    185 | 10.3%      | 4.8%                  | 2.16x  | 43.4%    |
| NOI at risk   |      2254 |    185 | 8.2%       | 5.3%                  | 1.55x  | 43.4%    |

## Loans whose test date has already passed (on or before Nov 2026): 307 loans, bad rate 34.5%

These are the loans for which the refinance test has actually happened. The first run left 185 of them unobserved. Most were a reading error: the latest filing still lists them with a payoff code but a blank balance, and the old rule treated a blank balance as missing before checking the code (fixed). Every one of the 185 was also checked in its deal's own ABS-EE filings for the last month it appears and the month after (outputs/qa/maturity_resolution.csv, one accession per loan: paid off 173, still unknown 9, matured unpaid, then left 2, loss or liquidation 1); the two sources agree, and 4 loans could only be settled from that check. 18 loans paid off more than 31 days after their test date and count as bad (matured unpaid until the payoff); counted clean instead, refi-gap lift would be 2.04x.

| flag          |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |
|:--------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|
| Hidden stress |        10 |      7 | 70.0%      | 33.3%                 | 2.1x   | 6.6%     |
| Refi gap      |       104 |     50 | 48.1%      | 27.6%                 | 1.74x  | 47.2%    |
| Stale value   |        77 |     37 | 48.1%      | 30.0%                 | 1.6x   | 34.9%    |
| NOI at risk   |        85 |     39 | 45.9%      | 30.2%                 | 1.52x  | 36.8%    |

7 loans whose test date passed are still unknown after the EDGAR check. Bounds with all of them bad / all clean:

All unknown bad:

| flag          |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |
|:--------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|
| Hidden stress |        10 |      7 | 70.0%      | 34.9%                 | 2.01x  | 6.2%     |
| Refi gap      |       108 |     54 | 50.0%      | 28.6%                 | 1.75x  | 47.8%    |
| Stale value   |        79 |     39 | 49.4%      | 31.5%                 | 1.57x  | 34.5%    |
| NOI at risk   |        87 |     41 | 47.1%      | 31.7%                 | 1.49x  | 36.3%    |

All unknown clean:

| flag          |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |
|:--------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|
| Hidden stress |        10 |      7 | 70.0%      | 32.6%                 | 2.15x  | 6.6%     |
| Refi gap      |       108 |     50 | 46.3%      | 27.2%                 | 1.7x   | 47.2%    |
| Stale value   |        79 |     37 | 46.8%      | 29.4%                 | 1.6x   | 34.9%    |
| NOI at risk   |        87 |     39 | 44.8%      | 29.5%                 | 1.52x  | 36.8%    |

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
