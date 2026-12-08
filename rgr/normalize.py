"""Turn parsed Schedule AL rows into one clean row per loan.

Steps (each labeled in the output so the app can show where a number came from):
1. Field mapping and types.
2. Annualize partial-year financials; snap to 1 when the reported debt service already looks annual.
3. Pari passu: whole-loan balance = piece original x (NCF / DSCR at securitization) / piece payment at origination, scaled by
   paydown (else the recent debt-service view), capped at 80% of securitization value; one view per group.
4. Collapse each pari passu group to one row listing its deals and pieces.
5. Test date (ARD, else maturity or later post-modification maturity), balloon at test date.
6. Scope: exclusions (full defeasance, SE, CH) and buckets (distressed, insufficient data, ranked).
"""
import numpy as np
import pandas as pd

from rgr import engine

PIECE_CODES = {"PP", "A1", "A2", "A3", "B1", "B2", "C1", "C2"}
TYPE_NAMES = {"MF": "Multifamily", "RT": "Retail", "OF": "Office", "LO": "Lodging", "MU": "Mixed use", "IN": "Industrial",
              "WH": "Warehouse", "SS": "Self storage", "MH": "Manufactured housing", "HC": "Healthcare", "CH": "Co-op",
              "SE": "Securities (defeased)", "OT": "Other", "ZZ": "Missing", "UN": "Missing"}
LONG_LEASE_TYPES = {"OF", "RT", "IN", "WH", "MU", "HC"}
DISTRESS_STATUS = {"1", "2", "3", "4", "5", "6"}


def num(s):
    return pd.to_numeric(s, errors="coerce")


def dt(s):
    return pd.to_datetime(s, errors="coerce")


def months_between(a, b):
    """Whole calendar months from a to b (vectorized)."""
    return (b.dt.year - a.dt.year) * 12 + (b.dt.month - a.dt.month)


# Filers write 0 where a figure is not reported (seen: Energy Centre, Benchmark 2026-V21, NOI / NCF / DSCR /
# occupancy all 0.00). Exactly 0 is read as missing; negative NOI / NCF is real and kept.
ZERO_IS_MISSING = ["sum_mostRecentNetOperatingIncomeAmount", "sum_mostRecentNetCashFlowAmount", "sum_mostRecentRevenueAmount",
                   "sum_netOperatingIncomeSecuritizationAmount", "sum_netCashFlowFlowSecuritizationAmount",
                   "sum_revenueSecuritizationAmount", "sum_valuationSecuritizationAmount", "sum_mostRecentValuationAmount",
                   "p_debtServiceCoverageNetOperatingIncomeSecuritizationPercentage",
                   "p_debtServiceCoverageNetCashFlowSecuritizationPercentage",
                   "p_mostRecentDebtServiceCoverageNetOperatingIncomePercentage",
                   "p_mostRecentDebtServiceCoverageNetCashFlowpercentage", "p_mostRecentPhysicalOccupancyPercentage",
                   "sum_netRentableSquareFeetNumber", "sum_unitsBedsRoomsNumber"]


def zero_is_missing(L, cols=ZERO_IS_MISSING):
    L = L.copy()
    for c in cols:
        if c in L:
            v = num(L[c])
            L[c] = v.where(v != 0)
    return L


def original_rate(L):
    """Original coupon (fix 40h). BBCMS 2025-5C37 and 2026-5C40 file it 100x too small (0.000494 for 4.9355%). Under 0.5%
    it is read as a percent; where that matches the current coupon within 1 bp, the current coupon is used (the filed
    value is also rounded), so the pari passu keys still match the sibling pieces."""
    orig = num(L.originalInterestRatePercentage)
    cur = num(L.reportPeriodInterestRatePercentage)
    small = (orig > 0) & (orig < 0.005)
    fixed = (orig * 100).where((orig * 100 - cur).abs() >= 1e-4, cur)
    src = np.where(small, "estimated: filed original rate is 100x too small; read as a percent", "reported")
    return orig.where(~small, fixed), src


