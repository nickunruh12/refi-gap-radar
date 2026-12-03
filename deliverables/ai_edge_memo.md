# Refi Gap Radar AI edge memo

Answers to the three peer-review questions. Every figure comes from the project's QA reports (outputs/qa/).

## Is it specific?

Yes. The tool answers one question for one asset class. For each active conduit CMBS loan, how much of the balloon would a lender refinance at forward rates under the standards lenders are using now?

The output is a dollar gap, a binding test and a break-even rate for each of 8,394 loans, with the filing field behind every input. On the 4,043 loans with a gap, DSCR binds on 3,816, LTV on 208 and debt yield on 19. Coverage at the new rate is what stops most of these loans, which points the borrower toward a lender who can structure around DSCR or toward a paydown conversation.

## Can it be copied in a month?

Partly, and I'd rather say so. The filings are public and free. A strong analyst with Python could download them in a week.

The work that took the time is the part that makes the numbers right.

- Pari passu notes. Big loans are split across many trusts, and the filings disagree with each other. Aventura Mall shows up as 19 pieces in 13 deals, and MGM Grand as 16 pieces in 15 deals. The tool reconciles each group to one whole-loan balance and NOI. Without it, the same loan is counted many times or sized on the wrong NOI.
- Calibration. Hurdles come from the 903 loans originated in the last 12 months, by property type, set at the 10th and 90th percentiles. A naive build uses medians and overstates every gap.
- Rate math. Treasury yields are converted from semiannual to monthly-pay, forwards start at each loan's maturity, and Actual/360 interest is annualized at 365/360. Three real loans were hand-checked and the engine matched to the cent.
- The private path. Documents go to Claude for extraction, each value comes back with its page and quoted line, and nothing runs until the user confirms each field.

Trepp and CRED iQ sell loan-level CMBS data, and a subscriber could build a version of this inside their platform. The edge here is a sourced refinance answer for each loan, built only from public data, with a backtest behind it.

## Is there proof?

A backtest. We ran the tool as of 2023-12-29, using only data available on that date, and read outcomes from the November 2026 filings.

| Flag | Hit rate | Rate without the flag | Lift | Share of bad loans caught | Median lead |
|---|---|---|---|---|---|
| Refi gap | 9.0% | 4.2% | 2.1x | 61% | 20.6 months |
| Hidden stress | 20.9% | 5.5% | 3.8x | 15% | 20.5 months |
| Stale value | 9.5% | 5.2% | 1.8x | 37% | 20.4 months |
| NOI at risk | 8.4% | 5.2% | 1.6x | 45% | 21.3 months |
| Rollover | 7.1% | 6.0% | 1.2x | 27% | 22.7 months |

"Bad" means a special servicing transfer, 60+ days delinquent, a modification or extension, or still outstanding past maturity. Of the 6,581 observed loans, 6.2% went bad. Loans with a gap over 25% went bad at 15.4%, against 4.2% for loans with no gap.

Lead time is measured from the 2023-12-29 snapshot to the first bad event, so it is similar for every flag (flagged refi-gap loans 20.6 months, unflagged bad loans 21.4 months). It shows how far ahead the screen was, not that flagged loans failed sooner. There are two limits. First, public asset-level data starts with deals from late 2016, so only 314 of the December 2023 loans reached maturity by November 2026. On that subset the refi gap flag still beats unflagged loans, but by between 1.3x and 2.1x depending on how the 185 loans that left the files without a payoff code are counted. Second, rollover did not beat the base rate on the observed subset. Nothing was tuned after seeing outcomes.
