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
from rgr.flags import CONTEXT_NAMES, FLAG_NAMES

NAMES = {**FLAG_NAMES, **CONTEXT_NAMES, "f_refi_gap": "Refi gap (flat NOI)", "f_refi_gap_proj": "Refi gap (projected NOI)"}

ASOF = pd.Timestamp("2023-12-29")
CLEAN = {"2", "5", "8", "9"}
BAD = {"3", "6", "7"}
GRACE = pd.Timedelta(days=31)
HEADLINE = ["f_hidden_stress", "f_refi_gap_proj", "f_refi_gap", "f_stale_value", "f_noi_at_risk"]  # rollover is context only (Nick 2026-12-03); projected refi gap is the default basis (Nick 2026-12-06)


def latest_outcomes():
    L = pd.read_parquet(ROOT / "data/interim/latest_loans.parquet")
    o = pd.DataFrame({"cik": L.cik, "asset": L.assetNumber})
    num = lambda c: pd.to_numeric(L[c], errors="coerce")
    dt = lambda c: pd.to_datetime(L[c], errors="coerce")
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
        d, _ = min(events, key=lambda e: e[0] if pd.notna(e[0]) else pd.Timestamp.max)
        return "bad", d, "; ".join(w for _, w in events)
    gone = pd.isna(r.bal_now) or r.bal_now == 0  # left the pool, or paid off this period (some filers leave balance blank)
    if not gone:
        return "performing", pd.NaT, "outstanding and current"
    if r.liq_code_now in CLEAN:
        return payoff(r.liq_date_now, r.test_date, f"paid off (code {r.liq_code_now})")
    if pd.isna(r.bal_now):
        return "unobserved", pd.NaT, "not in the latest filing"
    if pd.notna(r.liq_date_now) and r.liq_date_now <= r.test_date:
        return "clean (inferred)", r.liq_date_now, "balance gone, payoff on or before test date (no code)"
    if pd.isna(r.liq_date_now):
        return "clean (inferred)", pd.NaT, "balance gone, no code or date (inferred clean)"
    return "unobserved", pd.NaT, "balance gone after the test date with no payoff code"


def payoff(date, test_date, why):
    """A payoff more than GRACE after the test date means the loan sat matured and unpaid first: bad, as for any loan
    still outstanding past its test date."""
    if pd.notna(date) and pd.notna(test_date) and date > test_date + GRACE:
        return "bad", test_date, f"{why} {(date - test_date).days} days after the test date (matured unpaid until then)"
    return "clean", date, why


def apply_resolution(b):
    """Loans still unobserved whose test date passed: outcome from their deal's own filings (scripts/07)."""
    path = ROOT / "outputs/qa/maturity_resolution.csv"
    if not path.exists():
        return b
    res = pd.read_csv(path, dtype=str).set_index("loan_id")
    for i in b.index[b.outcome.eq("unobserved") & b.loan_id.isin(res.index)]:
        x = res.loc[b.at[i, "loan_id"]]
        src = f"; EDGAR accession {x.last_accession} (filed {x.last_filing_date})"
        if x.resolution == "paid off":
            d = pd.to_datetime(x.liquidationPrepaymentDate, format="%m-%d-%Y", errors="coerce")
            out = payoff(d, b.at[i, "test_date"], f"paid off ({x.basis})")
        elif x.resolution in ("loss or liquidation", "extended or modified", "matured unpaid, then left"):
            out = ("bad", b.at[i, "test_date"], f"{x.resolution} ({x.basis})")
        else:
            continue
        b.loc[i, ["outcome", "event_date", "outcome_reason"]] = [out[0], out[1], out[2] + src]
        b.at[i, "resolved_from_edgar"] = True
    return b


def metrics(b, flag):
    f = b[flag].fillna(False).astype(bool)
    bad = b.bad
    n_f = int(f.sum()); n_u = int((~f).sum())
    hits = int((f & bad).sum())
    hit_rate = hits / n_f if n_f else np.nan
    base = (bad & ~f).sum() / n_u if n_u else np.nan
    recall = hits / bad.sum() if bad.sum() else np.nan
    return {"flag": NAMES.get(flag, flag), "flagged": n_f, "hits": hits, "hit_rate": hit_rate, "base_rate_unflagged": base,
                "lift": hit_rate / base if base else np.nan, "recall": recall}