def original_amount(L):
    """Original loan amount (fix 40g). Some filers (BBCMS 2021-C12, Benchmark 2022-B35, BMO 2023-5C1) file one property's
    allocated amount as originalLoanAmount, below today's balance; there the balance at securitization is used."""
    orig = num(L.originalLoanAmount)
    bal = num(L.reportPeriodEndActualBalanceAmount)
    sec = num(L.scheduledPrincipalBalanceSecuritizationAmount)
    bad = (orig.fillna(0) < bal * 0.99) & (sec >= bal * 0.99)
    src = np.where(bad, "estimated: balance at securitization (filed original amount is below today's balance, "
                        "likely one property's allocated amount)", "reported")
    return orig.where(~bad, sec), src


def map_fields(L):
    L = zero_is_missing(L)
    d = pd.DataFrame(index=L.index)
    d["deal"] = L.deal; d["cik"] = L.cik; d["accession"] = L.accession; d["filing_date"] = L.filing_date
    d["asset"] = L.assetNumber.astype(str)
    d["structure"] = L.loanStructureCode.fillna("WL")
    d["name"] = L.p_propertyName.where(~L.p_propertyName.fillna("").str.upper().isin(["NA", "N/A", ""])); d["address"] = L.p_propertyAddress; d["city"] = L.p_propertyCity
    d["state"] = L.p_propertyState; d["zip"] = L.p_propertyZip.astype("string").str.extract(r"^(\d{5})")[0]
    d["county"] = L.p_propertyCounty
    d["ptype_raw"] = L.p_propertyTypeCode.replace({"98": "OT"})
    d["nprops"] = num(L.NumberProperties).fillna(L.n_props_listed).clip(lower=1)
    d["report_end"] = dt(L.reportingPeriodEndDate)
    d["orig_date"] = dt(L.originationDate); d["first_pay"] = dt(L.firstLoanPaymentDueDate)
    d["mat"] = dt(L.maturityDate); d["mat_mod"] = dt(L.postModificationMaturityDate); d["ard"] = dt(L.hyperAmortizingDate)
    d["orig_amt"], d["orig_amt_source"] = original_amount(L)
    d["orig_term"] = num(L.originalTermLoanNumber)
    d["io_term"] = num(L.originalInterestOnlyTermNumber).fillna(0); d["amort_term"] = num(L.originalAmortizationTermNumber)
    d["orig_rate"], d["orig_rate_source"] = original_rate(L)
    d["rate"] = num(L.reportPeriodInterestRatePercentage).where(lambda x: x > 0, d.orig_rate)
    margin = num(L.armMarginNumber); index_rate = num(L.armIndexRatePercentage)
    floating = (L.originalInterestRateTypeCode.isin(["2", "3"]) | (margin > 0) | (index_rate > 0)
                | L.rateResetFrequencyCode.notna() | L.nextInterestRateChangeAdjustmentDate.notna())
    d["rate_type"] = np.where(floating, "floating", "fixed")
    d["arm_margin"] = margin.where(margin > 0)
    d["act360"] = L.interestAccrualMethodCode.fillna("3").eq("3")
    d["bal"] = num(L.reportPeriodEndActualBalanceAmount)
    d["status"] = L.paymentStatusLoanCode.fillna("0")
    d["status_blank"] = L.paymentStatusLoanCode.isna()
    d["ss_transfer"] = dt(L.mostRecentSpecialServicerTransferDate); d["ss_return"] = dt(L.mostRecentMasterServicerReturnDate)
    d["workout"] = L.workoutStrategyCode
    d["modified"] = L.modifiedIndicator.eq("true"); d["mod_date"] = dt(L.lastModificationDate); d["mod_code"] = L.modificationCode
    d["liq_code"] = L.liquidationPrepaymentCode; d["liq_date"] = dt(L.liquidationPrepaymentDate)
    d["defeased"] = L.p_DefeasedStatusCode
    d["val_sec"] = num(L.sum_valuationSecuritizationAmount); d["val_sec_date"] = dt(L.p_valuationSecuritizationDate)
    d["val_recent"] = num(L.sum_mostRecentValuationAmount); d["val_recent_date"] = dt(L.p_mostRecentValuationDate)
    d["noi_sec"] = num(L.sum_netOperatingIncomeSecuritizationAmount); d["ncf_sec"] = num(L.sum_netCashFlowFlowSecuritizationAmount)
    d["rev_sec"] = num(L.sum_revenueSecuritizationAmount)
    d["fin_sec_date"] = dt(L.p_financialsSecuritizationDate)
    d["dscr_sec_noi"] = num(L.p_debtServiceCoverageNetOperatingIncomeSecuritizationPercentage)
    d["dscr_sec_ncf"] = num(L.p_debtServiceCoverageNetCashFlowSecuritizationPercentage)
    d["fin_start"] = dt(L.p_mostRecentFinancialsStartDate); d["fin_end"] = dt(L.p_mostRecentFinancialsEndDate)
    d["noi_raw"] = num(L.sum_mostRecentNetOperatingIncomeAmount); d["ncf_raw"] = num(L.sum_mostRecentNetCashFlowAmount)
    d["rev_raw"] = num(L.sum_mostRecentRevenueAmount); d["opex_raw"] = num(L.sum_operatingExpensesAmount)
    d["ds_raw"] = num(L.sum_mostRecentDebtServiceAmount).where(lambda x: x > 0)  # 0 = not reported
    d["dscr_recent_noi"] = num(L.p_mostRecentDebtServiceCoverageNetOperatingIncomePercentage)
    d["dscr_recent_ncf"] = num(L.p_mostRecentDebtServiceCoverageNetCashFlowpercentage)
    d["occ"] = num(L.p_mostRecentPhysicalOccupancyPercentage)
    d["nra"] = num(L.sum_netRentableSquareFeetNumber); d["units"] = num(L.sum_unitsBedsRoomsNumber)
    d["year_built"] = num(L.p_yearBuiltNumber)
    d["pi_monthly"] = num(L.totalScheduledPrincipalInterestDueAmount)
    for i, (tn, key) in enumerate([("largestTenant", "Largest"), ("secondLargestTenant", "SecondLargest"), ("thirdLargestTenant", "ThirdLargest")], 1):
        d[f"ten{i}"] = L[f"p_{tn}"]
        d[f"ten{i}_exp"] = dt(L[f"p_leaseExpiration{key}TenantDate"])
        d[f"ten{i}_sf"] = num(L[f"p_squareFeet{key}TenantNumber"])
    return d


