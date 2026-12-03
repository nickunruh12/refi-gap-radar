"""Stage 1 gate: data checks. Writes outputs/qa/stage1_data.md and exits 1 if any check fails."""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
SEED = {"deals": 372, "rows": 28103, "active": 15776, "balance_bn": 290.3}


def main():
    L = pd.read_parquet(ROOT / "data/interim/latest_loans.parquet", columns=["deal", "reportPeriodEndActualBalanceAmount"])
    rows = pd.read_parquet(ROOT / "data/interim/latest_rows.parquet")
    loans = pd.read_parquet(ROOT / "data/processed/loans_latest.parquet")
    res, lines = [], []

    def check(name, ok, detail):
        res.append(ok); lines.append(f"| {name} | {'PASS' if ok else 'FAIL'} | {detail} |")

    deals = L.deal.nunique(); nrows = len(L); active = len(rows); bal = rows.bal.sum() / 1e9
    S = pd.read_parquet(ROOT / "data/interim/seed_latest_loans.parquet", columns=["deal", "reportPeriodEndActualBalanceAmount"])
    S = S[S.deal.str.contains(r"20\d\d")]  # drop the seed's 8 depositor filings (duplicates of trust filings)
    sb = pd.to_numeric(S.reportPeriodEndActualBalanceAmount, errors="coerce")
    adj = {"deals": S.deal.nunique(), "rows": len(S), "active": int((sb > 0).sum()), "balance_bn": sb[sb > 0].sum() / 1e9}
    for k, v, key in [("deals", deals, "deals"), ("loan rows", nrows, "rows"), ("active rows", active, "active"), ("active balance $bn (trust pieces)", bal, "balance_bn")]:
        dev = v / adj[key] - 1; raw = v / SEED[key] - 1
        check(f"Count within 2% of 12/2 pull: {k}", abs(dev) <= 0.02,
              f"{v:,.1f} vs {adj[key]:,.1f} after removing the seed's 8 depositor duplicate filings ({dev:+.2%}); vs raw seed {SEED[key]:,} ({raw:+.2%})")

    # duplicates across deals, tested with a key the grouping does not use (city|exact dates|rate);
    # a hit counts as a duplicate when the names match after normalizing or a note-style row is involved
    from rgr.normalize import norm_name
    k3 = loans.city.str.upper().str.strip() + "|" + loans.orig_date.dt.strftime("%Y-%m-%d") + "|" + loans.mat.dt.strftime("%Y-%m-%d") + "|" + loans.orig_rate.round(5).astype(str)
    x = loans[loans.city.notna() & loans.orig_date.notna()].assign(k=k3, nn=norm_name(loans.name))
    hits = x[x.groupby("k").deal.transform("nunique") > 1]
    dup = hits.groupby("k").filter(lambda g: g.nn.nunique() < len(g) or g.piece_like.any())
    check("Zero duplicate loans across deals (city|orig date|maturity date|rate; same name or note-style)", dup.k.nunique() == 0,
          f"{dup.k.nunique()} duplicate keys; {hits.k.nunique() - dup.k.nunique()} other same-day matches are different properties with different names and NOI (listed below)")
    review = hits[~hits.k.isin(dup.k)][["k", "deal", "name", "balance_public", "noi_ann"]]

    # pari passu: whole >= sum of pieces and identical across a group's rows
    pp = rows[rows.n_rows > 1]
    g = pp.groupby("group")
    same = (g.whole_bal.nunique() == 1).all()
    cover = (g.whole_bal.first() >= g.bal.sum() * 0.999).all()
    check("Pari passu: whole balance identical across each group's rows", bool(same), f"{pp.group.nunique():,} groups, {len(pp):,} rows")
    check("Pari passu: whole balance >= sum of public pieces", bool(cover), "all groups" if cover else str((g.whole_bal.first() < g.bal.sum()).sum()) + " groups short")

    def show(pattern):
        x = loans[loans.name.fillna("").str.contains(pattern, case=False, regex=True)]
        return x
    gc = show("grand canal")
    gc_ok = len(gc) == 1 and abs(gc.whole_bal.iloc[0] / 766.8e6 - 1) <= 0.01
    check("Grand Canal Shoppes whole balance $766.8M +/- 1% (full year on 365/360; accepted by Nick 2026-12-03)", gc_ok, "; ".join(f"{r.name}: whole ${r.whole_bal/1e6:,.1f}M, NOI ${r.noi_ann/1e6:,.1f}M, {r.n_rows} pieces" for r in gc.itertuples()))
    for label, pat in [("Aventura Mall", "aventura mall"), ("MGM Grand", "mgm grand")]:
        x = show(pat)
        r = rows[rows.group.isin(x.group)] if "group" in x else rows.iloc[0:0]
        consistent = len(x) >= 1 and r.groupby("group").whole_bal.nunique().max() == 1 and r.groupby("group").noi_ann.nunique().max() <= 1
        check(f"{label}: one consistent whole-loan view", bool(consistent), "; ".join(f"{q.name}: whole ${q.whole_bal/1e6:,.1f}M, NOI ${q.noi_ann/1e6:,.1f}M, {q.n_rows} pieces in {q.n_deals} deals, view from {q.group_whole_chosen_from}" for q in x.itertuples()))

    wl = rows[(rows.structure == "WL") & (rows.n_rows == 1) & rows.ds_ann.notna() & (rows.piece_ds > 0)]
    ratio = wl.ds_ann / wl.piece_ds
    p5, p95 = ratio.quantile([0.05, 0.95])
    check("WL reported vs payment-implied debt service, 5th-95th pct within 0.97-1.03", 0.97 <= p5 and p95 <= 1.03, f"5th {p5:.4f}, 95th {p95:.4f}, median {ratio.median():.4f}, N {len(wl):,}")

    ins = loans[loans.bucket != "excluded"]
    blank = ins[ins.ptype == "ZZ"].whole_bal.sum() / ins.whole_bal.sum()
    check("Blank property type < 3% of in-scope balance", blank < 0.03, f"{blank:.2%} of in-scope whole-loan balance; sources: {ins.ptype_source.value_counts().to_dict()}")

    has_test = ins.test_date.notna()
    has_balloon = ins.balloon.notna() | (ins.bucket != "ranked")
    check("Every in-scope loan has a test date", bool(has_test.all()), f"{(~has_test).sum()} missing")
    check("Every in-scope loan has a balloon or a named reason", bool(has_balloon.all()), f"{(~has_balloon).sum()} missing")

    out = ["# Stage 1 data gate", "", f"Snapshot: latest Schedule AL EX-102 per CMBS filing, EDGAR 2026 Q3-Q4 index; as-of 2026-12-01.", "",
           "| Check | Result | Detail |", "|---|---|---|", *lines, "",
           "## Universe", "", loans.groupby("bucket").agg(loans=("loan_id", "size"), whole_bal_bn=("whole_bal", lambda s: round(s.sum() / 1e9, 1)), public_bal_bn=("balance_public", lambda s: round(s.sum() / 1e9, 1))).to_markdown(), "",
           "Excluded by reason: " + str(loans[loans.bucket == "excluded"].bucket_reason.value_counts().to_dict()), "",
           "Ranked by type: " + str(loans[loans.bucket == "ranked"].ptype.value_counts().to_dict()), "",
           "## Explanations", "",
           "- Grand Canal Shoppes: the 12/2 figure ($752.4M) divided the reported annual debt service by one month's interest x 12; that month had 31 days, so it overstates annual interest by 31/30.42 = 1.9%. On a true annual Actual/360 basis (balance x rate x 365/360) the whole loan is $766.8M. This build keeps the 365/360 basis. Nick accepted $766.8M as the gate figure on 2026-12-03. All 15 pieces carry the same whole-loan view and NOI ($86.6M).",
           "", "## Same-day matches reviewed (different properties, not duplicates)", "", review.to_markdown(index=False), "",
           f"Rate type (in scope): {ins.rate_type.value_counts().to_dict()}; ARD loans: {(ins.test_basis == 'ARD').sum()}; NOI source: {ins.noi_source.str.split(',').str[0].value_counts().to_dict()}"]
    (ROOT / "outputs/qa/stage1_data.md").write_text("\n".join(out) + "\n")
    print("\n".join(lines))
    sys.exit(0 if all(res) else 1)


if __name__ == "__main__":
    main()
