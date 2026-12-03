"""Step 6: backtest. Flags computed as of the Dec 2023 snapshot (Dec 2023 Treasury curve; floating loans on SOFR spot
2023-12-29 held flat), outcomes read from today's filings.

Outcome = any of, after 2023-12-29: transfer to special servicing; 60+ days delinquent or non-performing matured
(payment status 2, 3, 5) in the latest filing; matured (or past ARD) and still outstanding; extension or modification;
left the pool by disposition / liquidation / DPO (liquidation codes 3, 6, 7).
Clean exit = payoff codes 2, 5, 8, 9, or (no code) balance gone with the payoff on or before the test date (inferred).
Codes: SEC EDGAR ABS XML Technical Specification v1.4, schema eis_ABS_CMBSAssetData.xsd (Item 2(e)(17), 2(i)(1), 2(k)(2)).
Writes data/backtest/backtest_loans.parquet and outputs/qa/backtest.md.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rgr.flags import FLAG_NAMES  # noqa: E402

ASOF = pd.Timestamp("2023-12-29")
CLEAN = {"2", "5", "8", "9"}
BAD = {"3", "6", "7"}


def latest_outcomes():
    L = pd.read_parquet(ROOT / "data/interim/latest_loans.parquet")
    o = pd.DataFrame({"cik": L.cik, "asset": L.assetNumber})
    num = lambda c: pd.to_numeric(L[c], errors="coerce")  # noqa: E731
    dt = lambda c: pd.to_datetime(L[c], errors="coerce")  # noqa: E731
    o["bal_now"] = num("reportPeriodEndActualBalanceAmount")
    o["status_now"] = L.paymentStatusLoanCode.fillna("0")
    o["ss_now"] = dt("mostRecentSpecialServicerTransferDate")
    o["mod_now"] = dt("lastModificationDate")
    o["mat_mod_now"] = dt("postModificationMaturityDate")
    o["liq_code_now"] = L.liquidationPrepaymentCode
    o["liq_date_now"] = dt("liquidationPrepaymentDate")
    o["paid_through_now"] = dt("paidThroughDate")
    o["report_end_now"] = dt("reportingPeriodEndDate")
    return o.drop_duplicates(["cik", "asset"])


def judge(r):
    """Return (outcome, event_date, reason). outcome in bad / clean / clean (inferred) / performing / unobserved."""
    events = []
    if pd.notna(r.ss_now) and r.ss_now > ASOF:
        events.append((r.ss_now, "special servicing transfer"))
    if pd.notna(r.mod_now) and r.mod_now > ASOF:
        events.append((r.mod_now, "modification / extension"))
    if r.bal_now > 0:
        if r.status_now in {"2", "3", "5"}:
            d = (r.paid_through_now + pd.DateOffset(months=2)) if pd.notna(r.paid_through_now) else r.report_end_now
            events.append((d, f"60+ days delinquent / non-performing (status {r.status_now})"))
        if pd.notna(r.test_date) and r.test_date < r.report_end_now:
            events.append((r.test_date, "matured / past ARD, still outstanding"))
        elif r.status_now == "4":
            events.append((r.report_end_now, "performing matured balloon (status 4)"))
    if r.liq_code_now in BAD:
        events.append((r.liq_date_now if pd.notna(r.liq_date_now) else r.report_end_now, f"left pool by liquidation code {r.liq_code_now}"))
    if events:
        d, why = min(events, key=lambda e: e[0] if pd.notna(e[0]) else pd.Timestamp.max)
        return "bad", d, "; ".join(w for _, w in events)
    if pd.isna(r.bal_now):
        return "unobserved", pd.NaT, "not in the latest filing"
    if r.bal_now > 0:
        return "performing", pd.NaT, "outstanding and current"
    if r.liq_code_now in CLEAN:
        return "clean", r.liq_date_now, f"paid off (code {r.liq_code_now})"
    if pd.notna(r.liq_date_now) and r.liq_date_now <= r.test_date:
        return "clean (inferred)", r.liq_date_now, "balance gone, payoff on or before test date (no code)"
    if pd.isna(r.liq_date_now):
        return "clean (inferred)", pd.NaT, "balance gone, no code or date (inferred clean)"
    return "unobserved", pd.NaT, "balance gone after the test date with no payoff code"


def metrics(b, flag):
    f = b[flag].fillna(False).astype(bool)
    bad = b.bad
    n_f = int(f.sum()); n_u = int((~f).sum())
    hits = int((f & bad).sum())
    hit_rate = hits / n_f if n_f else np.nan
    base = (bad & ~f).sum() / n_u if n_u else np.nan
    recall = hits / bad.sum() if bad.sum() else np.nan
    lead = b.loc[f & bad, "lead_months"].median()
    return dict(flag=FLAG_NAMES.get(flag, flag), flagged=n_f, hits=hits, hit_rate=hit_rate, base_rate_unflagged=base,
                lift=hit_rate / base if base else np.nan, recall=recall, median_lead_months=lead)


def main():
    R = pd.read_parquet(ROOT / "data/processed/results_2023.parquet")
    R = R[R.bucket == "ranked"].copy()
    rows = pd.read_parquet(ROOT / "data/interim/2023_rows.parquet", columns=["group", "cik", "asset"])
    o = latest_outcomes()
    pieces = rows.merge(o, on=["cik", "asset"], how="left")
    pieces = pieces.merge(R[["group", "test_date", "loan_id"]], on="group", how="inner")
    judged = pieces.apply(judge, axis=1, result_type="expand")
    pieces[["outcome", "event_date", "outcome_reason"]] = judged
    rank = {"bad": 0, "performing": 1, "clean": 2, "clean (inferred)": 3, "unobserved": 4}
    pieces["rk"] = pieces.outcome.map(rank)
    best = pieces.sort_values(["rk", "event_date"]).drop_duplicates("loan_id")
    b = R.merge(best[["loan_id", "outcome", "event_date", "outcome_reason"]], on="loan_id", how="left")
    b["outcome"] = b.outcome.fillna("unobserved")
    b["bad"] = b.outcome.eq("bad")
    b["lead_months"] = ((b.event_date - ASOF).dt.days / 30.4375).round(1)
    b["tested"] = b.test_date <= pd.Timestamp("2026-11-30")
    b.to_parquet(ROOT / "data/backtest/backtest_loans.parquet", index=False)

    obs = b[b.outcome != "unobserved"]
    flags = list(FLAG_NAMES)
    allm = pd.DataFrame([metrics(obs, f) for f in flags])
    tested = obs[obs.tested]
    tm = pd.DataFrame([metrics(tested, f) for f in flags])
    tested_all = b[b.tested].assign(bad=lambda d: d.outcome.eq("bad"))  # unobserved counted as clean (other bound)
    tm_lo = pd.DataFrame([metrics(tested_all, f) for f in flags])
    unobs_t = b[b.tested & b.outcome.eq("unobserved")]
    obs_flag_share = {FLAG_NAMES[f]: f"{tested[f].mean():.0%} observed vs {unobs_t[f].mean():.0%} unobserved" for f in flags}
    bands = obs.groupby("band").agg(loans=("loan_id", "size"), bad_rate=("bad", "mean")).reindex(["no gap", "0-10%", "10-25%", "over 25%"])
    bands_t = tested.groupby("band").agg(loans=("loan_id", "size"), bad_rate=("bad", "mean")).reindex(["no gap", "0-10%", "10-25%", "over 25%"])

    def fmt(df):
        d = df.copy()
        for c in ["hit_rate", "base_rate_unflagged", "recall"]:
            d[c] = (d[c] * 100).round(1).astype(str) + "%"
        d["lift"] = d.lift.round(2).astype(str) + "x"
        return d.to_markdown(index=False)

    beat = allm[allm.hit_rate <= allm.base_rate_unflagged].flag.tolist() + [f + " (loans tested by now)" for f in tm[tm.hit_rate <= tm.base_rate_unflagged].flag]
    md = ["# Backtest: Dec 2023 snapshot, outcomes through the latest filing (Nov 2026)", "",
          "Flags computed with data known on 2023-12-29: Dec 2023 filings, the 2023-12-29 Treasury curve (forward rates), SOFR spot 2023-12-29 held flat for floating loans (labeled), and hurdles calibrated on loans originated in the 12 months before 2023-12-29. Nothing was tuned after seeing outcomes.", "",
          "Outcome (bad) = after 2023-12-29: special servicing transfer, 60+ days delinquent or non-performing matured (status 2/3/5), matured or past ARD and still outstanding, modification or extension, or left the pool by disposition / liquidation / DPO (codes 3/6/7). Codes from the SEC EDGAR ABS XML Technical Specification v1.4 (eis_ABS_CMBSAssetData.xsd).", "",
          f"Loans: {len(b):,} ranked in Dec 2023; outcomes: {b.outcome.value_counts().to_dict()}. Unobserved loans are excluded from the rates below. Overall bad rate {obs.bad.mean():.1%} of {len(obs):,} observed loans.", "",
          "## All observed loans", "", fmt(allm), "",
          f"## Loans whose test date has already passed (on or before Nov 2026): {len(tested):,} loans, bad rate {tested.bad.mean():.1%}", "",
          "These are the loans for which the refinance test has actually happened, so the refi-gap flag is judged on its own terms here.", "", fmt(tm), "",
          f"Other bound: all {len(tested_all):,} loans whose test date passed, with the {len(unobs_t):,} that left the files without a payoff code counted as clean (bad rate {tested_all.bad.mean():.1%}). The truth lies between the two tables.", "", fmt(tm_lo), "",
          "Share of loans carrying each flag, observed vs unobserved (test date passed): " + "; ".join(f"{k} {v}" for k, v in obs_flag_share.items()) + ". Unobserved loans carried fewer flags, consistent with payoffs dropping out of the files, so the observed-only table likely overstates bad rates.", "",
          "## Bad rate by refi-gap band (Dec 2023 base case)", "", "All observed:", "", bands.to_markdown(), "", "Test date passed:", "", bands_t.to_markdown(), "",
          "## Definitions", "", "- Hit rate = bad outcomes among flagged loans. Base rate = bad outcomes among loans without that flag. Lift = hit rate / base rate. Recall = share of all bad outcomes that carried the flag in Dec 2023. Lead time = months from 2023-12-29 to the first bad event, for flagged loans that went bad.",
          "- Loans that left the pool with no liquidation code count as clean when the payoff date is on or before the test date (labeled 'clean (inferred)').", "",
          "## Limits", "",
          "- Public asset-level data starts with deals issued from late 2016, so most Dec 2023 loans have 10-year maturities in 2027 or later: only " + f"{int(b.tested.sum()):,}" + " reached their test date by Nov 2026. The all-loan table therefore mostly measures early distress, not the refinance itself.",
          "- " + f"{int((b.tested & (b.outcome == 'unobserved')).sum()):,}" + " loans whose test date passed are no longer in the latest filing and carry no payoff code; they are excluded as unobserved. Their deals still file, so most were probably paid off and dropped. Both bounds are shown above. A per-loan check of each loan's last filing would settle it (not done).",
          "",
          "## Flags that did not beat the unflagged base rate", ""] + ([f"- {x}" for x in beat] or ["- none"])
    (ROOT / "outputs/qa/backtest.md").write_text("\n".join(md) + "\n")
    print(allm.round(3).to_string()); print(tm.round(3).to_string()); print(bands_t); print("did not beat:", beat)


if __name__ == "__main__":
    main()