def backfill_orig_date(d, prior=None):
    """Fill a blank originationDate (fix 38; BMO 2022-C1, BBCMS 2021-C10 and BMO 2023-5C1 never report it), in order:
    1. another piece of the same loan: same normalized name | maturity month | original rate, or a companion note in the
       same deal (asset 8A joins asset 8);
    2. another filing for the same loan (the prior one when run on today's data): `prior` maps (cik, asset number) -> origination date from other filings;
    3. maturity minus the original term in months.
    Runs before payment terms and the pari passu keys, so the filled date feeds both. Adds `orig_date_source`."""
    d = d.copy()
    d["orig_date_source"] = np.where(d.orig_date.notna(), "reported", "")
    sib_keys = [norm_name(d.name).where(lambda s: s.str.len() >= 4) + "|" + d.mat.dt.strftime("%Y-%m") + "|" + d.orig_rate.round(5).astype(str),
                d.deal + "|" + d.asset.str.extract(r"^(\d+)")[0]]
    for key in sib_keys:
        hit = d.orig_date.groupby(key).transform("first")
        fill = d.orig_date.isna() & hit.notna()
        d.loc[fill, "orig_date"] = hit[fill]; d.loc[fill, "orig_date_source"] = "estimated: from another piece of the same loan"
    if prior is not None and len(prior):
        hit = pd.Series(pd.MultiIndex.from_arrays([d.cik, d.asset]).map(prior), index=d.index)
        fill = d.orig_date.isna() & hit.notna()
        d.loc[fill, "orig_date"] = hit[fill]; d.loc[fill, "orig_date_source"] = "estimated: from another filing for the same loan (same filer, asset number)"
    fill = d.orig_date.isna() & d.mat.notna() & (d.orig_term > 0)
    d.loc[fill, "orig_date"] = [m - pd.DateOffset(months=int(t)) for m, t in zip(d.mat[fill], d.orig_term[fill])]
    d.loc[fill, "orig_date_source"] = "estimated: maturity minus original term"
    # A loan is made before its first payment. Where the filed maturity contradicts the first payment date (SSA Austin:
    # first payment 2021-08, maturity 2034-06 on a 120-month term), use first payment minus one month instead.
    late = d.orig_date_source.str.startswith("estimated") & (d.orig_date >= d.first_pay)
    d.loc[late, "orig_date"] = d.first_pay[late] - pd.DateOffset(months=1)
    d.loc[late, "orig_date_source"] = "estimated: first payment date minus one month (filed maturity minus term falls after it)"
    d["orig_date_source"] = d.orig_date_source.replace("", "not found")
    return d


