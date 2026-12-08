"""Screen 3: CMBS market view. Maturity wall by quarter (refi gap vs covered by a new loan, flag chips that filter it) and
the refi gap heatmap by origination year and coupon (fixes 17, 18, 19, 20; Nick 2026-12-07)."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import ui

from rgr import refi, terms
from rgr.filters import PTYPES

r_all = ui.results(noi_basis=ui.current_basis())
ranked_all = r_all[r_all.bucket == "ranked"]
ui.header("CMBS market view", "Where the refinance gap sits and when it comes due. " + terms.scope_line(ranked_all.balloon.sum() / 1e9))
noi_basis = ui.noi_basis(st)
r = ui.results(noi_basis=noi_basis)
ranked = r[r.bucket == "ranked"].copy()
f1, f2 = st.columns(2)
types = f1.multiselect("Property type", sorted(ranked.ptype.dropna().unique()), format_func=lambda c: f"{c} {PTYPES.get(c, '')}")
market = f2.selectbox("Market (metro)", ui.markets(), help=ui.MARKET_HELP)
if types:
    ranked = ranked[ranked.ptype.isin(types)]
if market != ui.ALL_MARKETS:
    ranked = ranked[ranked.cbsa_title == market]
basis_name = refi.NOI_BASES[noi_basis]

# ----- maturity wall -----
st.subheader(f"CMBS maturity wall by quarter ({basis_name} NOI)")
CHIPS = {"Hidden stress": "f_hidden_stress", "Stale value": "f_stale_value", "NOI at risk": "f_noi_at_risk", "Refi gap": "f_refi_gap"}
picked = st.pills("Show only loans with these flags (combine to narrow)", list(CHIPS), selection_mode="multi",
                  format_func=lambda n: f"{n}: {terms.FLAG_SHORT[n]}")
w = ranked[ranked.test_date <= pd.Timestamp(ui.ASOF) + pd.DateOffset(years=10)].copy()
for n in picked or []:
    w = w[w[CHIPS[n]]]
w["quarter"] = w.test_date.dt.to_period("Q")
w["gap_pos"] = w.gap.clip(lower=0).clip(upper=w.balloon)
q = w.groupby("quarter").agg(balloon=("balloon", "sum"), gap=("gap_pos", "sum"), loans=("loan_id", "size"),
                             with_gap=("gap", lambda s: int((s > 0).sum())))
q = q.reindex(pd.period_range(pd.Period(ui.ASOF, "Q"), pd.Period(pd.Timestamp(ui.ASOF) + pd.DateOffset(years=10), "Q")), fill_value=0)
x = q.index.astype(str)
hover = [f"{lbl}: {n:,} loans, {g:,} with a gap" for lbl, n, g in zip(x, q.loans, q.with_gap)]
fig = go.Figure([go.Bar(x=x, y=q.gap / 1e9, name="Refi gap", marker_color="#B23A3A", hovertext=hover, hovertemplate="%{hovertext}<br>Refi gap $%{y:.2f}bn<extra></extra>"),
                 go.Bar(x=x, y=(q.balloon - q.gap) / 1e9, name="Covered by a new loan", marker_color="#C9CED6", hovertext=hover,
                        hovertemplate="%{hovertext}<br>Covered $%{y:.2f}bn<extra></extra>")])
fig.update_layout(barmode="stack", yaxis_title="Balloon due ($bn)", xaxis_title="Test-date quarter", legend_title_text="",
                  xaxis={"tickmode": "array", "tickvals": [v for v in x if v.endswith("Q1")], "ticktext": [v[:4] for v in x if v.endswith("Q1")]})
st.plotly_chart(fig, width="stretch")
st.caption(f"{len(w):,} loans, ${w.balloon.sum() / 1e9:,.1f}bn of balloons due in the next 10 years; ${w.gap_pos.sum() / 1e9:,.1f}bn of it is refi gap. "
           "Each bar = balloons due that quarter: red = refi gap (what a new loan can't cover), gray = covered by a new loan.")
for n in CHIPS:
    st.caption(f"**{n}:** {terms.FLAG_DEFS[n]}")

# ----- heatmap -----
st.subheader(f"CMBS refi gap by vintage and coupon ({basis_name} NOI)")
cut = ranked_all.balloon.quantile(0.99)  # fixed threshold over all ranked loans, so filters don't move it
n_big = int((ranked_all.balloon > cut).sum())
h0 = ranked.copy()  # fix 27a (Nick 2026-12-07): every loan stays in; weight capped at the 99th-percentile balloon
edges, labels = [0, 3, 4, 5, 6, 7, 100], ["<3%", "3-4%", "4-5%", "5-6%", "6-7%", "7%+"]
h0["coupon_band"] = pd.cut(h0.rate * 100, edges, labels=labels, right=False)
h0["vintage"] = h0.orig_date.dt.year
h0["gap_pos"] = h0.gap.clip(lower=0)
w = (cut / h0.balloon).clip(upper=1)  # a $680M loan counts as $340M: balloon and gap scaled by the same factor
h0["bal_w"], h0["gap_w"] = h0.balloon * w, h0.gap_pos * w
h = h0.groupby(["coupon_band", "vintage"], observed=True).agg(gap=("gap_pos", "sum"), balloon=("balloon", "sum"), gap_w=("gap_w", "sum"),
                                                               bal_w=("bal_w", "sum"), n=("loan_id", "size")).reset_index()
years = list(range(int(h0.vintage.min()), int(h0.vintage.max()) + 1)) if len(h0) else []
piv = lambda col: h.pivot(index="coupon_band", columns="vintage", values=col).reindex(index=labels, columns=years)
n, gap, bal = piv("n").fillna(0), piv("gap"), piv("balloon")
share = (piv("gap_w") / piv("bal_w") * 100).where(n >= 5)
text = np.where(n >= 10, share.round(0).astype("Int64").astype(str) + "%", np.where(n >= 5, share.round(0).astype("Int64").astype(str) + "% n<10", ""))
custom = np.dstack([n.to_numpy(), gap.fillna(0).to_numpy() / 1e6, bal.fillna(0).to_numpy() / 1e6])
HOVER = ("Originated %{x}, coupon %{y}<br>%{customdata[0]:.0f} loans<br>Refi gap $%{customdata[1]:,.1f}M"
         "<br>Balloon $%{customdata[2]:,.1f}M<extra></extra>")
xs = [str(y) for y in years]
thin = share.where(n < 10)  # fix 33d: 5-9 loans drawn in neutral gray, number kept, so color only marks reliable boxes
fig2 = go.Figure([go.Heatmap(z=share.where(n >= 10).to_numpy(), x=xs, y=labels, text=text, texttemplate="%{text}", textfont={"size": 15}, customdata=custom,
                             colorscale=[[0, "#FFFFFF"], [0.5, "#9DB4CF"], [1, "#1F3A5F"]], colorbar={"title": "Gap % of balloon"},
                             hovertemplate=HOVER, hoverongaps=False),
                  go.Heatmap(z=thin.notna().astype(float).where(thin.notna()).to_numpy(), x=xs, y=labels, text=text, texttemplate="%{text}", textfont={"size": 15},
                             customdata=custom, colorscale=[[0, "#E3E6EA"], [1, "#E3E6EA"]], showscale=False, hovertemplate=HOVER,
                             hoverongaps=False)])
fig2.update_layout(height=480, font={"size": 14}, xaxis={"title": "Origination year", "tickmode": "array", "tickvals": [str(y) for y in years]}, yaxis_title="Current coupon")
st.plotly_chart(fig2, width="stretch")
st.caption("Each box = combined refi gap / combined balloon for all loans with that origination year and coupon. Loans with no gap count as zero. "
           "Boxes with fewer than 5 loans are blank; boxes with 5-9 loans are gray and marked n<10 (too few loans to read).")
st.caption(f"Every loan included. Loans over {ui.m(cut, 0)} ({n_big} loans) count as {ui.m(cut, 0)} here so one loan can't set a box's color. "
           "Hover shows the true dollars and loan count.")
ui.footer()
