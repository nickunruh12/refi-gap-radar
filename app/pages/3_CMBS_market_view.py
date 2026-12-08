"""Screen 3: CMBS market view. Maturity wall by quarter (refi gap vs covered by a new loan, flag chips that filter it) and
the refi gap heatmap by origination year and coupon (fixes 17, 18, 19, 20; Nick 2026-12-07)."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import ui

from rgr import refi, terms

ui.header("CMBS market view", "Where the refinance gap sits and when it comes due.", asof=False)
noi_basis = ui.noi_basis(st.sidebar, caption=False)  # fix 35: toggle in the sidebar, one line under the title, like Home
r_all = ui.results(noi_basis=noi_basis)
ranked_all = r_all[r_all.bucket == "ranked"]
st.caption(f"Data as of 2026-12-01. {refi.NOI_BASES[noi_basis]} NOI basis. {terms.scope_line(ranked_all.balloon.sum() / 1e9)}")
ranked = ranked_all.copy()
f1, f2 = st.columns(2)
types = f1.multiselect("Property type", sorted(ranked.ptype.dropna().unique()), format_func=terms.type_name)
market = f2.selectbox("Market (metro)", ui.markets(), help=ui.MARKET_HELP)
if types:
    ranked = ranked[ranked.ptype.isin(types)]
if market != ui.ALL_MARKETS:
    ranked = ranked[ranked.cbsa_title == market]
basis_name = refi.NOI_BASES[noi_basis]

# ----- maturity wall -----
st.subheader("CMBS maturity wall by quarter")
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
cd = np.column_stack([q.gap / 1e6, (q.balloon - q.gap) / 1e6, q.balloon / 1e6])  # hover in $M; bar heights stay $bn
tmpl = "%{hovertext}<br>Refi gap $%{customdata[0]:,.1f}M<br>Covered $%{customdata[1]:,.1f}M<br>Balloon $%{customdata[2]:,.1f}M<extra></extra>"
fig = go.Figure([go.Bar(x=x, y=q.gap / 1e9, name="Refi gap", marker_color="#B23A3A", hovertext=hover, customdata=cd, hovertemplate=tmpl),
                 go.Bar(x=x, y=(q.balloon - q.gap) / 1e9, name="Covered by a new loan", marker_color="#C9CED6", hovertext=hover,
                        customdata=cd, hovertemplate=tmpl)])
ui.plot(fig, barmode="stack", yaxis_title="Balloon due ($bn)", xaxis_title="Test-date quarter", legend_title_text="", height=400,
        xaxis={"tickmode": "array", "tickvals": [v for v in x if v.endswith("Q1")], "ticktext": [v[:4] for v in x if v.endswith("Q1")]})
st.caption(f"{len(w):,} loans, {terms.total_money(w.balloon.sum())} of balloons due in the next 10 years; {terms.total_money(w.gap_pos.sum())} of it is refi gap. "
           f"Each bar = balloons due that quarter: red = refi gap (what a new loan can't cover), gray = covered by a new loan. {basis_name} NOI basis.")
for n in CHIPS:
    st.caption(f"**{n}:** {terms.FLAG_DEFS[n]}")

# ----- heatmap -----
st.subheader("CMBS refi gap by vintage and coupon")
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
pct = share.round(0).astype("Int64").astype(str)
text = np.where(n >= 10, pct + "%", np.where(n >= 5, pct + "%*", ""))  # fix 35: short thin-box label, footnote below
custom = np.dstack([n.to_numpy(), gap.fillna(0).to_numpy() / 1e6, bal.fillna(0).to_numpy() / 1e6])
HOVER = ("Originated %{x}, coupon %{y}<br>%{customdata[0]:.0f} loans<br>Refi gap $%{customdata[1]:,.1f}M"
         "<br>Balloon $%{customdata[2]:,.1f}M<extra></extra>")
xs = [str(y) for y in years]
SCALE = [[0, "#FFFFFF"], [0.5, "#9DB4CF"], [1, "#1F3A5F"]]
zc = share.where(n >= 10)
lo, hi = (float(np.nanmin(zc)), float(np.nanmax(zc))) if zc.notna().any().any() else (0.0, 1.0)
dark = (zc - lo) / max(hi - lo, 1e-9) > 0.55  # fix 35: past ~55% of the scale the box is dark enough to need white text


def cells(z, color, **kw):
    return go.Heatmap(z=z.to_numpy(), x=xs, y=labels, text=np.where(z.notna(), text, ""), texttemplate="%{text}",
                      textfont={"size": 15, "color": color}, customdata=custom, hovertemplate=HOVER, hoverongaps=False, **kw)


thin = share.where((n >= 5) & (n < 10))  # fix 33d: 5-9 loans drawn in neutral gray, number kept, so color only marks reliable boxes
fig2 = go.Figure([cells(zc.where(~dark), "#1F2A37", colorscale=SCALE, zmin=lo, zmax=hi, colorbar={"title": "Gap % of balloon"}),
                  cells(zc.where(dark), "#FFFFFF", colorscale=SCALE, zmin=lo, zmax=hi, showscale=False),
                  cells(thin.notna().astype(float).where(thin.notna()), "#1F2A37", colorscale=[[0, "#E3E6EA"], [1, "#E3E6EA"]], showscale=False)])
ui.plot(fig2, height=480, font={**ui.CHART_FONT, "size": 14}, xaxis={"title": "Origination year", "tickmode": "array", "tickvals": [str(y) for y in years]},
        yaxis_title="Current coupon")
st.caption("Each box = combined refi gap / combined balloon for all loans with that origination year and coupon. Loans with no gap count as zero. "
           f"Boxes with fewer than 5 loans are blank. * 5-9 loans (gray: too few loans to read). {basis_name} NOI basis.")
st.caption(f"Every loan included. Loans over {ui.m(cut, 0)} ({n_big} loans) count as {ui.m(cut, 0)} here so one loan can't set a box's color. "
           "Hover shows the true dollars and loan count.")
ui.footer()
