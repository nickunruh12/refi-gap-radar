# Recorded demo script (about 4 minutes)

Before recording, open the app with the API key set, so the query box and extraction work. Have one public OM and its T-12 ready to upload.

## Home (0:00)
"This is Refi Gap Radar. It tests every active conduit CMBS loan in the SEC filings against the refinance a lender would underwrite today, at forward rates. 8,394 loans are ranked. 4,043 have a gap, $35.7bn in total."

## Screen (0:25)
Click Screen. In the sidebar pick office and drag the test-date window to 2027 to 2028.
"Each row is one loan, with pari passu pieces combined. Balloon, the largest new loan a lender would size, the gap and the test that binds. The flags on the right are separate signals for hidden stress, stale value and NOI at risk."
Type in the query box: "retail loans in Florida maturing before 2029 with a gap over 10%." Press Apply.
"The question becomes filters, and the tool shows exactly which ones it applied."
Click Download CSV.

## Loan detail (1:20)
Pick the top loan and click Open.
"Step by step. Current whole-loan balance, run forward to the balloon. NOI from the latest filing, with its period. Forward Treasury for the new term, plus the spread for this property type. Then the three sizing tests. DSCR binds here."
Change the structure to 5-year fixed, then set min DSCR to 1.20.
"The result moves and the default stays beside it for comparison."
Point to the rate scenarios and the break-even rate. Click Download one-page PDF.

## Market view (2:20)
"Gap as a share of balloon by vintage and coupon. Loans with coupons under 3% are short 23.4% of their balloons in total, against 7.4% for coupons of 7% and up. Below is the maturity wall by quarter, colored by flag."

## Private loan (2:50)
Upload the OM and T-12. Click Extract fields with AI.
"Every value comes back with the document, page and the line it was read from. Nothing runs until each field is confirmed."
Confirm the fields, click Run refi test, and scroll to the cohort benchmark.
"Same engine as the public loans, and here is how this deal compares with similar loans in the same metro and vintage."

## Close (3:40)
Open Backtest.
"We froze the tool at December 2023 and tracked every loan through November 2026. Loans flagged for hidden stress went bad at about 3.6 times the rate of unflagged loans, and the refi-gap flag caught 60% of the loans that went bad."
