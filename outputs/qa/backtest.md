# Backtest: Dec 2023 snapshot, outcomes through the latest filing (Nov 2026)

Flags computed with data known on 2023-12-29: Dec 2023 filings, the 2023-12-29 Treasury curve (forward rates), SOFR spot 2023-12-29 held flat for floating loans (labeled), and hurdles calibrated on loans originated in the 12 months before 2023-12-29. Nothing was tuned after seeing outcomes.

Outcome (bad) = after 2023-12-29: special servicing transfer, 60+ days delinquent or non-performing matured (status 2/3/5), matured or past ARD and still outstanding, modification or extension, or left the pool by disposition / liquidation / DPO (codes 3/6/7). Codes from the SEC EDGAR ABS XML Technical Specification v1.4 (eis_ABS_CMBSAssetData.xsd).

Loans: 6,896 ranked in Dec 2023; outcomes: {'performing': 6100, 'bad': 410, 'unobserved': 315, 'clean': 71}. Unobserved loans are excluded from the rates below. Overall bad rate 6.2% of 6,581 observed loans.

## All observed loans

| flag          |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |   median_lead_months |
|:--------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|---------------------:|
| Rollover      |      1543 |    109 | 7.1%       | 6.0%                  | 1.18x  | 26.6%    |                 22.7 |
| Hidden stress |       297 |     62 | 20.9%      | 5.5%                  | 3.77x  | 15.1%    |                 20.5 |
| Refi gap      |      2778 |    250 | 9.0%       | 4.2%                  | 2.14x  | 61.0%    |                 20.6 |
| Stale value   |      1580 |    150 | 9.5%       | 5.2%                  | 1.83x  | 36.6%    |                 20.4 |
| NOI at risk   |      2190 |    183 | 8.4%       | 5.2%                  | 1.62x  | 44.6%    |                 21.3 |

## Loans whose test date has already passed (on or before Nov 2026): 129 loans, bad rate 66.7%

These are the loans for which the refinance test has actually happened, so the refi-gap flag is judged on its own terms here.

| flag          |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |   median_lead_months |
|:--------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|---------------------:|
| Rollover      |        35 |     21 | 60.0%      | 69.1%                 | 0.87x  | 24.4%    |                32.3  |
| Hidden stress |         7 |      7 | 100.0%     | 64.8%                 | 1.54x  | 8.1%     |                31.2  |
| Refi gap      |        59 |     45 | 76.3%      | 58.6%                 | 1.3x   | 52.3%    |                25.8  |
| Stale value   |        35 |     26 | 74.3%      | 63.8%                 | 1.16x  | 30.2%    |                24.6  |
| NOI at risk   |        48 |     36 | 75.0%      | 61.7%                 | 1.22x  | 41.9%    |                28.35 |

Other bound: all 314 loans whose test date passed, with the 185 that left the files without a payoff code counted as clean (bad rate 27.4%). The truth lies between the two tables.

| flag          |   flagged |   hits | hit_rate   | base_rate_unflagged   | lift   | recall   |   median_lead_months |
|:--------------|----------:|-------:|:-----------|:----------------------|:-------|:---------|---------------------:|
| Rollover      |        68 |     21 | 30.9%      | 26.4%                 | 1.17x  | 24.4%    |                32.3  |
| Hidden stress |        11 |      7 | 63.6%      | 26.1%                 | 2.44x  | 8.1%     |                31.2  |
| Refi gap      |       109 |     45 | 41.3%      | 20.0%                 | 2.06x  | 52.3%    |                25.8  |
| Stale value   |        68 |     26 | 38.2%      | 24.4%                 | 1.57x  | 30.2%    |                24.6  |
| NOI at risk   |        88 |     36 | 40.9%      | 22.1%                 | 1.85x  | 41.9%    |                28.35 |

Share of loans carrying each flag, observed vs unobserved (test date passed): Rollover 27% observed vs 18% unobserved; Hidden stress 5% observed vs 2% unobserved; Refi gap 46% observed vs 27% unobserved; Stale value 27% observed vs 18% unobserved; NOI at risk 37% observed vs 22% unobserved. Unobserved loans carried fewer flags, consistent with payoffs dropping out of the files, so the observed-only table likely overstates bad rates.

## Bad rate by refi-gap band (Dec 2023 base case)

All observed:

| band     |   loans |   bad_rate |
|:---------|--------:|-----------:|
| no gap   |    3797 |  0.0421385 |
| 0-10%    |     925 |  0.0616216 |
| 10-25%   |    1035 |  0.0647343 |
| over 25% |     818 |  0.154034  |

Test date passed:

| band     |   loans |   bad_rate |
|:---------|--------:|-----------:|
| no gap   |      70 |   0.585714 |
| 0-10%    |      17 |   0.823529 |
| 10-25%   |      22 |   0.545455 |
| over 25% |      20 |   0.95     |

## Definitions

- Hit rate = bad outcomes among flagged loans. Base rate = bad outcomes among loans without that flag. Lift = hit rate / base rate. Recall = share of all bad outcomes that carried the flag in Dec 2023. Lead time = months from 2023-12-29 to the first bad event, for flagged loans that went bad.
- Loans that left the pool with no liquidation code count as clean when the payoff date is on or before the test date (labeled 'clean (inferred)').

## Limits

- Public asset-level data starts with deals issued from late 2016, so most Dec 2023 loans have 10-year maturities in 2027 or later: only 314 reached their test date by Nov 2026. The all-loan table therefore mostly measures early distress, not the refinance itself.
- 185 loans whose test date passed are no longer in the latest filing and carry no payoff code; they are excluded as unobserved. Their deals still file, so most were probably paid off and dropped. Both bounds are shown above. A per-loan check of each loan's last filing would settle it (not done).

## Flags that did not beat the unflagged base rate

- Rollover (loans tested by now)