def log_gap(x):
    return np.log(x).abs()


def annualize(d):
    """Annualize partial-year financials by period months (2.5-24). Some filers report annual figures with partial
    dates, so each part can snap to a factor of 1 (outputs/qa/annualization_audit.md):
    - debt service snaps when it reconciles better to the actual payment x 12;
    - income (NOI, NCF, revenue) snaps only when debt service snaps AND reported income read as annual is closer to
      the securitization figure than the annualized reading (revenue when both revenues are reported, else NOI).
      With no securitization income to compare, income is annualized by period."""
    mo = ((d.fin_end - d.fin_start).dt.days + 1) / 30.4375
    date_fac = (12 / mo).where((mo >= 2.5) & (mo <= 24), 1.0)
    d["fin_months"] = mo.round(1)
    piece_ds = d.piece_ds
    r_date = d.ds_raw * date_fac / piece_ds
    r_one = d.ds_raw / piece_ds
    is_piece = d.structure.isin(PIECE_CODES)
    use_one = (~is_piece & ((r_one - 1).abs() < (r_date - 1).abs())) | (is_piece & (r_date < 0.98) & (r_one >= 0.98))
    ds_one = use_one & d.ds_raw.notna()
    rev_ok = (d.rev_raw > 0) & (d.rev_sec > 0)
    inc = d.rev_raw.where(rev_ok, d.noi_raw).where(lambda x: x > 0)
    inc_sec = d.rev_sec.where(rev_ok, d.noi_sec).where(lambda x: x > 0)
    inc_one = log_gap(inc / inc_sec) < log_gap(inc * date_fac / inc_sec)   # False when either side is missing
    snap = ds_one & inc_one
    d["ann_factor"] = np.where(snap, 1.0, date_fac)
    d["ds_factor"] = np.where(ds_one, 1.0, date_fac)
    d["ann_method"] = np.select(
        [d.ds_raw.isna(), snap, ds_one],
        ["annualized by financials period (no debt service to reconcile)",
         "reported period already annual (debt service and income both reconcile)",
         "income annualized by financials period; debt service reported annual (reconciled to payment)"],
        "annualized by financials period")
    for c in ["noi", "ncf", "rev"]:
        d[f"{c}_ann"] = d[f"{c}_raw"] * d.ann_factor
    d["ds_ann"] = d.ds_raw * d.ds_factor
    return d


def payment_terms(d):
    """Debt service the loan actually pays now (piece basis), remaining IO and amortization months."""
    paid = months_between(d.first_pay.fillna(d.orig_date + pd.DateOffset(months=1)), d.report_end) + 1
    d["payments_made"] = paid.clip(lower=0)
    d["io_full"] = (d.io_term >= d.orig_term - 1) | (d.amort_term.fillna(0) <= 0) & (d.io_term > 0)
    d["amort_assumed"] = d.amort_term.isna() | (d.amort_term <= 0)
    amort = d.amort_term.where(d.amort_term > 0, 360)
    d["io_left"] = np.where(d.io_full, 10_000, (d.io_term - d.payments_made).clip(lower=0))
    d["amort_left"] = (amort - (d.payments_made - d.io_term).clip(lower=0)).clip(lower=1)
    d["io_now"] = d.io_left > 0
    io_ds = d.bal * engine.io_constant(d.rate.fillna(0).to_numpy(), True) * np.where(d.act360, 1.0, 360 / 365)
    am_ds = np.where(d.pi_monthly > 0, d.pi_monthly * 12, d.bal * engine.amort_constant(d.rate.fillna(0).to_numpy(), d.amort_left.to_numpy()))
    d["piece_ds"] = np.where(d.io_now, io_ds, am_ds)
    d["piece_ds_method"] = np.where(d.io_now, "interest-only: balance x rate x 365/360", np.where(d.pi_monthly > 0, "scheduled P&I x 12", "computed from balance, rate and amortization"))
    return d


def test_dates(d):
    """ARD loans test at the ARD only; others at maturity, or at a later post-modification maturity."""
    mat_eff = d.mat_mod.where(d.mat_mod.notna() & (d.mat_mod > d.mat), d.mat)
    d["test_date"] = d.ard.where(d.ard.notna(), mat_eff)
    d["test_basis"] = np.where(d.ard.notna(), "ARD", np.where(mat_eff > d.mat, "post-modification maturity", "maturity"))
    d["months_to_test"] = months_between(d.report_end, d.test_date)
    return d


