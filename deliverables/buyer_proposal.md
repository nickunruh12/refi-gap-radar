# Refi Gap Radar proposal for a debt brokerage origination team

To the head of a capital markets / debt and equity team at a national debt brokerage (for example the Northmarq debt and equity group, whose public rate sheet the tool already cites). Name and contact to be filled in by Nick before sending.

## What you get

A ranked list of every active conduit CMBS loan that would come up short at maturity if it refinanced at forward rates on today's terms. That is 4,043 loans with $35.7bn of total gap, 979 of them maturing by the end of 2028. Each loan has the borrower's property, the balloon, the largest new loan a lender would size, the gap, the test that binds and the rate at which the deal works. Your producers filter by metro, property type, maturity window and size, or ask in plain English ("office in Texas maturing in 2027 with a gap over 10%").

When a borrower sends documents, the private-loan screen reads them, shows every extracted term with its page and line, and benchmarks the deal against similar public loans before the first call.

## Why it's worth a call list

In our December 2023 backtest, loans the tool flagged went bad at 9.0%, more than twice the 4.2% rate for loans without the flag. The first sign of trouble on those loans came a median 20.6 months after the snapshot. That is the window in which a broker can still offer a refinance, a recapitalization or a paydown plan instead of a workout.

## Adoption path

1. Pilot (4 weeks). One producer team uses the hosted app on its own pipeline. We track how many flagged loans turn into conversations and term sheets.
2. Fit to your book. Add your own lender quotes as spread and hurdle overrides, so the gap reflects the lenders you place with.
3. Monthly refresh. Rebuild the universe from each month's EDGAR filings and send each producer the new and newly worse loans in their territory.

## Cost

- Data is free (SEC EDGAR, FRED, Census, a public SOFR curve).
- Hosting the current version on Streamlit Community Cloud is free; an internal deployment would run on your existing cloud account.
- AI calls are billed by Anthropic per token (Claude Sonnet 5.5, $2 per million input tokens and $10 per million output tokens, list price as of November 2026). Only document extraction and the query box call the API. The per-document cost will be measured on the first live extraction run and added here.
- Analyst time for the monthly refresh and for loading your lender quotes, to be scoped in the pilot.

## Limits to know up front

The gap is an estimate from public filings and forward curves, not a lender quote. Filed NOI is often stale; the tool labels any NOI it had to grow forward. Floating-rate results are before rate-cap costs.
