# Five-minute pitch outline

## 1. Pain (0:00 to 1:00)
- Lead with the backtest. Flagged as of Dec 2023, outcomes tracked through Nov 2026, hidden-stress loans went bad at 20.2%, about 3.6 times the 5.6% unflagged rate. The refi-gap flag caught 60% of the loans that went bad.
- 4,043 of 8,394 active conduit CMBS loans (48%) can't refinance their full balloon at forward rates on today's lending terms. The total shortfall is $35.7bn.
- 979 of them mature by the end of 2028, $9.8bn of gap.
- Most are still current, so nobody calls until maturity, when the choices are extension, modification or a paydown.

## 2. Demo (1:00 to 3:30)
- Screen. Filter to office, maturing 2027 to 2028, sorted by gap. Show flag chips, flip the "Typical lender (median hurdles)" toggle, and the CSV export.
- Query box. Type a plain-English request and show the filters it applied.
- Loan detail. Walk one loan from balloon to binding test to break-even rate. Switch to a 5-year fixed and raise the DSCR override to show the result move.
- Market view. Heatmap by vintage and coupon, then the maturity wall.
- Private loan. Upload an OM and T-12; show the extracted values with page and quote, confirm, run, and compare with the cohort.

## 3. Edge (3:30 to 4:30)
- Pari passu reconciliation (Aventura Mall, 19 pieces in 13 deals, becomes one loan).
- Hurdles calibrated on the 903 loans originated in the last 12 months.
- DSCR binds on 3,816 of the 4,043 gap loans, so coverage at the new rate is the main constraint.
- Backtest. On the 307 loans that reached maturity by Nov 2026 with a known outcome, refi-gap loans went bad at 48.6% vs 27.2%; each outcome traces to a filing accession.

## 4. Ask (4:30 to 5:00)
- A 4-week pilot with one debt brokerage capital markets team or lender origination team, measured on conversations and term sheets from flagged loans. AI cost measured at $0.13 per 30-page OM and under a cent per query.