def whole_loan_piece_view(d):
    """Per-row implied whole loan: piece balance x (whole debt service / piece debt service)."""
    whole_ds = d.ds_ann.where(d.ds_ann > 0, d.noi_ann / d.dscr_recent_noi.where(d.dscr_recent_noi > 0))
    ratio = whole_ds / d.piece_ds
    noi_ok = d.noi_ann > 0
    sane = ratio.between(0.98, 60) & noi_ok & (d.noi_ann / whole_ds).between(0.3, 10)
    d["implied_whole_ds"] = whole_ds
    d["implied_whole_bal"] = (d.bal * ratio).where(sane)
    # Securitization view (fix 39): the servicer's recent debt service can cover more debt than the pari passu notes
    # (One Manhattan West read $3.0bn against a $1.15bn senior loan). The prospectus DSCR at securitization is on the senior
    # pari passu notes, so whole debt service = NCF / DSCR at securitization, against this piece's payment at origination
    # (full IO: interest-only payment; otherwise the amortizing payment, which is what filers use: median ratio 1.000 on
    # 9,086 single whole loans). Scaled by the piece's paydown since origination: original x ratio x (current / original).
    acc = np.where(d.act360, 1.0, 360 / 365)
    io_ds = d.orig_amt * engine.io_constant(d.orig_rate.fillna(0).to_numpy(), True) * acc
    am_ds = d.orig_amt * engine.amort_constant(d.orig_rate.fillna(0).to_numpy(), d.amort_term.where(d.amort_term > 0, 360).to_numpy())
    d["piece_ds_orig"] = np.where(d.io_full.astype(bool), io_ds, am_ds)
    ratio_sec = (d.ncf_sec / d.dscr_sec_ncf.where(d.dscr_sec_ncf > 0)) / d.piece_ds_orig.where(d.piece_ds_orig > 0)
    d["sec_whole_bal"] = (d.orig_amt * ratio_sec * d.bal / d.orig_amt).where(ratio_sec.between(0.98, 60) & (d.ncf_sec > 0))
    return d


def norm_name(s):
    """MGM Grand / 'The Showboat Hotel' / 'Aventura Mall(2)(33)(36)' -> MGMGRAND / SHOWBOATHOTEL / AVENTURAMALL."""
    s = s.fillna("").str.upper().str.replace(r"\(.*?\)", "", regex=True).str.replace(r"^THE\s+", "", regex=True)
    s = s.str.replace("&", " AND ", regex=False)
    return s.str.replace(r"[^A-Z0-9]", "", regex=True)


def group_keys(d):
    """Pari passu groups via union-find over three keys, so one spelling difference does not split a loan:
    k1 normalized name | maturity month | original rate;
    k2 first 8 letters of the normalized name | exact origination date (catches a deal that misreports rate or maturity);
    k3 city | exact origination date | exact maturity date | rate, when the match spans deals and at least one row is
    note-style (piece code, or asset number like 7-A-1-2). Two whole loans with different names are never joined by k3."""
    nn = norm_name(d.name)
    named = nn.str.len() >= 4
    d["piece_like"] = d.structure.isin(PIECE_CODES) | d.asset.str.match(r"^\d+-?[A-Z]")
    k1 = nn + "|" + d.mat.dt.strftime("%Y-%m").fillna("") + "|" + d.orig_rate.round(5).astype(str)
    k2 = nn.str[:8] + "|" + d.orig_date.dt.strftime("%Y-%m-%d").fillna("")
    k3 = (d.city.fillna("").str.upper().str.strip() + "|" + d.orig_date.dt.strftime("%Y-%m-%d").fillna("") + "|"
          + d.mat.dt.strftime("%Y-%m-%d").fillna("") + "|" + d.orig_rate.round(5).astype(str))
    parent = {i: i for i in d.index}

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i

    def link(keys, eligible, need_piece_across_deals=False):
        for idx in d[eligible].groupby(keys[eligible]).groups.values():
            idx = list(idx)
            if need_piece_across_deals:
                sub = d.loc[idx]
                if sub.deal.nunique() < 2 or not sub.piece_like.any():
                    continue
            for j in idx[1:]:
                parent[find(j)] = find(idx[0])

    link(k1, named)
    link(k2, named & d.orig_date.notna() & d.piece_like)
    link(k3, d.city.notna() & d.orig_date.notna(), need_piece_across_deals=True)
    # fix 40c: a note filed as a whole loan with a plain asset number (BANK5 2023-5YR1 #5, Orlando Office Portfolio) never
    # meets k2. Full name | origination date, plus the same maturity or the same coupon, across deals with a note-style row.
    # Not name + coupon + maturity together: Orlando's notes carry different coupons (7.000% and 6.809%), and 636 11th
    # Avenue, Centre 425 Bellevue and 55 Prospect Street file different maturities for the same note.
    k_orig = nn + "|" + d.orig_date.dt.strftime("%Y-%m-%d").fillna("")
    ok = named & d.orig_date.notna() & ~nn.eq("DEFEASED")
    link(k_orig + "|" + d.mat.dt.strftime("%Y-%m-%d").fillna(""), ok, need_piece_across_deals=True)
    link(k_orig + "|" + d.orig_rate.round(5).astype(str), ok & d.orig_rate.notna(), need_piece_across_deals=True)
    # companion notes inside one deal: asset 8B / 8A-1 joins asset 8
    k4 = d.deal + "|" + d.asset.str.extract(r"^(\d+)")[0]
    link(k4, d.asset.str.match(r"^\d+([A-Z].*)?$") & d.asset.str.extract(r"^(\d+)")[0].notna())
    d["group"] = [find(i) for i in d.index]
    return d


