# Refi Gap Radar proposal for CRE debt origination teams

For CRE debt brokerage capital markets teams and lender origination teams.

## What you get

A ranked list of every active conduit CMBS loan that would come up short at maturity if it refinanced at forward rates on today's terms. That is 4,043 loans with $35.7bn of total gap, 979 of them maturing by the end of 2028. Each loan has the borrower's property, the balloon, the largest new loan a lender would size, the gap, the test that binds and the rate at which the deal works. Your producers filter by metro, property type, maturity window and size, or ask in plain English ("office in Texas maturing in 2027 with a gap over 10%").

When a borrower sends documents, the private-loan screen reads them, shows every extracted term with its page and line, and benchmarks the deal against similar public loans before the first call.

## Why it's worth a call list

We flagged loans as of December 2023 and tracked outcomes through November 2026. Loans flagged for hidden stress went bad at 20.2%, about 3.6 times the 5.6% rate for unflagged loans, and the refi-gap flag caught 60% of the loans that went bad. Flagging a loan before its maturity leaves time to offer a refinance, a recapitalization or a paydown plan instead of a workout.

## Adoption path

1. Pilot (4 weeks). One producer or origination team uses the hosted app on its own pipeline. We track how many flagged loans turn into conversations and term sheets.
2. Fit to your book. Add your own quotes as spread and hurdle overrides, so the gap reflects the lenders you place with (or, for a lender, your own credit box).
3. Monthly refresh. Rebuild the universe from each month's EDGAR filings and send each producer the new and newly worse loans in their territory.

## Cost

- Data is free (SEC EDGAR, FRED, Census, a public SOFR curve).
- Hosting the current version on Streamlit Community Cloud is free; an internal deployment would run on your existing cloud account.
- AI calls are billed by Anthropic per token (Claude Sonnet 5.5, $2 per million input tokens and $10 per million output tokens, list price as of November 2026). Only document extraction and the query box call the API. Measured on 2026-12-03, extracting a 30-page offering memorandum cost $0.13, and a plain-English query cost $0.0066 on average. A team that reads 200 documents and runs 2,000 queries a month would spend about $26 plus $13, roughly $40 a month (estimated from those measurements; longer documents cost more).
- Analyst time for the monthly refresh and for loading your lender quotes, to be scoped in the pilot.

## Limits to know up front

The gap is an estimate from public filings and forward curves, not a lender quote. Filed NOI is often stale; the tool labels any NOI it had to grow forward. Floating-rate results are before rate-cap costs.
