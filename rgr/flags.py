"""Separate per-loan flags (no combined score). Each flag carries a one-line reason naming its source field.

- Hidden stress: payment current, but NCF / current whole-loan debt service below the cutoff (default 1.0x).
- Refi gap: gap > 0 at the forward base case.
- Stale value: implied current LTV (whole balance / (NOI / calibrated cap)) above 75%, or implied value more than 25%
  below the securitization appraisal.
- NOI at risk: if the largest tenant left (its SF share of NRA applied to gross revenue), DSCR would fall below 1.0x.
- Rollover (context only, not a flag chip: it did not predict outcomes in the backtest): a top-3 tenant's lease
  expires in the 24 months before the test date.
Cutoffs are in CUTOFFS (Nick, 2026-12-03) and can be overridden per call.
Rollover, NOI at risk and the tenant tab apply only to office, retail, industrial, warehouse, mixed use, healthcare.
"""
import numpy as np
import pandas as pd

from rgr.normalize import LONG_LEASE_TYPES

CUTOFFS = {"hidden_stress_dscr": 1.0, "stale_ltv": 0.75, "stale_value_drop": 0.25, "noi_risk_dscr": 1.0}
CUTOFF_LABELS = {"hidden_stress_dscr": "Hidden stress: payment current and DSCR (NCF) below",
                 "stale_ltv": "Stale value: implied current LTV above", "stale_value_drop": "Stale value: or value down from securitization by more than",
                 "noi_risk_dscr": "NOI at risk: DSCR after the largest tenant leaves below"}
FLAG_NAMES = {"f_hidden_stress": "Hidden stress", "f_refi_gap": "Refi gap", "f_stale_value": "Stale value", "f_noi_at_risk": "NOI at risk"}
CONTEXT_NAMES = {"f_rollover": "Rollover (context)"}


def whole_ds_now(loans):
    """Current whole-loan annual debt service: reported (annualized) when present, else the piece's payment scaled up."""
    scaled = loans.piece_ds * loans.whole_bal / loans.bal
    return loans.implied_whole_ds.where(loans.implied_whole_ds > 0, scaled)


def compute(loans, res, cutoffs=None):
    """`loans` and `res` aligned row by row (res from refi.run on the same loans). `cutoffs` overrides CUTOFFS."""
    c = {**CUTOFFS, **{k: v for k, v in (cutoffs or {}).items() if v is not None}}
    loans = loans.reset_index(drop=True); res = res.reset_index(drop=True)
    f = pd.DataFrame({"loan_id": loans.loan_id})
    long_lease = loans.ptype.isin(LONG_LEASE_TYPES)

    # rollover
    lo = loans.test_date - pd.DateOffset(months=24)
    roll = pd.Series(False, index=loans.index); why = pd.Series("", index=loans.index)
    for i in (1, 2, 3):
        e = loans[f"ten{i}_exp"]
        hit = long_lease & e.notna() & (e >= lo) & (e <= loans.test_date)
        txt = (loans[f"ten{i}"].fillna("tenant").astype(str) + " lease expires " + e.dt.strftime("%Y-%m-%d").fillna("")
               + f" (leaseExpiration{['', 'Largest', 'SecondLargest', 'ThirdLargest'][i]}TenantDate)")
        why = why.where(~hit | (why != ""), txt)
        roll |= hit
    f["f_rollover"] = roll; f["why_rollover"] = why.where(roll, "")

    # hidden stress
    ds = whole_ds_now(loans)
    dscr_now = loans.ncf_test / ds
    f["dscr_now"] = dscr_now
    current = loans.status.isin(["0", "A", "B"])
    f["f_hidden_stress"] = current & (dscr_now < c["hidden_stress_dscr"])
    f["why_hidden_stress"] = np.where(f.f_hidden_stress, "Payment current (paymentStatusLoanCode " + loans.status + ") but NCF / debt service = "
                                      + dscr_now.round(2).astype(str) + "x", "")

    # refi gap
    f["f_refi_gap"] = res.gap > 0
    f["why_refi_gap"] = np.where(f.f_refi_gap, "Gap " + (res.gap_pct * 100).round(1).astype(str) + "% of balloon at forward rates; binding test " + res.binding, "")

    # stale value
    v = loans.noi_test / res.cap
    f["value_implied"] = v
    f["value_gap"] = 1 - v / loans.val_sec
    f["ltv_now"] = loans.whole_bal / v
    f["f_stale_value"] = (f.ltv_now > c["stale_ltv"]) | (f.value_gap > c["stale_value_drop"])
    f["why_stale_value"] = np.where(f.f_stale_value, "Implied value (NOI / " + (res.cap * 100).round(2).astype(str) + "% cap): current LTV "
                                    + (f.ltv_now * 100).round(0).astype(str) + "%, value " + (f.value_gap * 100).round(0).astype(str)
                                    + "% below valuationSecuritizationAmount", "")

    # NOI at risk if the largest tenant leaves (SF share applied to gross revenue)
    sf = loans[["ten1_sf", "ten2_sf", "ten3_sf"]].max(axis=1)
    share = (sf / loans.nra).where((loans.nra > 0) & (sf > 0)).clip(upper=1)
    rev = loans.rev_ann.where(loans.rev_ann > 0, loans.rev_sec)
    scale = (loans.noi_test / loans.noi_ann).where(loans.noi_ann > 0, 1.0)  # grow revenue with NOI when NOI was grown
    lost = share * rev * scale
    f["tenant_share"] = share
    f["noi_after_top_tenant"] = loans.noi_test - lost
    f["dscr_after_top_tenant"] = (loans.ncf_test - lost) / ds
    f["dy_after_top_tenant"] = (loans.noi_test - lost) / loans.whole_bal
    f["f_noi_at_risk"] = long_lease & (f.dscr_after_top_tenant < c["noi_risk_dscr"])
    f["why_noi_at_risk"] = np.where(f.f_noi_at_risk, "Largest tenant = " + (share * 100).round(0).astype(str) + "% of NRA (SF share, labeled); DSCR after = "
                                    + f.dscr_after_top_tenant.round(2).astype(str) + "x before downtime, TI and LC", "")
    for k in [*FLAG_NAMES, *CONTEXT_NAMES]:
        f[k] = f[k].fillna(False).astype(bool)
    f["flags"] = f[list(FLAG_NAMES)].apply(lambda r: ", ".join(FLAG_NAMES[k] for k in FLAG_NAMES if r[k]), axis=1)
    return f
