# Hand checks: three real loans, every step

Each loan is recomputed with plain Python (month-by-month balloon loop, curve read straight from the FRED CSVs, sizing by hand) and compared to the engine's stored result. Tolerance $1.

## 3575 CAHUENGA (Office, Los Angeles, CA) - Benchmark-2024-V8-Mortgage-Trust-21
Filing: Benchmark 2024-V8 Mortgage Trust, accession 000188852426021886, reporting period end 2026-11-12. Pieces: Benchmark 2024-V8 Mortgage Trust #21 (WL, $18.3M)

1. Balance now (reportPeriodEndActualBalanceAmount, whole loan: trust balance (whole loan)): $18,300,000.00. Rate (reportPeriodInterestRatePercentage) 7.3380%.
2. Full interest-only (originalInterestOnlyTermNumber 60 >= term 60): balloon = balance = $18,300,000.00 at maturity 2029-07-06.
3. Treasury curve 2026-12-01 (FRED DGS1-DGS30, BEY): 1y 4.69%, 2y 4.84%, 3y 4.85%, 5y 4.89%, 7y 4.96%, 10y 5.06%, 20y 5.46%, 30y 5.41%. Test date is 2.595 years out; new term 5 years.
   Effective annual spot r1(2.595y) = 4.9047%, r2(7.595y) = 5.0419%. Forward = ((1+r2)^7.595 / (1+r1)^2.595)^(1/5) - 1 = 5.1131% effective = 5.0494% BEY = 4.9971% monthly-pay basis.
