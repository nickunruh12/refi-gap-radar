# Hand checks: three real loans, every step

Each loan is recomputed with plain Python (month-by-month balloon loop, curve read straight from the FRED CSVs, sizing by hand) and compared to the engine's stored result. Tolerance $1.

## Roscoe Office (Office, Panorama City, CA) - JPMDB-Commercial-Mortgage-Securities-Trust-2020-COR7-17
Filing: JPMDB Commercial Mortgage Securities Trust 2020-COR7, accession 000188852426020845, reporting period end 2026-11-09. Pieces: JPMDB Commercial Mortgage Securities Trust 2020-COR7 #17 (WL, $18.5M)

1. Balance now (reportPeriodEndActualBalanceAmount, whole loan: trust balance (whole loan)): $18,500,000.00. Rate (reportPeriodInterestRatePercentage) 3.9850%.
2. Full interest-only (originalInterestOnlyTermNumber 120 >= term 120): balloon = balance = $18,500,000.00 at maturity 2030-03-06.
3. Treasury curve 2026-12-01 (FRED DGS1-DGS30, BEY): 1y 4.69%, 2y 4.84%, 3y 4.85%, 5y 4.89%, 7y 4.96%, 10y 5.06%, 20y 5.46%, 30y 5.41%. Test date is 3.261 years out; new term 10 years.
   Effective annual spot r1(3.261y) = 4.9141%, r2(13.261y) = 5.2579%. Forward = ((1+r2)^13.261 / (1+r1)^3.261)^(1/10) - 1 = 5.3702% effective = 5.3000% BEY = 5.2424% monthly-pay basis.
