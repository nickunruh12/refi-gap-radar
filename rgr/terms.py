"""One glossary for the whole tool (fix 16, Nick 2026-12-07). Every page, table header, caption, PDF and CSV takes its
wording from here so a term means the same thing everywhere."""

import math
import re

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
                        f"modified, or matured or past the {ARD} and unpaid (including loans whose date passed before the data date with no payoff reported yet).",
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
    if round(a / 1e3) == 0:  # under $500 rounds to $0K: show "$0" (fix 40o)
        return "$0"
    if round(a / 1e3) < 1000:
        return f"{sign}${a / 1e3:,.0f}K"
    return f"{sign}${a / 1e6:,.{d}f}M"


def total_money(x):
    """Dollar totals (Nick 2026-12-08): under $1bn in $M to 1 decimal ($454.7M), else $bn to 2 decimals ($19.95bn)."""
    if round(abs(x) / 1e6, 1) < 1000:
        return f"${x / 1e6:,.1f}M"
    return f"${x / 1e9:,.2f}bn"


def gap_text(gap, money):
    """Display a refi gap: $0 plus the surplus when negative. `money` formats dollars."""
    return money(gap) if gap > 0 else f"{money(0)} (surplus {money(-gap)})"


TYPE_NAMES = {"MF": "Multifamily", "RT": "Retail", "OF": "Office", "LO": "Lodging", "MU": "Mixed use", "IN": "Industrial",
              "WH": "Warehouse", "SS": "Self storage", "MH": "Manufactured housing", "HC": "Healthcare", "CH": "Co-op",
              "SE": "Securities (defeased)", "OT": "Other", "ZZ": "Missing", "UN": "Missing"}


def type_name(code):
    """Property type spelled out (fix 40q): 'OF' -> 'Office'."""
    return TYPE_NAMES.get(code, code if isinstance(code, str) else "Missing")


def months(n):
    """'1 month', '12 months' (fix 40m); 'not found' when blank (fix 41a)."""
    if n is None or (isinstance(n, float) and math.isnan(n)):
        return "not found"
    return f"{n:.0f} month" + ("" if round(n) == 1 else "s")


def pct(x, d=1):
    """Percent with no '-0.0%' (fix 40n): a value that rounds to zero shows unsigned."""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "not found"
    return f"{round(x * 100, d) + 0.0:.{d}f}%"


def display_name(name, nprops=1):
    """Property name for display (fixes 40l, 40r): 'Name not reported' when blank; '(portfolio, N properties)' when
    the loan covers more than one property, since the filing names only one of them."""
    blank = name is None or (isinstance(name, float) and math.isnan(name)) or not str(name).strip()
    out = "Name not reported" if blank else str(name)
    n = 0 if nprops is None or (isinstance(nprops, float) and math.isnan(nprops)) else int(nprops)
    return f"{out} (portfolio, {n} properties)" if n > 1 else out


KEEP_UPPER = {"HQ", "US", "USA", "LLC", "LP", "II", "III", "IV", "VI", "VII", "VIII", "IX", "XI", "XII", "NYC", "LA", "DC", "NY",
              "CVS", "IHOP", "UPS", "MOB", "RV", "JW", "AC", "KSL", "MHC", "REIT", "TPC", "ATM", "UBS", "CT", "NJ", "NC", "SC", "TX", "CA", "FL", "NV", "AZ", "GA", "VA", "WA"}


STATES = {"AK", "AL", "AR", "AZ", "CA", "CO", "CT", "DC", "DE", "FL", "GA", "HI", "IA", "ID", "IL", "IN", "KS", "KY", "LA", "MA",
          "MD", "ME", "MI", "MN", "MO", "MS", "MT", "NC", "ND", "NE", "NH", "NJ", "NM", "NV", "NY", "OH", "OK", "OR", "PA", "RI",
          "SC", "SD", "TN", "TX", "UT", "VA", "VT", "WA", "WI", "WV", "WY"}
SMALL = {"AT", "OF", "THE", "AND", "ON", "IN", "BY", "FOR", "TO", "A", "AN", "OR"}
STREET_ABBR = {"ST", "RD", "DR", "BLVD", "PKWY", "HWY", "CTR", "PL", "LN", "TWR", "PLZ", "BLDG", "MT", "FT", "SQ", "STS", "TRL", "CRK", "XING"}


def _word(m):
    w, before = m.group(0), m.string[:m.start()]
    if w in STATES and re.search(r"(,|- ) ?$", before):  # 'MOAB, UT', 'PAVILION - NV'
        return w
    if w in SMALL and before.strip() and m.string[m.end():].strip():  # 'BUILDING A' keeps its last letter upper
        return w.lower()
    if w in STREET_ABBR:
        return w[0] + w[1:].lower()
    if w in KEEP_UPPER or not any(c in "AEIOUY" for c in w):  # acronyms: listed, or no vowel (MGM, HQ, CBD)
        return w
    return w[0] + w[1:].lower()


def tidy_name(name):
    """ALL-CAPS names to title case, acronyms kept (fix 40s): 'ONE NORTH WACKER' -> 'One North Wacker', 'MGM GRAND' ->
    'MGM Grand', '5TH AVENUE' -> '5th Avenue'. Names with any lowercase letter are left as filed."""
    if not isinstance(name, str) or not re.search(r"[A-Z]", name) or re.search(r"[a-z]", name):
        return name
    out = re.sub(r"(?<![0-9'])[A-Z]+", _word, name)  # a word after a digit (5TH) or apostrophe (MACY'S) is a suffix
    out = re.sub(r"(?<=[0-9'])[A-Z]+", lambda m: m.group(0).lower(), out)
    return re.sub(r"\b(O'|Mc)([a-z])", lambda m: m[1] + m[2].upper(), out)  # O'Hare, McDonald's


def tidy_tenant(name):
    """Tenant names without filing junk (fix 40x): '( )', doubled periods, stray spaces before commas, and the filer's
    split word in 'Framestore Commerci , Inc al' -> 'Framestore Commercial, Inc'. Empty after cleanup = None."""
    if not isinstance(name, str):
        return name
    t = re.sub(r"\(\s*\)", "", name)
    t = re.sub(r"^(.*\w) , (Inc|LLC|Corp|Co|Ltd)\.? (\w{1,3})$", r"\1\3, \2", t)
    t = re.sub(r"\.{2,}", ".", t)
    t = re.sub(r"\s+,", ",", t)
    t = re.sub(r"\s{2,}", " ", t).strip(" ,;-")
    return t or None
