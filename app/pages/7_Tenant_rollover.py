"""Screen 7: top tenants whose leases expire 12-36 months from the snapshot, with their loan's test date and gap."""
import pandas as pd
import streamlit as st
import ui

from rgr.filters import PTYPES
from rgr.normalize import LONG_LEASE_TYPES

ui.header("Tenant rollover", "Top-3 tenants (as reported in Schedule AL) whose leases expire 12 to 36 months after the snapshot.")
noi_basis = ui.current_basis()
r = ui.results(noi_basis=noi_basis)
st.caption(ui.basis_caption(noi_basis))
r = r[r.bucket.isin(["ranked", "distressed"]) & r.ptype.isin(LONG_LEASE_TYPES)]
lo, hi = pd.Timestamp(ui.ASOF) + pd.DateOffset(months=12), pd.Timestamp(ui.ASOF) + pd.DateOffset(months=36)
rows = []
for i in (1, 2, 3):
    t = r[r[f"ten{i}_exp"].between(lo, hi)]
    rows.append(pd.DataFrame({"Tenant": t[f"ten{i}"], "Rank in property": i, "Lease expires": t[f"ten{i}_exp"].dt.strftime("%Y-%m-%d"),
                              "Tenant SF": t[f"ten{i}_sf"], "Share of NRA": (t[f"ten{i}_sf"] / t.nra * 100).round(1),
                              "Property": t["name"], "City": t.city, "State": t.state, "Type": t.ptype,
                              "Loan test date": t.test_date.dt.strftime("%Y-%m-%d"), "Gap % of balloon": (t.gap_pct * 100).round(1),
                              "Bucket": t.bucket, "Loan ID": t.loan_id}))
ten = pd.concat(rows, ignore_index=True)
c1, c2, c3 = st.columns(3)
types = c1.multiselect("Property type", sorted(ten.Type.dropna().unique()), format_func=lambda c: f"{c} {PTYPES.get(c, '')}")
states = c2.multiselect("State", sorted(ten.State.dropna().unique()))
name = c3.text_input("Tenant name contains")
if types:
    ten = ten[ten.Type.isin(types)]
if states:
    ten = ten[ten.State.isin(states)]
if name:
    ten = ten[ten.Tenant.fillna("").str.contains(name, case=False, regex=False)]
st.metric("Tenant leases expiring in the window", f"{len(ten):,}")
bt = ui.backtest()
obs = bt[bt.outcome != "unobserved"]
seen = {"all observed loans": obs, "loans whose test date passed": obs[obs.tested]}
st.caption("Rollover is context, not predictive in backtest. Dec 2023 loans with a top-3 tenant expiring in the 24 months before "
           "their test date went bad at " + "; ".join(f"{d[d.f_rollover].bad.mean():.1%} vs {d[~d.f_rollover].bad.mean():.1%} without it ({k})" for k, d in seen.items())
           + " (outcomes through Nov 2026; outputs/qa/backtest.md).")
ui.dataframe(ten.sort_values("Lease expires"), hide_index=True, width="stretch", height=520)
st.caption("Office, retail, industrial, warehouse, mixed use and healthcare only. Share of NRA uses tenant SF / property NRA (labeled; rent share is not in the filings).")
ui.footer()