def reconcile_groups(d):
    """One whole-loan view per pari passu group.
    Balance (fix 39): the smallest securitization view (NCF / DSCR at securitization over the piece's payment at origination,
    scaled by paydown) that covers the sum of the public pieces; else, when securitization NCF or DSCR is missing or implausible,
    the public pieces (fix 40a), and `whole_size_unknown` when the recent debt service implies a loan over 2% larger. Never below the public pieces;
    capped at 80% of the securitization value. Senior pari passu notes only: B-notes and mezzanine are not in public data.
    Financials: NOI / NCF / debt service go to every piece from the row with sane recent NOI and debt service, as before."""
    g = d.groupby("group")
    d["public_piece_sum"] = g.bal.transform("sum")
    d["n_rows"] = g.bal.transform("size")
    d["n_deals"] = g.deal.transform("nunique")
    multi = (d.n_rows > 1) | d.structure.isin(PIECE_CODES)
    # ties (pieces of one loan often give the same view) go to the largest piece, so the choice never depends on row order
    smallest = lambda col: (d[multi & d[col].notna() & (d[col] >= d.public_piece_sum * 0.98)]
                            .sort_values([col, "bal"], ascending=[True, False], kind="stable").groupby("group").head(1).set_index("group"))
    best, sec = smallest("implied_whole_bal"), smallest("sec_whole_bal")
    d["whole_bal"] = d.bal
    d["whole_bal_method"] = "trust balance (whole loan)"
    has = multi & d.group.isin(best.index)
    chosen = d.loc[has, "group"]
    for c in ["noi_ann", "ncf_ann", "rev_ann", "ds_ann", "fin_end", "fin_months", "ann_method", "ann_factor", "ds_factor", "dscr_recent_noi", "dscr_recent_ncf"]:
        d.loc[has, c] = chosen.map(best[c]).values
    s_has = multi & d.group.isin(sec.index)
    # fix 40a: no scale-up without securitization data. The recent debt service can cover notes outside the public deals
    # (Rogers Embassy Suites: a $50M piece read as $1.1bn), so the balance stays at the public pieces. Where that debt
    # service points to a loan over 2% larger, the size is unknown and scope() keeps the loan out of the ranking.
    fb = has & ~s_has
    d.loc[fb, "whole_bal"] = d.loc[fb, "public_piece_sum"]
    d.loc[fb, "whole_bal_method"] = ("pari passu: sum of public pieces (no securitization NCF / DSCR; the servicer's debt service "
                                     "does not point to a larger loan)")
    d["whole_size_unknown"] = fb & (chosen.map(best.implied_whole_bal).reindex(d.index) > d.public_piece_sum * 1.02)
    d.loc[d.whole_size_unknown, "whole_bal_method"] = ("pari passu: whole loan size not in public data (no securitization NCF / DSCR); "
                                                       "public pieces only; the servicer's debt service implies notes outside the public deals "
                                                        "(about $" + (chosen.map(best.implied_whole_bal) / 1e6).round(0).astype(int).astype(str) + "M in all)")
    d.loc[has, "implied_whole_ds"] = chosen.map(best.implied_whole_ds).values  # fix 40i: hidden stress keeps the servicer's debt service
    s_g = d.loc[s_has, "group"]
    d.loc[s_has, "whole_bal"] = s_g.map(sec.sec_whole_bal)
    d.loc[s_has, "whole_bal_method"] = ("pari passu: whole loan = piece original x (NCF / DSCR at securitization) / piece payment at "
                                        "origination x paydown since, from " + s_g.map(sec.deal).astype(str) + "; senior pari passu notes")
    nob = multi & ~has & ~s_has
    d.loc[nob, "whole_bal_method"] = "pari passu: no sane debt service in any deal; whole loan = sum of public pieces (lower bound)"
    d.loc[multi, "whole_bal"] = np.maximum(d.loc[multi, "whole_bal"].fillna(0), d.loc[multi, "public_piece_sum"])
    # Full IO: nothing has amortized, so a view less than 2% above the public pieces is rounding or annualization noise,
    # not a hidden note. Use the pieces (Nick 2026-12-06).
    all_io = d.io_full.astype(bool).groupby(d.group).transform("all")  # every piece full IO, so the group moves together
    near = (has | s_has) & all_io & (d.whole_bal > d.public_piece_sum) & (d.whole_bal < d.public_piece_sum * 1.02)
    d.loc[near, "whole_bal"] = d.loc[near, "public_piece_sum"]
    d.loc[near, "whole_bal_method"] = ("pari passu, full IO: whole loan = sum of public pieces (the debt-service view was "
                                       "under 2% higher: rounding or annualizing a partial-year period)")
    # Cap at 80% of the securitization value (fix 39), never below the public pieces
    cap = 0.8 * d.val_sec.where(d.val_sec > 0).groupby(d.group).transform("median")
    capped = multi & cap.notna() & (d.whole_bal > cap) & (cap > d.public_piece_sum)
    capped_floor = multi & cap.notna() & (d.whole_bal > d.public_piece_sum) & (cap <= d.public_piece_sum)
    d.loc[capped, "whole_bal"] = cap[capped]
    d.loc[capped_floor, "whole_bal"] = d.loc[capped_floor, "public_piece_sum"]
    d.loc[capped | capped_floor, "whole_bal_method"] = d.loc[capped | capped_floor, "whole_bal_method"] + "; capped at 80% of securitization value (not below the public pieces)"
    d["group_whole_chosen_from"] = d.group.map(sec.deal).where(s_has, d.group.map(best.deal)) if len(best) or len(sec) else None
    return d


