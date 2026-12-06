"""QA for the Projected NOI basis (Nick, 2026-12-06): growth-rate distribution by property type, winsorizing, headline on
both bases, flag flips and the loans that move most. Writes outputs/qa/projected_noi.md.

Usage: python scripts/qa_projected_noi.py
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rgr import growth

OUT = ROOT / "outputs/qa/projected_noi.md"
PCT = lambda x: f"{x * 100:.2f}%"


def dist(x, by):
    q = x.groupby(by).quantile([0.05, 0.25, 0.5, 0.75, 0.95]).unstack()
    q.columns = ["P5", "P25", "median", "P75", "P95"]
    q.insert(0, "loans", x.groupby(by).size())
    return q


def fmt(df):
    d = df.copy()
    for c in d.columns:
        if c not in ("loans", "clipped", "years to test (median)", "multiple (median)", "multiple (max)", "multiple (min)"):
            d[c] = d[c].map(PCT)
    return d


def snapshot(label):
    r = pd.read_parquet(ROOT / f"data/processed/results_{label}.parquet")
    r = r[r.bucket == "ranked"].copy()
    loans = pd.read_parquet(ROOT / f"data/processed/loans_{label}.parquet")
    ct = growth.cal_type(r.ptype)
    b = growth.winsor_bounds(r)
    raw = dist(r.hist_growth, ct.values)
    app = dist(r.growth_proj, ct.values)
    app.insert(1, "clipped", (r.hist_growth != r.growth_proj).groupby(ct.values).sum())
    mult = (1 + r.growth_proj) ** r.years_to_test
    app["years to test (median)"] = r.years_to_test.groupby(ct.values).median().round(1)
    app["multiple (median)"] = mult.groupby(ct.values).median().round(3)
    app["multiple (min)"] = mult.groupby(ct.values).min().round(3)
    app["multiple (max)"] = mult.groupby(ct.values).max().round(3)
    obs = growth.loan_growth(loans).dropna()
    meas = dist(obs, growth.cal_type(loans.ptype[obs.index]).values)
    level = pd.crosstab(ct.values, r.hist_growth_level)
    odd = app[(app["median"] < -0.10) | (app["median"] > 0.10)].index.tolist()
    head = {}
    for sfx in ("", "_proj"):
        g = r[r["gap" + sfx] > 0]
        head["Flat (stress)" if not sfx else "Projected (historical growth)"] = {
            "loans with a gap": f"{len(g):,}", "total gap": f"${g['gap' + sfx].sum() / 1e9:.2f}bn",
            "balloons of gap loans": f"${g.balloon.sum() / 1e9:.1f}bn",
            **{f"band {k}": f"{v:,}" for k, v in r["band" + sfx].value_counts().reindex(["no gap", "0-10%", "10-25%", "over 25%"]).items()}}
    flips_on = r[~r.f_refi_gap & r.f_refi_gap_proj]
    flips_off = r[r.f_refi_gap & ~r.f_refi_gap_proj]
    both = r[r.f_refi_gap & r.f_refi_gap_proj]
    dgap = (r.gap_proj.clip(lower=0) - r.gap.clip(lower=0))
    top_up = r.assign(dgap=dgap).nlargest(8, "dgap")[["name", "ptype", "cbsa_title", "state", "test_date", "growth_proj", "hist_growth_level", "gap", "gap_proj", "dgap"]]
    for c in ["gap", "gap_proj", "dgap"]:
        top_up[c] = (top_up[c] / 1e6).round(1)
    top_up["growth_proj"] = top_up.growth_proj.map(PCT)
    top_up["test_date"] = top_up.test_date.dt.strftime("%Y-%m-%d")
    by_sign = pd.DataFrame({
        "loans": r.groupby(r.growth_proj < 0).size(),
        "gap change ($bn)": dgap.groupby(r.growth_proj < 0).sum().div(1e9).round(2)}).rename(index={True: "negative growth", False: "zero or positive growth"})
    feed = loans[growth.loan_growth(loans).notna()]
    excl = feed[feed.bucket == "excluded"]
    cbsa_cells = growth.growth_tables(loans[loans.bucket != "excluded"])["type x CBSA"]
    nyc = cbsa_cells.reset_index().query("ctype == 'ALL' and cbsa == '35620'")
    hud = r[r["name"].str.upper().str.contains("60 HUDSON")]
    ny = ((f"Median {PCT(nyc['median'].iloc[0])} from {int(nyc['size'].iloc[0])} loans" if len(nyc) else "No cell (under 10 loans): falls back to type x state")
          + "; 60 Hudson: " + "; ".join(f"growth {PCT(h.growth_proj)} ({h.hist_growth_level}), gap flat ${h.gap / 1e6:,.1f}M, projected ${h.gap_proj / 1e6:,.1f}M (negative = no gap)" for _, h in hud.iterrows()) + ".")
    low = cbsa_cells[cbsa_cells["median"] < -0.10].reset_index()
    low_rows = []
    for _, c in low.iterrows():
        m = feed[(growth.cal_type(feed.ptype) == c.ctype) & (feed.cbsa == c.cbsa)]
        clean = growth.loan_growth(m[m.bucket != "excluded"]).dropna()
        low_rows.append(f"- {c.ctype} x CBSA {c.cbsa}: median {PCT(c['median'])} from {int(c['size'])} loans, of which "
                        f"{int((m.bucket == 'excluded').sum())} are excluded from the screen ({', '.join(f'{k} {v}' for k, v in m[m.bucket == 'excluded'].ptype.value_counts().items())}); "
                        f"without them: {PCT(clean.median()) if len(clean) >= growth.MIN_N else 'under 10 loans'} ({len(clean)} loans). "
                        f"Ranked loans on this rate: {int(((growth.cal_type(r.ptype) == c.ctype) & (r.cbsa == c.cbsa) & (r.hist_growth_level == 'type x CBSA')).sum())}.")
    md_odd = ["### Odd: growth cells below -10%/yr", "",
              (f"Loans excluded from the screen do not feed the growth tables (Nick 2026-12-06): {len(excl)} such loans with both NOI figures left out "
              f"({', '.join(f'{k} {v}' for k, v in excl.ptype.value_counts().items())})."), "",
              *(low_rows or ["- none"]), "",
              "### New York 'other' (ALL x CBSA 35620), the cell co-ops used to drive", "", ny, ""]
    md = [f"## Snapshot {label} (as of {r["asof"].iloc[0]:%Y-%m-%d}), {len(r):,} ranked loans", "",
          "### Headline on each basis", "", pd.DataFrame(head).to_markdown(), "",
          (f"Refi-gap flag: {len(both):,} on both bases, {len(flips_off):,} flat only (projected growth closes the gap), "
          f"{len(flips_on):,} projected only (negative growth opens one)."), "",
          "Gap change from flat to projected by sign of the growth rate (gap floored at 0):", "", by_sign.to_markdown(), "",
          "### Winsorizing bounds (5th / 95th percentile of the applied rate, within type, this snapshot's ranked loans)", "",
          b.map(PCT).to_markdown(), "",
          "### Applied rate by type, before winsorizing (hist_growth)", "", fmt(raw).to_markdown(), "",
          "### Applied rate by type, after winsorizing (growth_proj), with the NOI multiple (1+g)^years to the test date", "",
          fmt(app).to_markdown(), "",
          "### Level the rate came from (loans)", "", level.to_markdown(), "",
          "### Loan-level same-store growth measured in the filings (input to the medians)", "",
          "Annualized growth of recent NOI over securitization NOI, loans with both at least one year apart.", "",
          fmt(meas).to_markdown(), "",
          "### Types with a median applied rate outside -10% to +10%/yr", "", ", ".join(odd) if odd else "None.", "",
          "### Largest gap increases on the projected basis ($M)", "", top_up.to_markdown(index=False), "", *md_odd]
    return md


def main():
    md = ["# Projected NOI basis: growth rates and results", "",
          ("Decided by Nick 2026-12-06. Projected basis = today's test NOI (and NCF, so the loan's own NCF / NOI ratio holds) "
          "grown from the snapshot date to the test date at the historical same-store NOI growth already in the data "
          "(hist_growth: median by type x CBSA with at least 10 loans, else type x state, else type national). "
          "The applied rate is winsorized at the 5th / 95th percentile within calibration type, using that snapshot's "
          "ranked loans only (within type, kept by Nick 2026-12-06). Negative growth is kept. "
          "Projected is the app default (Nick 2026-12-06); Flat basis = today's NOI held flat to the test date, the stress case. Growth tables leave out loans excluded from the screen. "
          "Hidden stress, stale value and NOI at risk use today's numbers on both bases; only refi-gap results change."), "",
          ("Growth is history, not a forecast: it is measured as recent NOI over the underwritten securitization NOI, "
          "which tends to be optimistic, so measured growth is biased down (conservative)."), ""]
    for label in ("latest", "2023"):
        md += snapshot(label)
    OUT.write_text("\n".join(md) + "\n")
    print("\n".join(md[:60]))


if __name__ == "__main__":
    main()
