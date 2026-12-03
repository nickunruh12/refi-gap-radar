# Refi Gap Radar AI edge memo

Answers to the three peer-review questions, starting with the proof. Every figure comes from the project's QA reports (outputs/qa/).

## Is there proof?

Yes, a backtest. We ran the tool as of 2023-12-29, using only data available on that date, flagged the loans as of December 2023, and tracked outcomes through November 2026.

Loans flagged for hidden stress (current on payments, but NCF below debt service) went bad at 20.2%, about 3.6 times the 5.6% rate for loans without the flag. The refi-gap flag caught 60% of the loans that went bad.

| Flag | Hit rate | Rate without the flag | Lift | Share of bad loans caught |
|---|---|---|---|---|
| Hidden stress | 20.2% | 5.6% | 3.6x | 14% |
| Refi gap | 9.0% | 4.4% | 2.1x | 60% |
| Stale value | 10.4% | 4.7% | 2.2x | 46% |
| NOI at risk | 8.2% | 5.3% | 1.6x | 44% |

"Bad" means a special servicing transfer, 60+ days delinquent, a modification or extension, a loss, or still outstanding past maturity. Of the 6,851 loans we could follow, 6.3% went bad. Loans with a gap over 25% went bad at 15.4%, against 4.4% for loans with no gap.

The harder test is the 314 loans that actually reached maturity by November 2026, since that is when the refinance either happens or fails. 307 of them have a known outcome. Our first run could not see 185 of the 314; most were a reading error (the filing showed a payoff code next to a blank balance), and checking each loan against its deal's monthly filings settled 178 of the 185. On those 307 loans, the ones flagged with a refi gap went bad at 48.6%, against 27.2% for the rest (1.8x), and loans with a gap over 25% went bad at 64.7%. The 7 loans still unknown move that lift only between 1.74x and 1.78x.

There are limits. Public asset-level data starts with deals from late 2016, so the maturity test rests on a small sample. We also dropped a fifth signal, tenant rollover, from the headline because it did not beat the unflagged rate on loans that reached maturity (31.3% vs 35.4%); it stays in the tool as context. Nothing was tuned after seeing outcomes.

## Is it specific?

Yes. The tool answers one question for one asset class. For each active conduit CMBS loan, how much of the balloon would a lender refinance at forward rates under the standards lenders are using now?

The output is a dollar gap, a binding test and a break-even rate for each of 8,394 loans, with the filing field behind every input. On the 4,043 loans with a gap, DSCR binds on 3,816, LTV on 208 and debt yield on 19. Coverage at the new rate is what stops most of these loans, which points the borrower toward a lender who can structure around DSCR or toward a paydown conversation.

## Can it be copied in a month?

Partly, and I'd rather say so. The filings are public and free. A strong analyst with Python could download them in a week.

The work that took the time is the part that makes the numbers right.

- Pari passu notes. Big loans are split across many trusts, and the filings disagree with each other. Aventura Mall shows up as 19 pieces in 13 deals, and MGM Grand as 16 pieces in 15 deals. The tool reconciles each group to one whole-loan balance and NOI. Without it, the same loan is counted many times or sized on the wrong NOI.
- Calibration. Hurdles come from the 903 loans originated in the last 12 months, by property type, set at the 10th and 90th percentiles. A naive build uses medians and overstates every gap. A toggle shows the result at median hurdles for anyone who wants the typical lender instead.
- Rate math. Treasury yields are converted from semiannual to monthly-pay, forwards start at each loan's maturity, and Actual/360 interest is annualized at 365/360. Three real loans were hand-checked and the engine matched to the cent.
- Outcome tracking. Settling the loans that matured meant reading each deal's monthly filings around the month the loan disappeared, one filing accession per loan.
- The private path. Documents go to Claude for extraction, each value comes back with its page and quoted line, and nothing runs until the user confirms each field. On a 30-page OM it got all 22 fields right, including 15 it correctly reported as not in the document, for $0.13.

Trepp and CRED iQ sell loan-level CMBS data, and a subscriber could build a version of this inside their platform. The edge here is a sourced refinance answer for each loan, built only from public data, with a backtest behind it.