IDENTITY_COLS = ["name", "address", "city", "state", "zip", "county", "year_built"]


def is_defeased_name(d):
    """Servicers rename fully defeased collateral 'Defeased' (Treasury collateral pays the loan; nothing to refinance)."""
    up = lambda c: d[c].fillna("").astype(str).str.strip().str.upper()
    return up("name").eq("DEFEASED") | up("address").eq("DEFEASED")


COOP_NAME = r"\bCO-?OP\b|\bCOOPERATIVE\b|\bOWNERS,?\s+CORP|\bTENANTS,?\s+CORP"


def is_coop_name(d):
    """Co-ops filed as MF instead of CH (fix 34a): name says co-op, cooperative, owners corp or tenants corp. A co-op
    loan is a blanket mortgage on a corporation of owners, not an income property; excluded like code CH."""
    return d["name"].fillna("").astype(str).str.upper().str.contains(COOP_NAME, regex=True)


def collapse(d):
    """One row per loan. Keep the piece with the largest balance as the representative row; list all deals and pieces."""
    pieces = (d.deal + " #" + d.asset + " (" + d.structure + ", $" + (d.bal / 1e6).round(1).astype(str) + "M)")
    d["pieces"] = pieces.groupby(d.group).transform(lambda s: "; ".join(s))
    d["deals"] = d.deal.groupby(d.group).transform(lambda s: "; ".join(sorted(set(s))))
    d["pieces_orig"] = (d.orig_amt / 1e6).round(3).astype(str).groupby(d.group).transform(lambda s: "; ".join(s))  # same order as pieces
    d["whole_orig_amt"] = d.orig_amt.groupby(d.group).transform("sum", min_count=1)  # public pieces only
    d["orig_amt_est"] = d.orig_amt_source.str.startswith("estimated").groupby(d.group).transform("any")  # any piece corrected (fix 40g)
    rep = d.assign(_has_noi=d.noi_ann.notna() | d.noi_sec.notna()).sort_values(["_has_noi", "bal"], ascending=False)
    rep = rep.drop_duplicates("group").drop(columns="_has_noi").copy()
    rep["balance_public"] = rep.public_piece_sum
    # A companion note (asset 1A, 4A) can be the largest piece but carry no property fields; take them from a sibling piece
    rep["nprops"] = rep.group.map(d.groupby("group").nprops.max())
    rep["state"] = rep.state.mask(rep.state.eq("NA"))  # filers write "NA" (not available) on companion notes
    src = d[~is_defeased_name(d)].assign(state=d.state.mask(d.state.eq("NA")))
    for c in IDENTITY_COLS:
        rep[c] = rep[c].fillna(rep.group.map(src.dropna(subset=[c]).drop_duplicates("group").set_index("group")[c]))
    return rep