BASES = ["f_refi_gap", "f_refi_gap_proj"]


def two_by_two(d):
    """Went bad vs not, for each basis's refi-gap flag."""
    rows = {}
    for f in BASES:
        x = d[f].fillna(False).astype(bool)
        rows[NAMES[f]] = {"flagged, went bad": int((x & d.bad).sum()), "flagged, did not": int((x & ~d.bad).sum()),
                          "not flagged, went bad": int((~x & d.bad).sum()), "not flagged, did not": int((~x & ~d.bad).sum())}
    return pd.DataFrame(rows).T.to_markdown()


def verdict(c):
    """One-line answer from the disagreement cells: are the loans only one basis flags riskier than unflagged loans?"""
    fo, po, ne = c.bad_rate["flat only"], c.bad_rate["projected only"], c.bad_rate["neither"]
    better = "Projected" if fo <= ne * 1.1 < po else "Flat" if po <= ne * 1.1 < fo else "Neither basis clearly"
    return (f"Verdict (all observed loans): {better} predicted better. Loans only the flat basis flags went bad at {fo:.1%} "
            f"({int(c.loans['flat only'])} loans) vs {ne:.1%} for loans neither basis flags; loans only the projected basis flags "
            f"went bad at {po:.1%} ({int(c.loans['projected only'])} loans).")