4. Spread 2.7499% (calibrated conduit fixed spread over matched Treasury (calibrated: 94 loans originated in the 12 months before 2026-12-01)). All-in refi rate = 7.7469%.
5. Like-for-like structure: 5-year fixed, full IO. Debt constant = rate x 365/360 = 7.8545%.
6. NOI for the test $1,853,326.18 (reported, period ending 2025-12-31; annualization: reported period already annual (reconciled to payment), factor 1.000). NCF $1,583,219.98 (loan's own NCF / NOI). NOI growth to test date 0% (default).
7. Hurdles (calibrated: 94 loans originated in the 12 months before 2026-12-01): DSCR 1.42x, DY 11.07%, LTV 66.0%, cap 7.80%.
   DSCR loan = NCF / (DSCR x k) = $14,194,907.65; DY loan = NOI / DY = $16,734,604.41; LTV loan = LTV x NOI / cap = 0.660 x $23,751,228.71 = $15,676,922.35.
8. Max loan = $14,194,907.65 (binding: DSCR). Gap = balloon - max loan x (1 - 1.5%) = $18,300,000.00 - $13,981,984.03 = $4,318,015.97 (23.60%).
9. Engine: balloon $18,300,000.00, max loan $14,194,907.65, gap $4,318,015.97, binding DSCR. Differences: balloon $0.00, max loan $-0.00, gap $0.00. **MATCH**
10. Break-even all-in rate 5.9190% (Rate can't close the gap; binding test = Debt yield and LTV); scenarios: +100 bp gap 32.33%, -100 bp 15.62%, today's rate 22.02%.

## RIVER HILLS EAST TOWNHOMES (Multifamily, Milwaukee, WI) - Wells-Fargo-Commercial-Mortgage-Trust-2026-C66-24
Filing: Wells Fargo Commercial Mortgage Trust 2026-C66, accession 000188852426021753, reporting period end 2026-11-12. Pieces: Wells Fargo Commercial Mortgage Trust 2026-C66 #24 (WL, $7.2M)

1. Balance now (reportPeriodEndActualBalanceAmount, whole loan: trust balance (whole loan)): $7,233,205.65. Rate (reportPeriodInterestRatePercentage) 6.1810%.
2. Amortizing: 10 payments made, IO months left 0, amortization months left 350 (originalAmortizationTermNumber 360). Level payment $44,651.43/month; looping 110 amortizing payments to the maturity 2036-01-01 gives balloon $6,142,616.73.
3. Treasury curve 2026-12-01 (FRED DGS1-DGS30, BEY): 1y 4.69%, 2y 4.84%, 3y 4.85%, 5y 4.89%, 7y 4.96%, 10y 5.06%, 20y 5.46%, 30y 5.41%. Test date is 9.084 years out; new term 10 years.
   Effective annual spot r1(9.084y) = 5.0927%, r2(19.084y) = 5.4969%. Forward = ((1+r2)^19.084 / (1+r1)^9.084)^(1/10) - 1 = 5.8655% effective = 5.7819% BEY = 5.7135% monthly-pay basis.
4. Spread 2.2650% (calibrated conduit fixed spread over matched Treasury (calibrated: 279 loans originated in the 12 months before 2026-12-01)). All-in refi rate = 7.9785%.
5. Like-for-like structure: 10-year fixed, amortizing (360-month amortization; sized on the amortizing payment). Debt constant = 12 x PMT = 8.7872%.
6. NOI for the test $736,058.93 (reported, period ending 2025-12-11; annualization: annualized by financials period (no debt service to reconcile), factor 1.000). NCF $722,033.93 (loan's own NCF / NOI). NOI growth to test date 0% (default).
7. Hurdles (calibrated: 279 loans originated in the 12 months before 2026-12-01): DSCR 1.22x, DY 7.72%, LTV 73.0%, cap 5.92%.
   DSCR loan = NCF / (DSCR x k) = $6,735,177.85; DY loan = NOI / DY = $9,530,086.96; LTV loan = LTV x NOI / cap = 0.730 x $12,423,989.34 = $9,070,763.62.
8. Max loan = $6,735,177.85 (binding: DSCR). Gap = balloon - max loan x (1 - 1.5%) = $6,142,616.73 - $6,634,150.18 = $-491,533.44 (-8.00%).
9. Engine: balloon $6,142,616.73, max loan $6,735,177.85, gap $-491,533.44, binding DSCR. Differences: balloon $0.00, max loan $0.00, gap $0.00. **MATCH**
10. Break-even all-in rate 8.8082% (Gap closes at an all-in rate at or below the break-even rate); scenarios: +100 bp gap 1.52%, -100 bp -19.13%, today's rate -15.67%.

## Glendale Galleria (Retail, Glendale, AZ) - GS-Mortgage-Securities-Trust-2019-GSA1-29
Filing: GS Mortgage Securities Trust 2019-GSA1, accession 000188852426020714, reporting period end 2026-11-06. Pieces: GS Mortgage Securities Trust 2019-GSA1 #29 (WL, $9.6M)

1. Balance now (reportPeriodEndActualBalanceAmount, whole loan: trust balance (whole loan)): $9,585,392.25. Rate (reportPeriodInterestRatePercentage) 3.9400%.
2. Amortizing: 85 payments made, IO months left 0, amortization months left 311 (originalAmortizationTermNumber 360). Level payment $49,236.26/month; looping 35 amortizing payments to the maturity 2029-10-06 gives balloon $8,927,653.69.
3. Treasury curve 2026-12-01 (FRED DGS1-DGS30, BEY): 1y 4.69%, 2y 4.84%, 3y 4.85%, 5y 4.89%, 7y 4.96%, 10y 5.06%, 20y 5.46%, 30y 5.41%. Test date is 2.847 years out; new term 10 years.
   Effective annual spot r1(2.847y) = 4.9072%, r2(12.847y) = 5.2409%. Forward = ((1+r2)^12.847 / (1+r1)^2.847)^(1/10) - 1 = 5.3361% effective = 5.2668% BEY = 5.2099% monthly-pay basis.
4. Spread 2.5083% (calibrated conduit fixed spread over matched Treasury (calibrated: 128 loans originated in the 12 months before 2026-12-01)). All-in refi rate = 7.7181%.
5. Like-for-like structure: 10-year fixed, partial (360-month amortization; sized on the amortizing payment). Debt constant = 12 x PMT = 8.5705%.
6. NOI for the test $1,096,549.44 (reported, period ending 2026-06-30; annualization: reported period already annual (reconciled to payment), factor 1.000). NCF $984,476.44 (loan's own NCF / NOI). NOI growth to test date 0% (default).
7. Hurdles (calibrated: 128 loans originated in the 12 months before 2026-12-01): DSCR 1.30x, DY 9.39%, LTV 69.5%, cap 7.03%.
   DSCR loan = NCF / (DSCR x k) = $8,835,968.46; DY loan = NOI / DY = $11,680,987.30; LTV loan = LTV x NOI / cap = 0.695 x $15,605,117.15 = $10,852,553.71.
8. Max loan = $8,835,968.46 (binding: DSCR). Gap = balloon - max loan x (1 - 1.5%) = $8,927,653.69 - $8,703,428.94 = $224,224.75 (2.51%).
9. Engine: balloon $8,927,653.69, max loan $8,835,968.46, gap $224,224.75, binding DSCR. Differences: balloon $0.00, max loan $0.00, gap $0.00. **MATCH**
10. Break-even all-in rate 7.4570% (Gap closes at an all-in rate at or below the break-even rate); scenarios: +100 bp gap 11.24%, -100 bp -7.70%, today's rate 0.57%.

