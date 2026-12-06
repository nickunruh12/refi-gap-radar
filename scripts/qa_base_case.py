"""Base-case summary of the latest universe for the deliverables: outputs/qa/base_case.md (numbers computed, not typed)."""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rgr import refi

r = pd.read_parquet(ROOT / "data/processed/results_latest.parquet")
flat = r[r.bucket == "ranked"]
gf = flat[flat.gap > 0]
# headline basis = Projected (Nick 2026-12-06): swap in the stored projected results
k = flat.assign(**{c: flat[c + "_proj"] for c in ["gap", "gap_pct", "band", "binding", "max_loan"]})
g = k[k.gap > 0]
by_band = k.groupby("band").agg(loans=("loan_id", "size"), balloon_bn=("balloon", lambda s: round(s.sum() / 1e9, 1))).reindex(
    ["no gap", "0-10%", "10-25%", "over 25%", "fully amortizes"])
by_type = k.groupby("ptype").agg(loans=("loan_id", "size"), with_gap=("gap", lambda s: int((s > 0).sum())),
                                 gap_bn=("gap", lambda s: round(s.clip(lower=0).sum() / 1e9, 1))).sort_values("gap_bn", ascending=False)
by_bind = g.binding.value_counts()
soon = g[g.test_date <= pd.Timestamp("2028-12-31")]
kk = k.reset_index(drop=True)
med = refi.run(kk, pd.read_parquet(ROOT / "data/processed/calibration_latest.parquet"), "2026-12-01", hurdle_basis="median", overrides=refi.basis_overrides(kk, "projected"))
gm = med[med.gap > 0]
share = lambda d: d.gap.clip(lower=0).sum() / d.balloon.sum()
by_coupon = k.groupby(pd.cut(k.rate * 100, [0, 3, 4, 5, 6, 7, 100], labels=["<3%", "3-4%", "4-5%", "5-6%", "6-7%", "7%+"], right=False),
                      observed=True).apply(share).map("{:.1%}".format).rename("gap / balloon")
by_vintage = k.groupby(k.orig_date.dt.year.astype("Int64")).apply(share).map("{:.1%}".format).rename("gap / balloon")
md = ["# Base case summary (forward curve, like-for-like refinance, calibrated hurdles, Projected NOI basis), data as of 2026-12-01", "",
      ("Projected NOI basis (default): today's NOI grown to the test date at historical same-store growth by type and metro. "
      f"Flat (stress) basis, today's NOI held flat: {len(gf):,} loans with a gap ({len(gf) / len(flat):.0%}), total gap ${gf.gap.sum() / 1e9:,.1f}bn on ${gf.balloon.sum() / 1e9:,.1f}bn of balloons."), "",
      f"- Ranked loans: {len(k):,}; whole-loan balance ${k.whole_bal.sum() / 1e9:,.1f}bn.",
      f"- Loans with a refi gap: {len(g):,} ({len(g) / len(k):.0%}); total gap ${g.gap.sum() / 1e9:,.1f}bn on ${g.balloon.sum() / 1e9:,.1f}bn of balloons.",
      f"- Gap loans with a test date by 2028-12-31: {len(soon):,}, total gap ${soon.gap.sum() / 1e9:,.1f}bn.",
      "- Binding test on gap loans: " + ", ".join(f"{b} {n:,}" for b, n in by_bind.items()) + ".",
      f"- Median gap among gap loans: {g.gap_pct.median():.1%} of the balloon.",
      f"- With median hurdles instead (toggle 'Typical lender'): {len(gm):,} loans with a gap ({len(gm) / len(k):.0%}), total gap ${gm.gap.sum() / 1e9:,.1f}bn.",
      f"- Separate buckets: {int((r.bucket == 'distressed').sum()):,} already distressed, {int((r.bucket == 'insufficient data').sum()):,} insufficient data.", "",
      "## By band", "", by_band.to_markdown(), "", "## By property type", "", by_type.to_markdown(), "",
      "## Total gap / total balloon by current coupon", "", by_coupon.to_markdown(), "",
      "## Total gap / total balloon by origination year", "", by_vintage.to_markdown(), ""]
(ROOT / "outputs/qa/base_case.md").write_text("\n".join(md))
print("\n".join(md[:9]))
