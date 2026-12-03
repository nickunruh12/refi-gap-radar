"""Annualization audit (spot check 2026-12-03): outputs/qa/annualization_audit.md.

Under the old rule, a partial-year period was read as already annual whenever the reported debt service reconciled
to the payment x 12. The new rule (rgr/normalize.annualize) also needs reported income to look annual. This script
compares the two readings on the latest rows and lists the ranked loans whose income basis changed.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OLD_SNAP = ("reported period already annual", "income annualized by financials period; debt service reported annual")
CHANGED = "income annualized by financials period; debt service reported annual"


def ratios(d):
    """Income vs securitization under both readings (revenue when both revenues are reported, else NOI)."""
    date_fac = 12 / (((d.fin_end - d.fin_start).dt.days + 1) / 30.4375)
    rev_ok = (d.rev_raw > 0) & (d.rev_sec > 0)
    used = np.where(rev_ok, "revenue", "NOI")
    inc = d.rev_raw.where(rev_ok, d.noi_raw).where(lambda x: x > 0)
    sec = d.rev_sec.where(rev_ok, d.noi_sec).where(lambda x: x > 0)
    return d.assign(date_fac=date_fac, income_used=used, r_annual=inc / sec, r_period=inc * date_fac / sec,
                    noi_r_annual=d.noi_raw / d.noi_sec.where(d.noi_sec > 0), noi_r_period=d.noi_raw * date_fac / d.noi_sec.where(d.noi_sec > 0))


def summary(g):
    return pd.Series({"rows": len(g), "median income / sec, read as annual": g.r_annual.median(),
                      "median income / sec, annualized by period": g.r_period.median(),
                      "median NOI / sec, read as annual": g.noi_r_annual.median(),
                      "median NOI / sec, annualized by period": g.noi_r_period.median(),
                      "median occupancy": g.occ.where(g.occ <= 1).median()})


def main():
    rows = ratios(pd.read_parquet(ROOT / "data/interim/latest_rows.parquet"))
    short = rows[(rows.fin_months >= 2.5) & (rows.fin_months < 10) & rows.ds_raw.notna()]
    short = short.assign(group=np.select(
        [short.ann_method.str.startswith("reported period already annual"), short.ann_method.str.startswith(CHANGED)],
        ["old snap kept (debt service and income both annual)", "old snap undone (income reads as partial year)"],
        "annualized by period under both rules"))
    tab = short.groupby("group").apply(summary, include_groups=False).T
    res = pd.read_parquet(ROOT / "data/processed/results_latest.parquet")
    ch = res[(res.bucket == "ranked") & res.ann_method.str.startswith(CHANGED) & ((res.ann_factor - 1).abs() > 0.02)].copy()
    ch = ch.merge(rows[["deal", "asset", "income_used", "r_annual", "r_period"]], on=["deal", "asset"], how="left")
    ch["old_dscr"] = ch.dscr_now / ch.ann_factor
    out = ch.sort_values("whole_bal", ascending=False)[
        ["name", "deal", "ptype", "fin_months", "ann_factor", "income_used", "r_annual", "r_period", "occ", "old_dscr", "dscr_now", "f_hidden_stress"]]
    for c in ["ann_factor", "r_annual", "r_period", "old_dscr", "dscr_now"]:
        out[c] = out[c].round(2)
    left_hs = int(((ch.old_dscr < 1) & ~ch.f_hidden_stress.astype(bool)).sum())
    md = ["# Annualization audit (latest filings, data as of 2026-12-01)", "",
          ("Question (Nick, 2026-12-03): loans with a period of about six months were read as already annual because the reported debt "
          "service matched the payment x 12. Orange City (BMO 2024-C9) and Shoppes at Dadeland (Benchmark 2025-B41) were examples."), "",
          "## Evidence: rows with a 2.5-10 month period and reported debt service", "",
          ("'Income' is revenue when the filing reports both recent and securitization revenue (revenue moves less than NOI, "
          "which takes one-off expenses), else NOI. 'sec' is the securitization figure."), "",
          tab.to_markdown(floatfmt=".2f"), "",
          ("- Where the old snap is kept, reported income read as annual sits at about the securitization level (median near 1.0x); "
          "annualizing it would put income at almost 2x underwriting at the same occupancy. The debt-service snap is right for these."),
          ("- Where the snap is undone, income read as annual is far below underwriting and annualizing brings it back near 1x. "
          "These filers reported annual debt service next to six months of income. Orange City is one (revenue 0.57x underwriting read "
          "as annual, 1.15x annualized, at 95% occupancy)."), "",
          "## Rule chosen", "",
          ("Debt service and income are annualized separately. Debt service keeps the old test (snap to annual when it reconciles to the "
          "payment x 12). Income snaps to annual only if debt service snapped AND income read as annual is closer to the securitization "
          "figure (on a log scale) than income annualized by the period. With no securitization income to compare, income is "
          "annualized by the period, since the period dates are what the filing states. The ann_method label on each loan says which "
          "reading was used. Test: tests/test_data_fixes_1203.py."), "",
          ("Rejected alternatives. NOI alone as the test: NOI swings with one-off expenses, and on 190 rows NOI and revenue disagree; "
          "revenue is the steadier signal, and the rule falls back to NOI only when revenue is missing. Adjusting for occupancy: "
          "securitization occupancy is not carried through the pipeline, and current occupancy is 95-100% on most of these rows, so it "
          "would not change the call."), "",
          ("Shoppes at Dadeland stays annual under the evidence: revenue read as annual is 0.81x underwriting vs 1.64x annualized "
          "(NOI 0.73x vs 1.47x) at 100% occupancy. Revenue 64% above underwriting one year after origination is less plausible "
          "than 19% below. It remains in hidden stress (DSCR on NCF 0.94x). Worth a look at the servicer report if it matters."), "",
          f"## Ranked loans whose income basis changed ({len(out)}; factor moved by more than 2%)", "",
          f"old_dscr = DSCR on NCF under the old rule; dscr_now = under the new rule. {left_hs} of these left the hidden-stress flag.", "",
          out.to_markdown(index=False), "",
          "## Galleria 57 and University Square (office, DSCR on NCF about 0.01x)", "",
          ("Both are kept: the low NOI is in the filings, not an artifact of the annualization. Each is annualized by its own period, "
          "and the reported debt service matches that period (ds x factor = the payment x 12)."), "",
          "| | Galleria 57 (BANK 2019-BNK24) | University Square (BANK 2019-BNK19) |",
          "|---|---|---|",
          "| Underwriting revenue / NOI | $9.71M / $4.53M | $12.74M / $7.93M |",
          "| Dec 2023 filing (period, occupancy) | Jan-Jun 2023, 80% | Jan-Sep 2023, 72% |",
          "| Revenue / opex, annualized | $7.89M / $5.60M | $11.05M / $5.03M |",
          "| Latest filing (period, occupancy) | Jan-Mar 2026, 55% | Jan-Jun 2026, 62% |",
          "| Revenue / opex, annualized | $6.63M / $6.53M | $6.07M / $5.24M |",
          "| NOI / NCF, annualized | $0.10M / $0.03M | $0.82M / $0.06M |",
          "| Debt service, annual | $1.83M | $4.03M |", "",
          ("Revenue falls across the two filings in line with occupancy, so the decline is real. The weak point is Galleria's opex: "
          "one quarter annualized ($6.53M) is about $0.9M above its 2023 run rate, and Q1 can carry lumpy costs. At the 2023 opex run "
          "rate NOI would be about $1.0M against $1.83M of debt service, about 0.57x, so it stays in hidden stress either way. "
          "University Square's NCF ($0.06M) is far below its NOI ($0.82M) because the filing deducts about $0.76M a year of "
          "leasing costs and reserves. On NOI the coverage is about 0.2x, still below 1.0x. Its revenue fell faster than "
          "occupancy (down 45% vs 72% to 62% occupied), which points to free rent or lease restructuring. That would need the "
          "servicer report to confirm."), ""]
    (ROOT / "outputs/qa/annualization_audit.md").write_text("\n".join(md))
    print(tab.round(2).to_string()); print("changed ranked loans", len(out), "left hidden stress", left_hs)


if __name__ == "__main__":
    main()
