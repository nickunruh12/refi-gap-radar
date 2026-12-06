"""Screen 3: gap heatmap (vintage x coupon band) and maturity wall by quarter, stacked by flag."""
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
import ui

from rgr.filters import PTYPES

ui.header("Market view", "Where the refinance gap sits, by vintage and coupon, and when it comes due.")
noi_basis = ui.noi_basis(st)
r = ui.results(noi_basis=noi_basis)
ranked = r[r.bucket == "ranked"].copy()
types = st.multiselect("Property type", sorted(ranked.ptype.dropna().unique()), format_func=lambda c: f"{c} {PTYPES.get(c, '')}")
if types:
    ranked = ranked[ranked.ptype.isin(types)]

st.subheader("Refi gap by vintage and coupon")
st.caption("Cell = total gap / total balloon for the loans in the cell (loans with no gap count as zero). Hover for loan count.")
edges = [0, 3, 4, 5, 6, 7, 100]
labels = ["<3%", "3-4%", "4-5%", "5-6%", "6-7%", "7%+"]
ranked["coupon_band"] = pd.cut(ranked.rate * 100, edges, labels=labels, right=False)
ranked["vintage"] = ranked.orig_date.dt.year
ranked["gap_pos"] = ranked.gap.clip(lower=0)
h = ranked.groupby(["vintage", "coupon_band"], observed=True).agg(gap=("gap_pos", "sum"), balloon=("balloon", "sum"), n=("loan_id", "size")).reset_index()
h["gap_share"] = np.where(h.balloon > 0, h.gap / h.balloon * 100, np.nan)
grid = h.pivot(index="vintage", columns="coupon_band", values="gap_share").reindex(columns=labels)
counts = h.pivot(index="vintage", columns="coupon_band", values="n").reindex(index=grid.index, columns=labels)
fig = px.imshow(grid.round(1), text_auto=".0f", aspect="auto", color_continuous_scale=["#FFFFFF", "#9DB4CF", "#1F3A5F"],
                labels={"x": "Current coupon", "y": "Origination year", "color": "Gap % of balloon"})
fig.update_traces(customdata=counts.fillna(0).to_numpy()[..., None], hovertemplate="%{y} / %{x}: %{z:.1f}% gap, %{customdata[0]:.0f} loans<extra></extra>")
st.plotly_chart(fig, width="stretch")

st.subheader("Maturity wall by quarter")
order = ["f_refi_gap", "f_hidden_stress", "f_stale_value", "f_noi_at_risk"]
st.caption("Balloon $ by test-date quarter. Each loan counted once, under its first flag in this order: "
           + ", ".join(ui.FLAG_NAMES[k] for k in order) + "; otherwise 'No flag'.")
first = np.select([ranked[k] for k in order], [ui.FLAG_NAMES[k] for k in order], "No flag")
w = ranked.assign(flag=first, quarter=ranked.test_date.dt.to_period("Q").astype(str))
w = w[w.test_date <= pd.Timestamp(ui.ASOF) + pd.DateOffset(years=10)]
wall = w.groupby(["quarter", "flag"]).balloon.sum().div(1e9).reset_index(name="balloon_bn")
fig2 = px.bar(wall, x="quarter", y="balloon_bn", color="flag", labels={"balloon_bn": "Balloon ($bn)", "quarter": "Test-date quarter"},
              category_orders={"flag": [ui.FLAG_NAMES[k] for k in order] + ["No flag"]},
              color_discrete_sequence=["#B23A3A", "#E07B39", "#E3B23C", "#6C8EBF", "#D9DEE5"])
st.plotly_chart(fig2, width="stretch")
ui.footer()
