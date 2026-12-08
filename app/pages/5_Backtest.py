"""Screen 5: backtest of the December 2023 flags against what happened through November 2026 (fix 15)."""
import pandas as pd
import plotly.express as px
import streamlit as st
import ui

from rgr import terms
from rgr.flags import backtest_metrics

HEADLINE = {"f_hidden_stress": "Hidden stress", "f_refi_gap_proj": "Refi gap (projected NOI)", "f_refi_gap": "Refi gap (flat NOI)",
            "f_stale_value": "Stale value", "f_noi_at_risk": "NOI at risk"}

ui.header("Backtest", "Did the flags, set with only what was known in December 2023, point at the loans that became distressed by November 2026?")
b = ui.backtest()
obs = b[b.outcome != "unobserved"]
tested = obs[obs.tested]


def table(d):
    t = pd.DataFrame([backtest_metrics(d, k, n) for k, n in HEADLINE.items()])
    for c in ["hit_rate", "base_rate_unflagged", "recall"]:
        t[c] = (t[c] * 100).map("{:.1f}%".format)
    t["lift"] = t.lift.map("{:.2f}x".format)
    return t.rename(columns=terms.BACKTEST_HEADERS)


hs = backtest_metrics(obs, "f_hidden_stress", "")
rg = backtest_metrics(obs, "f_refi_gap_proj", "")
st.markdown(f"**In short:** loans flagged for hidden stress in December 2023 became distressed {hs['lift']:.1f} times as often as loans "
            f"without the flag ({hs['hit_rate']:.0%} vs {hs['base_rate_unflagged']:.0%}). Loans with a projected refi gap became distressed "
            f"{rg['lift']:.1f} times as often ({rg['hit_rate']:.0%} vs {rg['base_rate_unflagged']:.0%}) and account for "
            f"{rg['recall']:.0%} of all loans that became distressed.")
st.caption(terms.BACKTEST_HOW)
st.subheader(f"All loans with a known outcome ({len(obs):,} loans, {obs.bad.mean():.1%} became distressed)")
ui.dataframe(table(obs), hide_index=True, width="stretch")
st.subheader(f"Loans whose test date has already passed ({len(tested):,} loans, {tested.bad.mean():.1%} became distressed)")
st.caption("The refinance actually had to happen for these loans, so this is the sharpest test of the refi gap flag.")
ui.dataframe(table(tested), hide_index=True, width="stretch")

st.subheader("Became distressed, by December 2023 refi gap (projected NOI)")
order = ["no gap", "0-10%", "10-25%", "over 25%"]
t = obs.groupby("band_proj").bad.mean().reindex(order).mul(100).rename("rate").rename_axis("band").reset_index()
fig = px.bar(t, x="band", y="rate", category_orders={"band": order}, color_discrete_sequence=["#1F3A5F"],
             labels={"band": "Refi gap as % of balloon, December 2023", "rate": "Became distressed (%)"})
st.plotly_chart(fig, width="stretch")

st.markdown(f"**Became distressed:** {terms.GLOSSARY['Became distressed']}")
ro = backtest_metrics(obs, "f_rollover", "")
st.caption(f"Loans that left the pool with no payoff code count as repaid when they left on or before the test date. "
           f"Loans with no outcome yet ({int((b.outcome == 'unobserved').sum()):,}) are left out. "
           f"Tenant rollover (a top-3 lease expiring in the 24 months before the test date) is not a flag: flagged loans became "
           f"distressed at {ro['hit_rate']:.1%} vs {ro['base_rate_unflagged']:.1%} for the rest ({ro['lift']:.2f}x), no better than chance.")
ui.footer()