def noi_basis_section(b, obs, tested, unknown, late, fmt, pct, order):
    """Refi-gap flag on the flat and projected NOI bases (Nick 2026-12-06), same observed loans for both."""
    a = pd.DataFrame([metrics(obs, f) for f in BASES]); t = pd.DataFrame([metrics(tested, f) for f in BASES])
    t2 = tested.assign(bad=tested.bad & ~late[tested.index])
    lates = {NAMES[f]: f"{metrics(t2, f)['lift']:.2f}x" for f in BASES}
    bnd = []
    if len(unknown):
        hi = pd.concat([tested, unknown.assign(bad=True)]); lo = pd.concat([tested, unknown.assign(bad=False)])
        bnd = [f"Bounds for the {len(unknown)} unknown loans (test date passed): " + "; ".join(
            f"{NAMES[f]} lift {min(x := (metrics(lo, f)['lift'], metrics(hi, f)['lift'])):.2f}x-{max(x):.2f}x" for f in BASES) + ".", ""]
    def cells(d):
        f, p = d.f_refi_gap.fillna(False).astype(bool), d.f_refi_gap_proj.fillna(False).astype(bool)
        c = pd.Series(np.select([f & p, f & ~p, ~f & p], ["both bases", "flat only", "projected only"], "neither"), index=d.index)
        return d.groupby(c).bad.agg(loans="size", bad_rate="mean").reindex(["both bases", "flat only", "projected only", "neither"])
    bands_p = tested.groupby("band_proj").agg(loans=("loan_id", "size"), bad_rate=("bad", "mean")).reindex(order)
    def win(df):
        lift, rec = df.set_index("flag").lift, df.set_index("flag").recall
        return (f"lift {lift.idxmax()} ({lift.max():.2f}x vs {lift.min():.2f}x); "
                f"share of bad loans caught {rec.idxmax()} ({rec.max():.1%} vs {rec.min():.1%})")
    return ["## Refi gap on each NOI basis: flat vs projected", "",
            ("Projected (the app default) = today's NOI grown to the test date at the "
            "historical same-store growth measured only in the Dec 2023 filings (latest financials end 2023-10-31; type x CBSA, "
            "else type x state, else type national, min 10 loans), winsorized at the 5th / 95th percentile within type using the "
            "Dec 2023 ranked loans only (outputs/qa/projected_noi.md); growth tables leave out loans excluded from the screen (co-ops, defeased collateral, full defeasance). Flat (stress) = today's NOI held to the test date. No data after 2023-12-29 enters the growth rate. One "
            "loan's property type was backfilled from a later filing (type only). Same observed loans on both bases; nothing tuned."), "",
            "All observed loans:", "", fmt(a), "", two_by_two(obs), "",
            f"Maturity test (test date passed by Nov 2026, {len(tested):,} loans):", "", fmt(t), "", two_by_two(tested), "",
            "Where the bases disagree (bad rate by cell). All observed:", "", pct(cells(obs)), "", "Test date passed:", "", pct(cells(tested)), "",
            *bnd,
            "Late-payoff sensitivity (payoffs more than 31 days after the test date counted clean), refi-gap lift on matured loans: "
            + ", ".join(f"{k} {v}" for k, v in lates.items()) + ".", "",
            "Bad rate by projected-basis band (all observed):", "", pct(obs.groupby("band_proj").agg(loans=("loan_id", "size"), bad_rate=("bad", "mean")).reindex(order)), "",
            "Bad rate by projected-basis band (test date passed):", "", pct(bands_p), "",
            "Which basis predicted better: all observed loans, " + win(a) + ". Maturity test, " + win(t) + ". "
            f"On matured loans the two bases differ by {abs(int(t.flagged.diff().iloc[1]))} flagged and {abs(int(t.hits.diff().iloc[1]))} bad loans "
            "out of " + f"{len(tested):,}" + ": too few to call a winner there. "
            + verdict(cells(obs)), ""]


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
    b["tested"] = b.test_date <= pd.Timestamp("2026-11-30")
    b["resolved_from_edgar"] = False
    b = apply_resolution(b)
    b["bad"] = b.outcome.eq("bad")
    b.to_parquet(ROOT / "data/backtest/backtest_loans.parquet", index=False)

    obs = b[b.outcome != "unobserved"]
    allm = pd.DataFrame([metrics(obs, f) for f in HEADLINE])
    tested = obs[obs.tested]
    tm = pd.DataFrame([metrics(tested, f) for f in HEADLINE])
    unknown = b[b.tested & b.outcome.eq("unobserved")]
    late = b.outcome_reason.fillna("").str.contains("matured unpaid until then")
    ctx = pd.DataFrame([metrics(obs, "f_rollover"), metrics(tested, "f_rollover")], index=["all observed", "test date passed"])
    order = ["no gap", "0-10%", "10-25%", "over 25%"]
    bands = obs.groupby("band").agg(loans=("loan_id", "size"), bad_rate=("bad", "mean")).reindex(order)
    bands_t = tested.groupby("band").agg(loans=("loan_id", "size"), bad_rate=("bad", "mean")).reindex(order)

    def fmt(df, index=False):
        d = df.copy()
        for c in ["hit_rate", "base_rate_unflagged", "recall"]:
            d[c] = (d[c] * 100).round(1).astype(str) + "%"
        d["lift"] = d.lift.round(2).astype(str) + "x"
        return d.to_markdown(index=index)

    def pct(df):
        d = df.copy(); d["bad_rate"] = (d.bad_rate * 100).round(1).astype(str) + "%"
        return d.to_markdown()

    if len(unknown):
        hi = pd.concat([tested, unknown.assign(bad=True)]); lo = pd.concat([tested, unknown.assign(bad=False)])
        bounds = ["", f"{len(unknown)} loans whose test date passed are still unknown after the EDGAR check. Bounds with all of them bad / all clean:", "",
                  "All unknown bad:", "", fmt(pd.DataFrame([metrics(hi, f) for f in HEADLINE])), "",
                  "All unknown clean:", "", fmt(pd.DataFrame([metrics(lo, f) for f in HEADLINE]))]
    else:
        bounds = ["", "No loan whose test date passed is still unknown, so no bounds are needed."]
    beat = allm[allm.hit_rate <= allm.base_rate_unflagged].flag.tolist() + [f + " (test date passed)" for f in tm[tm.hit_rate <= tm.base_rate_unflagged].flag]
    n_res = int(b.resolved_from_edgar.sum())
    rc = pd.read_csv(ROOT / "outputs/qa/maturity_resolution.csv").resolution.value_counts()
    res_counts = ", ".join(f"{k} {v}" for k, v in rc.items())
    t2 = tested.assign(bad=tested.bad & ~late[tested.index])
    late_lift = metrics(t2, "f_refi_gap")["lift"]
    basis_md = noi_basis_section(b, obs, tested, unknown, late, fmt, pct, order)
    md = ["# Backtest: flagged as of Dec 2023, outcomes tracked through Nov 2026", "",
          "Flags computed with data known on 2023-12-29: Dec 2023 filings, the 2023-12-29 Treasury curve (forward rates), SOFR spot 2023-12-29 held flat for floating loans (labeled), and hurdles calibrated on loans originated in the 12 months before 2023-12-29. Nothing was tuned after seeing outcomes.", "",
          "Outcome (bad) = after 2023-12-29: special servicing transfer, 60+ days delinquent or non-performing matured (status 2/3/5), matured or past ARD and still outstanding (including loans paid off more than 31 days after the test date), modification or extension, or left the pool by disposition / liquidation / DPO (codes 3/6/7). Codes from the SEC EDGAR ABS XML Technical Specification v1.4 (eis_ABS_CMBSAssetData.xsd).", "",
          f"Loans: {len(b):,} ranked in Dec 2023; outcomes: {b.outcome.value_counts().to_dict()}. Unobserved loans are excluded from the rates below. Overall bad rate {obs.bad.mean():.1%} of {len(obs):,} observed loans.", "",
          "Rollover is not a headline flag (it did not beat the unflagged base rate in the first run); its numbers are under Context.", "",
          "## All observed loans", "", fmt(allm), "",
          f"## Loans whose test date has already passed (on or before Nov 2026): {len(tested):,} loans, bad rate {tested.bad.mean():.1%}", "",
          f"These are the loans for which the refinance test has actually happened. The first run left 185 of them unobserved. Most were a reading error: the latest filing still lists them with a payoff code but a blank balance, and the old rule treated a blank balance as missing before checking the code (fixed). Every one of the 185 was also checked in its deal's own ABS-EE filings for the last month it appears and the month after (outputs/qa/maturity_resolution.csv, one accession per loan: {res_counts}); the two sources agree, and {n_res} loans could only be settled from that check. {int((late & b.tested).sum())} loans paid off more than 31 days after their test date and count as bad (matured unpaid until the payoff); counted clean instead, refi-gap lift would be {late_lift:.2f}x.", "",
          fmt(tm)] + bounds + ["",
          "## Bad rate by refi-gap band (Dec 2023 base case, flat NOI; projected bands are in the NOI basis section)", "", "All observed:", "", pct(bands), "", "Test date passed:", "", pct(bands_t), "",
          *basis_md,
          "## Context: rollover (not predictive in backtest)", "", fmt(ctx, index=True), "",
          "## Definitions", "", "- Hit rate = bad outcomes among flagged loans. Base rate = bad outcomes among loans without that flag. Lift = hit rate / base rate. Recall = share of all bad outcomes that carried the flag in Dec 2023.",
          "- Loans that left the pool with no liquidation code count as clean when the payoff date is on or before the test date (labeled 'clean (inferred)').", "",
          "## Limits", "",
          "- Public asset-level data starts with deals issued from late 2016, so most Dec 2023 loans have 10-year maturities in 2027 or later: only " + f"{int(b.tested.sum()):,}" + " reached their test date by Nov 2026. The all-loan table therefore mostly measures early distress, not the refinance itself.",
          "",
          "## Flags that did not beat the unflagged base rate", ""] + ([f"- {x}" for x in beat] or ["- none"])
    (ROOT / "outputs/qa/backtest.md").write_text("\n".join(md) + "\n")
    print(allm.round(3).to_string()); print(tm.round(3).to_string()); print(ctx.round(3).to_string()); print(bands_t)
    print("unknown after resolution:", len(unknown), "late payoffs (tested):", int((late & b.tested).sum()), "did not beat:", beat)


if __name__ == "__main__":
    main()
