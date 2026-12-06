"""Screen 5: backtest of the Dec 2023 flags against outcomes through Nov 2026."""
import streamlit as st
import ui

ui.header("Backtest", "Did the flags, computed with only what was known on 2023-12-29, point at the loans that later went bad?")
st.markdown((ui.ROOT / "outputs/qa/backtest.md").read_text().split("\n", 1)[1])
b = ui.backtest()
obs = b[b.outcome != "unobserved"]
t = obs.groupby("band_proj").agg(loans=("loan_id", "size"), bad_rate=("bad", "mean")).reindex(["no gap", "0-10%", "10-25%", "over 25%"]).rename_axis("band").reset_index()
st.subheader("Bad-outcome rate by Dec 2023 gap band (all observed loans, projected NOI basis)")
st.bar_chart(t.set_index("band").bad_rate * 100, y_label="Bad outcome (%)", color="#1F3A5F")
ui.footer()
