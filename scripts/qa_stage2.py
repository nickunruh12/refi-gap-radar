"""Stage 2 QA: calibration report and three hand-checked loans.

Writes outputs/qa/calibration.md and outputs/qa/hand_checks.md. The hand check recomputes each step with plain
Python (month-by-month loop, curve read straight from the FRED CSVs) and compares to the engine's stored result.
Exit 1 if any hand check differs by more than $1.
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rgr.normalize import TYPE_NAMES  # noqa: E402

CROSS = {
    "ALL": "CBRE Q3 2026 (all CBRE-closed): DSCR 1.32x, DY 9.5%, commercial LTV 64.3% (press release; CBRE reports an average LTV, ours is a maximum); Trepp 2026 conduit: 1.89x, 13.20%, 58.5%",
    "MF": "CBRE Q3 2026: MF LTV 66.3%, spread 167 bp; Trepp YTD Jul 2026 MF (all CMBS): DY 8.20%, LTV 68.4%, DSCR 1.33x; CRED iQ conduit MF LTV 62.0%",
    "OF": "CBRE Q3 2026 commercial spread 197 bp; Scotsman/Trepp 2026 office DY 10.11%; CRED iQ office LTV 49.5%, DSCR 1.94x",
    "RT": "CBRE commercial spread 197 bp; Scotsman/Trepp retail DY 11.37%; CRED iQ retail LTV 47.8%, DY 20.3%",
    "LO": "CBRE commercial spread 197 bp; Trepp 2026 lodging DY 12.69% (scotsmanguide.com); CRED iQ balance-weighted hotel CMBS DY about 14.3% (globest.com, 2026-04-29)",
}
RANGES = {"dscr_min": (1.10, 1.60), "dy_min": (0.06, 0.12), "ltv_max": (0.55, 0.80)}
# Per-type review ranges (Nick, 2026-12-03). Lodging lenders require more debt yield: Trepp 2026 lodging DY 12.69%
# (scotsmanguide.com) and CRED iQ balance-weighted hotel CMBS DY about 14.3% (globest.com, 2026-04-29).
TYPE_RANGES = {"LO": {"dy_min": (0.09, 0.16)}}


def calibration_md():
    cal = pd.read_parquet(ROOT / "data/processed/calibration_latest.parquet")
    lines = ["# Calibration (snapshot 2026-12-01)", "",
             "Window: loans originated 2025-12-01 to 2026-12-01 (one row per loan, pari passu collapsed; SE and co-ops out).",
             "Hurdles: DSCR (NCF) and debt yield (NOI) = 10th percentile; LTV = 90th percentile (lender's limit, pending decision). Medians shown beside them. Spread (fixed: coupon minus matched-term Treasury on the origination date, both monthly-pay basis) and cap rate (NOI / value at securitization) = medians.",
             "Industrial and warehouse are one bucket (IN). Healthcare, other and missing types use ALL.", "",
             "| Type | N | DSCR min (P10) | DSCR median | DY min (P10) | DY median | LTV max (P90) | LTV median | Spread | Cap rate | Source | Public cross-check |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    flags = []
    for r in cal.itertuples():
        lines.append(f"| {r.ctype} {TYPE_NAMES.get(r.ctype, 'All property')} | {int(r.n)} | {r.dscr_min:.2f}x | {r.dscr_median:.2f}x | {r.dy_min:.2%} | {r.dy_median:.2%} | "
                     f"{r.ltv_max:.1%} | {r.ltv_median:.1%} | {r.spread * 1e4:.0f} bp | {r.cap:.2%} | {r.source} | {CROSS.get(r.ctype, CROSS['ALL'] if r.ctype == 'ALL' else 'CBRE commercial spread 197 bp (Q3 2026)')} |")
        for k, (lo, hi) in {**RANGES, **TYPE_RANGES.get(r.ctype, {})}.items():
            v = getattr(r, k)
            if not lo <= v <= hi:
                flags.append(f"- {r.ctype}: {k} = {v:.4f} is outside {lo}-{hi}. Left as calibrated; for Nick to review.")
    lines += ["", "## Out-of-range flags for Nick", "",
              "Review ranges: DSCR 1.10-1.60x, LTV 55-80%, debt yield 6-12% except lodging 9-16% (Trepp 2026 lodging DY 12.69%, scotsmanguide.com; CRED iQ hotel CMBS DY about 14.3%, globest.com 2026-04-29).", ""] + (flags or ["- none"])
    lines += ["", "Floating spreads: no floating-rate originations and no ARM margins in the filings, so floating structures use public bridge / CRE CLO spreads (rgr/defaults_sources.md).",
              "Sources for cross-checks: rgr/defaults_sources.md (CBRE Q3 2026 capital markets report 2026-11-05; TreppTalk 2026-08-11; CRED iQ 2026-09-17; Scotsman Guide Jul 2026)."]
    (ROOT / "outputs/qa/calibration.md").write_text("\n".join(lines) + "\n")
    return flags


def fred(code, asof):
    s = pd.read_csv(ROOT / f"data/rates/{code}.csv", na_values=".").dropna()
    s = s[pd.to_datetime(s.observation_date) <= pd.Timestamp(asof)]
    return float(s.iloc[-1, 1]) / 100


def hand(r, asof="2026-12-01"):
    """Independent recomputation of one loan's base case. Returns (markdown lines, max loan, gap)."""
    out = []
    w = out.append
    w(f"## {r['name']} ({TYPE_NAMES.get(r['ptype'])}, {r['city']}, {r['state']}) - {r['loan_id']}")
    w(f"Filing: {r['deal']}, accession {r['accession']}, reporting period end {r['report_end']:%Y-%m-%d}. Pieces: {r['pieces']}")
    w("")
    # 1 balloon: month-by-month loop
    bal, rate = r["whole_bal"], r["rate"]
    io_full = bool(r["io_full"])
    amort = r["amort_term"] if r["amort_term"] and r["amort_term"] > 0 else 360
    paid = max(0, (r["report_end"].year - r["orig_date"].year) * 12 + (r["report_end"].month - r["orig_date"].month))
    months = r["months_to_test"]
    w(f"1. Balance now (reportPeriodEndActualBalanceAmount, whole loan: {r['whole_bal_method']}): ${bal:,.2f}. Rate (reportPeriodInterestRatePercentage) {rate:.4%}.")
    if io_full:
        balloon = bal
        w(f"2. Full interest-only (originalInterestOnlyTermNumber {r['io_term']:.0f} >= term {r['orig_term']:.0f}): balloon = balance = ${balloon:,.2f} at {r['test_basis']} {r['test_date']:%Y-%m-%d}.")
    else:
        # payments made counted from the first payment date in normalize; use the stored remaining IO / amort implicitly via months
        io_left = max(0, r["io_term"] - r["payments_made"]) if r["io_term"] > 0 else 0
        amort_left = amort - max(0, r["payments_made"] - r["io_term"])
        i = rate / 12
        pmt = bal * i / (1 - (1 + i) ** -amort_left)
        b = bal
        n_am = max(0, months - io_left)
        for _ in range(int(n_am)):
            b = b + b * i - pmt
        balloon = b
        w(f"2. Amortizing: {r['payments_made']:.0f} payments made, IO months left {io_left:.0f}, amortization months left {amort_left:.0f} (originalAmortizationTermNumber {amort:.0f}). "
          f"Level payment ${pmt:,.2f}/month; looping {n_am:.0f} amortizing payments to the {r['test_basis']} {r['test_date']:%Y-%m-%d} gives balloon ${balloon:,.2f}.")
    # 2 forward rate from the CSVs
    tenors = {1: "DGS1", 2: "DGS2", 3: "DGS3", 5: "DGS5", 7: "DGS7", 10: "DGS10", 20: "DGS20", 30: "DGS30"}
    curve = {t: fred(c, asof) for t, c in tenors.items()}
    eff = {t: (1 + y / 2) ** 2 - 1 for t, y in curve.items()}

    def interp(t):
        ts = sorted(eff)
        if t <= ts[0]:
            return eff[ts[0]]
        if t >= ts[-1]:
            return eff[ts[-1]]
        for a, b2 in zip(ts, ts[1:]):
            if a <= t <= b2:
                return eff[a] + (eff[b2] - eff[a]) * (t - a) / (b2 - a)
    t1 = max(0.0, (r["test_date"] - pd.Timestamp(asof)).days / 365.25)
    term = r["s_term"]
    t2 = t1 + term
    r1, r2 = interp(t1), interp(t2)
    f_eff = ((1 + r2) ** t2 / (1 + r1) ** t1) ** (1 / (t2 - t1)) - 1 if t1 > 0 else r2
    f_bey = 2 * ((1 + f_eff) ** 0.5 - 1)
    f_m = 12 * ((1 + f_bey / 2) ** (2 / 12) - 1)
    w(f"3. Treasury curve {asof} (FRED DGS1-DGS30, BEY): {', '.join(f'{t}y {y:.2%}' for t, y in curve.items())}. Test date is {t1:.3f} years out; new term {term:.0f} years.")
    w(f"   Effective annual spot r1({t1:.3f}y) = {r1:.4%}, r2({t2:.3f}y) = {r2:.4%}. Forward = ((1+r2)^{t2:.3f} / (1+r1)^{t1:.3f})^(1/{term:.0f}) - 1 = {f_eff:.4%} effective = {f_bey:.4%} BEY = {f_m:.4%} monthly-pay basis.")
    spread = r["spread"]
    all_in = f_m + spread
    w(f"4. Spread {spread:.4%} ({r['spread_source']}). All-in refi rate = {all_in:.4%}.")
    if r["s_amort"] == "io":
        k = all_in * 365 / 360
        w(f"5. Like-for-like structure: {term:.0f}-year {r['s_rate_type']}, full IO. Debt constant = rate x 365/360 = {k:.4%}.")
    else:
        n = r["s_amort_months"]; i2 = all_in / 12
        k = 12 * i2 / (1 - (1 + i2) ** -n)
        w(f"5. Like-for-like structure: {term:.0f}-year {r['s_rate_type']}, {r['s_amort']} ({n:.0f}-month amortization; sized on the amortizing payment). Debt constant = 12 x PMT = {k:.4%}.")
    ncf, noi = r["ncf_test"], r["noi_test"]
    w(f"6. NOI for the test ${noi:,.2f} ({r['noi_source']}; annualization: {r['ann_method']}, factor {r['ann_factor']:.3f}). NCF ${ncf:,.2f} ({r['ncf_ratio_source']}). NOI growth to test date 0% (default).")
    dscr_loan = ncf / (r["dscr_min"] * k)
    dy_loan = noi / r["dy_min"]
    value = noi / r["cap"]
    ltv_loan = r["ltv_max"] * value
    ml = min(dscr_loan, dy_loan, ltv_loan)
    binding = {dscr_loan: "DSCR", dy_loan: "Debt yield", ltv_loan: "LTV"}[ml]
    w(f"7. Hurdles ({r['hurdle_source']}): DSCR {r['dscr_min']:.2f}x, DY {r['dy_min']:.2%}, LTV {r['ltv_max']:.1%}, cap {r['cap']:.2%}.")
    w(f"   DSCR loan = NCF / (DSCR x k) = ${dscr_loan:,.2f}; DY loan = NOI / DY = ${dy_loan:,.2f}; LTV loan = LTV x NOI / cap = {r['ltv_max']:.3f} x ${value:,.2f} = ${ltv_loan:,.2f}.")
    gap = balloon - ml * (1 - 0.015)
    w(f"8. Max loan = ${ml:,.2f} (binding: {binding}). Gap = balloon - max loan x (1 - 1.5%) = ${balloon:,.2f} - ${ml * 0.985:,.2f} = ${gap:,.2f} ({gap / balloon:.2%}).")
    eng = {"balloon": r["balloon"], "max_loan": r["max_loan"], "gap": r["gap"]}
    diffs = {"balloon": balloon - eng["balloon"], "max loan": ml - eng["max_loan"], "gap": gap - eng["gap"]}
    ok = all(abs(v) <= 1.0 for v in diffs.values()) and binding == r["binding"]
    w(f"9. Engine: balloon ${eng['balloon']:,.2f}, max loan ${eng['max_loan']:,.2f}, gap ${eng['gap']:,.2f}, binding {r['binding']}. "
      f"Differences: {', '.join(f'{k} ${v:,.2f}' for k, v in diffs.items())}. **{'MATCH' if ok else 'MISMATCH'}**")
    w(f"10. Break-even all-in rate {r['be_rate']:.4%} ({r['be_note']}); scenarios: +100 bp gap {r['gap_up100']:.2%}, -100 bp {r['gap_down100']:.2%}, today's rate {r['gap_today']:.2%}.")
    w("")
    return out, ok


