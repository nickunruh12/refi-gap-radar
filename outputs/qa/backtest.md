# Backtest: flagged as of Dec 2023, outcomes tracked through Nov 2026

Flags computed with data known on 2023-12-29: Dec 2023 filings, the 2023-12-29 Treasury curve (forward rates), SOFR spot 2023-12-29 held flat for floating loans (labeled), and hurdles calibrated on loans originated in the 12 months before 2023-12-29. Nothing was tuned after seeing outcomes.

Outcome (bad) = after 2023-12-29: special servicing transfer, 60+ days delinquent or non-performing matured (status 2/3/5), matured or past ARD and still outstanding (including loans paid off more than 31 days after the test date), modification or extension, or left the pool by disposition / liquidation / DPO (codes 3/6/7). Codes from the SEC EDGAR ABS XML Technical Specification v1.4 (eis_ABS_CMBSAssetData.xsd).

Loans: 6,896 ranked in Dec 2023; outcomes: {'performing': 6100, 'bad': 430, 'clean': 321, 'unobserved': 45}. Unobserved loans are excluded from the rates below. Overall bad rate 6.3% of 6,851 observed loans.

Rollover is not a headline flag (it did not beat the unflagged base rate in the first run); its numbers are under Context.

## All observed loans

| flag          |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |
|:--------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|
| Hidden stress |       307 |     62 | 20.2%      | 5.6%                  | 3.59x  | 14.4%    |
| Refi gap      |      2852 |    256 | 9.0%       | 4.4%                  | 2.06x  | 59.5%    |
| Stale value   |      1888 |    196 | 10.4%      | 4.7%                  | 2.2x   | 45.6%    |
| NOI at risk   |      2269 |    187 | 8.2%       | 5.3%                  | 1.55x  | 43.5%    |

## Loans whose test date has already passed (on or before Nov 2026): 307 loans, bad rate 34.5%

These are the loans for which the refinance test has actually happened. The first run left 185 of them unobserved. Most were a reading error: the latest filing still lists them with a payoff code but a blank balance, and the old rule treated a blank balance as missing before checking the code (fixed). Every one of the 185 was also checked in its deal's own ABS-EE filings for the last month it appears and the month after (outputs/qa/maturity_resolution.csv, one accession per loan: paid off 173, still unknown 9, matured unpaid, then left 2, loss or liquidation 1); the two sources agree, and 4 loans could only be settled from that check. 18 loans paid off more than 31 days after their test date and count as bad (matured unpaid until the payoff); counted clean instead, refi-gap lift would be 2.11x.

| flag          |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |
|:--------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|
| Hidden stress |        11 |      7 | 63.6%      | 33.4%                 | 1.9x   | 6.6%     |
| Refi gap      |       105 |     51 | 48.6%      | 27.2%                 | 1.78x  | 48.1%    |
| Stale value   |        79 |     39 | 49.4%      | 29.4%                 | 1.68x  | 36.8%    |
| NOI at risk   |        86 |     40 | 46.5%      | 29.9%                 | 1.56x  | 37.7%    |

7 loans whose test date passed are still unknown after the EDGAR check. Bounds with all of them bad / all clean:

All unknown bad:

| flag          |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |
|:--------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|
| Hidden stress |        11 |      7 | 63.6%      | 35.0%                 | 1.82x  | 6.2%     |
| Refi gap      |       109 |     55 | 50.5%      | 28.3%                 | 1.78x  | 48.7%    |
| Stale value   |        82 |     42 | 51.2%      | 30.6%                 | 1.67x  | 37.2%    |
| NOI at risk   |        88 |     42 | 47.7%      | 31.4%                 | 1.52x  | 37.2%    |

All unknown clean:

| flag          |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |
|:--------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|
| Hidden stress |        11 |      7 | 63.6%      | 32.7%                 | 1.95x  | 6.6%     |
| Refi gap      |       109 |     51 | 46.8%      | 26.8%                 | 1.74x  | 48.1%    |
| Stale value   |        82 |     39 | 47.6%      | 28.9%                 | 1.65x  | 36.8%    |
| NOI at risk   |        88 |     40 | 45.5%      | 29.2%                 | 1.56x  | 37.7%    |

## Bad rate by refi-gap band (Dec 2023 base case)

All observed:

| band     |   loans | bad_rate   |
|:---------|--------:|:-----------|
| no gap   |    3993 | 4.4%       |
| 0-10%    |     949 | 6.2%       |
| 10-25%   |    1063 | 6.4%       |
| over 25% |     840 | 15.4%      |

Test date passed:

| band     |   loans | bad_rate   |
|:---------|--------:|:-----------|
| no gap   |     202 | 27.2%      |
| 0-10%    |      33 | 48.5%      |
| 10-25%   |      38 | 34.2%      |
| over 25% |      34 | 64.7%      |

## Context: rollover (not predictive in backtest)

|                  | flag               |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |
|:-----------------|:-------------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|
| all observed     | Rollover (context) |      1608 |    109 | 6.8%       | 6.1%                  | 1.11x  | 25.3%    |
| test date passed | Rollover (context) |        67 |     21 | 31.3%      | 35.4%                 | 0.88x  | 19.8%    |

## Definitions

- Hit rate = bad outcomes among flagged loans. Base rate = bad outcomes among loans without that flag. Lift = hit rate / base rate. Recall = share of all bad outcomes that carried the flag in Dec 2023.
- Loans that left the pool with no liquidation code count as clean when the payoff date is on or before the test date (labeled 'clean (inferred)').

## Limits

- Public asset-level data starts with deals issued from late 2016, so most Dec 2023 loans have 10-year maturities in 2027 or later: only 314 reached their test date by Nov 2026. The all-loan table therefore mostly measures early distress, not the refinance itself.

## Flags that did not beat the unflagged base rate

- none