def balloon(d):
    """Balloon at the test date: ratio from the piece's own terms, applied to the whole loan."""
    ratio = engine.balloon_at_test(1.0, d.rate.fillna(0).to_numpy(), d.io_left.to_numpy(), d.amort_left.to_numpy(),
                                   d.months_to_test.clip(lower=0).to_numpy())
    d["balloon_ratio"] = ratio
    d["balloon"] = d.whole_bal * ratio
    d["balloon_public"] = d.balance_public * ratio
    return d


def scope(d, asof):
    """Exclusions and buckets. Returns the frame with `bucket` and `bucket_reason`."""
    ptype = d.ptype
    excl = np.select([d.defeased.eq("X"), ptype.eq("SE"), ptype.eq("CH"), is_defeased_name(d), is_coop_name(d), d.balloon.fillna(1) < 0.5],
                     ["full defeasance (X)", "defeased Treasury collateral (SE)", "co-op (CH)",
                      "defeased (collateral renamed 'Defeased' by servicer)", "co-op (excluded like code CH)",
                      "fully amortizes by the test date"], "")
    ss_open = d.ss_transfer.notna() & (d.ss_return.isna() | (d.ss_return < d.ss_transfer))
    matured = d.months_to_test < 0
    # fix 40e: test date after the last report but before the data date (Novo Nordisk HQ, 2026-11-05): not a future refi.
    # The filing can't say whether it was repaid, so the reason says the payoff is not yet reported.
    lapsed = ~matured & (d.test_date < pd.Timestamp(asof))
    reasons = []
    for st, ss, mod, mat, lap, basis, t in zip(d.status, ss_open, d.modified, matured, lapsed, d.test_basis, d.test_date):
        r = []
        if st in DISTRESS_STATUS:
            r.append(f"payment status {st}")
        if ss:
            r.append("in special servicing")
        if mod:
            r.append("modified")
        if mat:
            r.append("past the anticipated repayment date, still outstanding" if basis == "ARD" else "matured, still outstanding")
        if lap:
            r.append(f"{'reached the anticipated repayment date' if basis == 'ARD' else 'matured'} {t:%Y-%m-%d}, before the data date; payoff not yet reported")
        reasons.append("; ".join(r))
    distress = pd.Series(reasons, index=d.index)
    no_fin = d.noi_ann.isna() & d.noi_sec.isna()
    unknown = d.get("whole_size_unknown", pd.Series(False, index=d.index)).fillna(False).astype(bool)  # fix 40a
    insufficient = np.where(no_fin, "no NOI reported (recent or at securitization)",
                            "whole loan size not in public data: the servicer's debt service implies notes outside the public deals, "
                            "and the filings lack the securitization NCF / DSCR to size them")
    d["bucket"] = np.select([excl != "", distress != "", no_fin | unknown], ["excluded", "distressed", "insufficient data"], "ranked")
    d["bucket_reason"] = np.where(excl != "", excl, np.where(distress != "", distress, np.where(no_fin | unknown, insufficient, "")))
    d["partial_defeasance"] = d.defeased.eq("F")
    return d
