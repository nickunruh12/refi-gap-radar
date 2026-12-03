# Refi Gap Radar

Which CMBS loans can't refinance at maturity, by how much, and why.

## Proof

We froze the tool as of December 2023 (December 2023 filings, rates and hurdles), flagged loans as of that date, and tracked what happened to each loan through November 2026. Loans flagged for hidden stress (current on payments, but NCF below debt service) went bad at 20.2%, about 3.6 times the 5.6% rate for unflagged loans. The refi-gap flag caught 60% of the loans that went bad (special servicing, 60+ days delinquent, modification, extension, loss or default at maturity).

On the 307 loans that reached maturity by November 2026 with a known outcome, loans flagged with a refi gap went bad at 48.6%, against 27.2% for the rest. Loans with a gap over 25% went bad at 64.7%.

## The problem

Of the 8,394 active conduit CMBS loans we can test from public filings, 4,043 (48%) would not refinance at their full balloon if they had to do it at today's forward rates and today's lending standards. Together they are short $35.7bn on $145.6bn of balloons. 979 of those loans come due by the end of 2028, with $9.8bn of gap between them.

Most of these loans are still current. The servicer reports them as performing until the day they mature and the borrower can't pay off the balance. By then the options are an extension, a modification or a paydown nobody planned for.

## Who it's for

Debt brokers and lender origination teams who want to call a borrower 18 to 24 months before maturity, with the numbers already run. Also CMBS investors and special servicers who want to know which loans in a pool will struggle at maturity, ranked.

## What it does

Refi Gap Radar reads every CMBS trust's latest Schedule AL filing on SEC EDGAR and runs each loan through the refinance a lender would actually underwrite.

- It rolls the current balance forward to the maturity date (or the ARD) to get the balloon.
- It prices a new loan at the forward Treasury or SOFR rate for that date plus a spread by property type.
- It sizes the new loan on DSCR, debt yield and LTV, with hurdles taken from the loans actually originated in the last 12 months.
- It reports the gap in dollars and as a share of the balloon, the test that binds, and the rate at which the gap would close.

Each loan also carries separate flags for hidden stress (current on payments but NCF below debt service), stale value (implied LTV above 75%, or value down more than 25% since securitization) and NOI at risk if the largest tenant leaves. Tenant rollover before maturity is shown as context; it did not predict outcomes in the backtest.

For a loan you hold privately, upload the OM, T-12, rent roll and loan documents. The tool pulls each term with the page and line it came from, you confirm every value, and the same engine runs it against a cohort of similar public loans.

## How it works

1. Pull the latest asset-level filing for each of 364 CMBS trusts and combine pari passu pieces into one row per loan (12,379 unique loans).
2. Set aside full defeasance, co-ops and loans that are already in trouble (831 delinquent, in special servicing, modified or past maturity), which get their own tab.
3. Calibrate lending hurdles from the 903 loans originated in the 12 months to 2026-12-01. DSCR and debt yield use the 10th percentile and LTV the 90th, since a hurdle is the lender's limit. A toggle switches to the medians to show what a typical lender would do.
4. Run the refinance test at forward rates, at plus and minus 100 bp, and at today's rates as a reference.

Every number on the loan page shows the filing field it came from.

## Data and limits

All data is public. It comes from SEC EDGAR filings, FRED Treasury and SOFR rates, the A.CRE SOFR forward curve and Census zip-to-metro files. No licensed data is used.

The result is an estimate from public filings and forward curves, not a quote or investment advice. Forward rates are what the market implies today and have often missed actual rates. Filed financials are often stale or partial-year; where we grow an old NOI forward, the loan page says so. Floating-rate results are before the cost of a rate cap. Only 314 of the December 2023 loans reached maturity by November 2026 (7 of them with no known outcome), so the test of the flag on loans that have actually faced their refinance rests on a small sample.