def main():
    flags = calibration_md()
    res = pd.read_parquet(ROOT / "data/processed/results_latest.parquet")
    loans = pd.read_parquet(ROOT / "data/processed/loans_latest.parquet")[["loan_id", "payments_made"]]
    res = res.merge(loans, on="loan_id")
    r = res[(res.bucket == "ranked") & res.name.notna() & (res.n_rows == 1) & (res.ann_factor == 1) & res.noi_source.str.startswith("reported")]
    picks = [
        r[(r.ptype == "OF") & r.io_full & (r.gap > 0)].sort_values("whole_bal").iloc[len(r[(r.ptype == "OF") & r.io_full & (r.gap > 0)]) // 2],
        r[(r.ptype == "MF") & ~r.io_full & (r.io_term == 0)].sort_values("whole_bal").iloc[len(r[(r.ptype == "MF") & ~r.io_full & (r.io_term == 0)]) // 2],
        r[(r.ptype == "RT") & ~r.io_full & (r.io_term > 0)].sort_values("whole_bal").iloc[len(r[(r.ptype == "RT") & ~r.io_full & (r.io_term > 0)]) // 2],
    ]
    md = ["# Hand checks: three real loans, every step", "",
          "Each loan is recomputed with plain Python (month-by-month balloon loop, curve read straight from the FRED CSVs, sizing by hand) and compared to the engine's stored result. Tolerance $1.", ""]
    oks = []
    for p in picks:
        lines, ok = hand(p)
        md += lines; oks.append(ok)
    (ROOT / "outputs/qa/hand_checks.md").write_text("\n".join(md) + "\n")
    print("calibration flags:", flags)
    print("hand checks:", oks)
    sys.exit(0 if all(oks) else 1)


if __name__ == "__main__":
    main()
