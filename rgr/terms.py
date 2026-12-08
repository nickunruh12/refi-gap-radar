"""One glossary for the whole tool (fix 16, Nick 2026-12-07). Every page, table header, caption, PDF and CSV takes its
wording from here so a term means the same thing everywhere."""

import math

ASOF = "2026-12-01"
TODAY = f"today (data as of {ASOF})"
ARD = "anticipated repayment date"
NO_DEBT = "Cash flow can't support any debt"

GLOSSARY = {
    "Test date": f"The date the loan must be refinanced: its maturity, or the {ARD} for loans that have one.",
    "Balloon": "Amount owed at the test date (the balance after any scheduled amortization).",
    "Max new loan": "The most a lender would lend at the test date: the lowest of the DSCR, debt yield and LTV tests.",
    "Refi gap": "Balloon minus the max new loan after 1.5% closing costs: the equity the borrower must bring. "
                "Shown as $0 with a surplus when the max new loan covers the balloon (the signed value is kept for ranking).",
    "Surplus": "How much the max new loan, after closing costs, exceeds the balloon (a negative refi gap).",
    "Binding test": "The sizing test (DSCR, debt yield or LTV) that sets the max new loan.",
    "Break-even rate": "The all-in rate at which the DSCR test sizes a loan that just covers the balloon after closing costs. "
                       "n/a when debt yield or LTV caps the loan below the balloon at any rate (no rate closes the gap).",
    "Projected NOI": "Today's NOI grown to the test date at the historical same-store growth rate for the loan's property type "
                     "and metro, measured in the filings (history, not a forecast). The default basis.",
    "Flat NOI": "Today's NOI held flat to the test date (the stress case).",
    "Hidden stress": "Payment current, but cash flow covers less than 1.0x of debt service today or once interest-only ends.",
    "Stale value": "Value implied by today's NOI is well below the appraisal at securitization (implied LTV over 75% or value down over 25%).",
    "NOI at risk": "Debt service coverage would fall below 1.0x if the largest tenant left (office, retail, industrial, "
                   "warehouse, mixed use and healthcare only).",
    "Payment step-up": "Interest-only ends before the test date, so the payment rises to principal and interest (context, not a flag).",
    "Distressed today": "Excluded from ranking: payment status 30+ days late or worse (status 1-6), with the special servicer, "
                        f"modified, or matured or past the {ARD} and unpaid.",
    "Became distressed": "Backtest outcome after December 2023: transferred to special servicing, 60+ days delinquent or "
                         f"non-performing, matured or past the {ARD} and unpaid, modified or extended, or liquidated.",
}

FLAG_DEFS = {k: GLOSSARY[k] for k in ("Hidden stress", "Stale value", "NOI at risk", "Refi gap")}
FLAG_SHORT = {"Hidden stress": "current on payments, but cash flow below debt service",
              "Stale value": "today's NOI implies value well below the appraisal",
              "NOI at risk": "coverage falls below 1.0x if the largest tenant leaves",
              "Refi gap": "balloon exceeds the max new loan at the test date"}

BACKTEST_HEADERS = {"flag": "Flag", "flagged": "Loans flagged", "hits": "Became distressed", "hit_rate": "Distressed rate, flagged",
                    "base_rate_unflagged": "Distressed rate, not flagged", "lift": "Times more likely",
                    "recall": "Share of all distressed loans caught"}
BACKTEST_HOW = ("How to read this: of the loans a flag picked out using December 2023 data, the share that became distressed by "
                "November 2026, compared with loans the flag did not pick. 'Times more likely' = flagged rate / not-flagged rate.")


def scope_line(balloon_bn):
    return (f"Public CMBS conduit loans filed with the SEC (Schedule AL), about ${balloon_bn:,.0f}bn of balloons. "
            "Not bank, life company, agency or CLO debt.")


def money(x, d=1):
    """Dollars for display (fixes 27c, 31): under $1M in thousands ($661K), else millions ($1.2M); the sign goes before
    the dollar sign (-$0.1M)."""
    if x is None or math.isnan(x):
        return "not found"
    sign, a = ("-" if x < 0 else ""), abs(x)
    if a < 0.5:
        return "$0"
    if round(a / 1e3) < 1000:
        return f"{sign}${a / 1e3:,.0f}K"
    return f"{sign}${a / 1e6:,.{d}f}M"


def gap_text(gap, money):
    """Display a refi gap: $0 plus the surplus when negative. `money` formats dollars."""
    return money(gap) if gap > 0 else f"{money(0)} (surplus {money(-gap)})"