4. Spread 2.7499% (calibrated conduit fixed spread over matched Treasury (calibrated: 94 loans originated in the 12 months before 2026-12-01)). All-in refi rate = 7.9922%.
5. Like-for-like structure: 10-year fixed, full IO. Debt constant = rate x 365/360 = 8.1032%.
6. NOI for the test $1,412,842.24 (reported, period ending 2026-06-30; annualization: reported period already annual (debt service and income both reconcile), factor 1.000). NCF $1,331,137.24 (loan's own NCF / NOI). NOI growth to test date 0% (default).
7. Hurdles (calibrated: 94 loans originated in the 12 months before 2026-12-01): DSCR 1.42x, DY 11.08%, LTV 66.0%, cap 7.81%.
   DSCR loan = NCF / (DSCR x k) = $11,568,469.67; DY loan = NOI / DY = $12,751,289.67; LTV loan = LTV x NOI / cap = 0.660 x $18,083,502.59 = $11,935,957.89.
8. Max loan = $11,568,469.67 (binding: DSCR). Gap = balloon - max loan x (1 - 1.5%) = $18,500,000.00 - $11,394,942.62 = $7,105,057.38 (38.41%).
9. Engine: balloon $18,500,000.00, max loan $11,568,469.67, gap $7,105,057.38, binding DSCR. Differences: balloon $0.00, max loan $-0.00, gap $0.00. **MATCH**
10. Break-even all-in rate 4.9228% (Rate can't close the gap; binding test = Debt yield and LTV); scenarios: +100 bp gap 45.26%, -100 bp 36.45%, today's rate 36.54%.

## RIVER HILLS EAST TOWNHOMES (Multifamily, Milwaukee, WI) - Wells-Fargo-Commercial-Mortgage-Trust-2026-C66-24
Filing: Wells Fargo Commercial Mortgage Trust 2026-C66, accession 000188852426021753, reporting period end 2026-11-12. Pieces: Wells Fargo Commercial Mortgage Trust 2026-C66 #24 (WL, $7.2M)

1. Balance now (reportPeriodEndActualBalanceAmount, whole loan: trust balance (whole loan)): $7,233,205.65. Rate (reportPeriodInterestRatePercentage) 6.1810%.
2. Amortizing: 10 payments made, IO months left 0, amortization months left 350 (originalAmortizationTermNumber 360). Level payment $44,651.43/month; looping 110 amortizing payments to the maturity 2036-01-01 gives balloon $6,142,616.73.
3. Treasury curve 2026-12-01 (FRED DGS1-DGS30, BEY): 1y 4.69%, 2y 4.84%, 3y 4.85%, 5y 4.89%, 7y 4.96%, 10y 5.06%, 20y 5.46%, 30y 5.41%. Test date is 9.084 years out; new term 10 years.
   Effective annual spot r1(9.084y) = 5.0927%, r2(19.084y) = 5.4969%. Forward = ((1+r2)^19.084 / (1+r1)^9.084)^(1/10) - 1 = 5.8655% effective = 5.7819% BEY = 5.7135% monthly-pay basis.
4. Spread 2.2668% (calibrated conduit fixed spread over matched Treasury (calibrated: 278 loans originated in the 12 months before 2026-12-01)). All-in refi rate = 7.9803%.
5. Like-for-like structure: 10-year fixed, amortizing (360-month amortization; sized on the amortizing payment). Debt constant = 12 x PMT = 8.7887%.
6. NOI for the test $736,058.93 (reported, period ending 2025-12-11; annualization: annualized by financials period (no debt service to reconcile), factor 1.000). NCF $722,033.93 (loan's own NCF / NOI). NOI growth to test date 0% (default).
7. Hurdles (calibrated: 278 loans originated in the 12 months before 2026-12-01): DSCR 1.22x, DY 7.72%, LTV 73.0%, cap 5.92%.
   DSCR loan = NCF / (DSCR x k) = $6,734,023.44; DY loan = NOI / DY = $9,530,086.96; LTV loan = LTV x NOI / cap = 0.730 x $12,423,989.34 = $9,070,977.24.
8. Max loan = $6,734,023.44 (binding: DSCR). Gap = balloon - max loan x (1 - 1.5%) = $6,142,616.73 - $6,633,013.09 = $-490,396.36 (-7.98%).
9. Engine: balloon $6,142,616.73, max loan $6,734,023.44, gap $-490,396.36, binding DSCR. Differences: balloon $0.00, max loan $0.00, gap $0.00. **MATCH**
10. Break-even all-in rate 8.8082% (Gap closes at an all-in rate at or below the break-even rate); scenarios: +100 bp gap 1.54%, -100 bp -19.11%, today's rate -15.65%.

## Centennial Plaza (Retail, Addison, IL) - BBCMS-Mortgage-Trust-2022-C16-34
Filing: BBCMS Mortgage Trust 2022-C16, accession 000188852426021569, reporting period end 2026-11-12. Pieces: BBCMS Mortgage Trust 2022-C16 #34 (WL, $9.5M)

1. Balance now (reportPeriodEndActualBalanceAmount, whole loan: trust balance (whole loan)): $9,514,123.50. Rate (reportPeriodInterestRatePercentage) 3.9990%.
2. Amortizing: 57 payments made, IO months left 0, amortization months left 327 (originalAmortizationTermNumber 360). Level payment $47,815.83/month; looping 63 amortizing payments to the maturity 2032-02-06 gives balloon $8,386,868.46.
3. Treasury curve 2026-12-01 (FRED DGS1-DGS30, BEY): 1y 4.69%, 2y 4.84%, 3y 4.85%, 5y 4.89%, 7y 4.96%, 10y 5.06%, 20y 5.46%, 30y 5.41%. Test date is 5.183 years out; new term 10 years.
   Effective annual spot r1(5.183y) = 4.9563%, r2(15.183y) = 5.3368%. Forward = ((1+r2)^15.183 / (1+r1)^5.183)^(1/10) - 1 = 5.5345% effective = 5.4600% BEY = 5.3989% monthly-pay basis.
4. Spread 2.5083% (calibrated conduit fixed spread over matched Treasury (calibrated: 128 loans originated in the 12 months before 2026-12-01)). All-in refi rate = 7.9071%.
5. Like-for-like structure: 10-year fixed, partial (360-month amortization; sized on the amortizing payment). Debt constant = 12 x PMT = 8.7276%.
6. NOI for the test $1,490,018.22 (reported, period ending 2026-09-30; annualization: reported period already annual (debt service and income both reconcile), factor 1.000). NCF $1,439,972.22 (loan's own NCF / NOI). NOI growth to test date 0% (default).
7. Hurdles (calibrated: 128 loans originated in the 12 months before 2026-12-01): DSCR 1.30x, DY 9.37%, LTV 69.5%, cap 7.03%.
   DSCR loan = NCF / (DSCR x k) = $12,691,584.32; DY loan = NOI / DY = $15,894,636.97; LTV loan = LTV x NOI / cap = 0.695 x $21,204,615.16 = $14,746,715.63.
8. Max loan = $12,691,584.32 (binding: DSCR). Gap = balloon - max loan x (1 - 1.5%) = $8,386,868.46 - $12,501,210.55 = $-4,114,342.09 (-49.06%).
9. Engine: balloon $8,386,868.46, max loan $12,691,584.32, gap $-4,114,342.09, binding DSCR. Differences: balloon $-0.00, max loan $0.00, gap $-0.00. **MATCH**
10. Break-even all-in rate 12.7166% (Gap closes at an all-in rate at or below the break-even rate); scenarios: +100 bp gap -35.86%, -100 bp -64.49%, today's rate -54.81%.

