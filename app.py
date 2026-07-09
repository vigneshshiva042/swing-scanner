from __future__ import annotations

import streamlit as st
from scanner import run_scan

st.set_page_config(page_title="AI Swing Scanner", page_icon="📈", layout="wide")
st.title("AI Swing Scanner for Indian Markets")
st.caption("Evening scan for the best swing-trading setups from a curated quality universe")

if st.button("Run Evening Scan", use_container_width=True):
    with st.spinner("Scanning the market universe..."):
        report, data_source = run_scan()

    if report.empty:
        st.warning("No high-confidence setups were detected. Try widening the universe or scanning again.")
        st.stop()

    st.info(f"Data source: {data_source}")
    st.subheader("Top 10 Swing Setups")
    st.dataframe(
        report[["symbol", "score", "entry", "sl", "target1", "target2", "risk_reward", "pattern", "position_size"]],
        use_container_width=True,
        hide_index=False,
    )

    top_pick = report.iloc[0]
    st.success(f"Best setup: {top_pick['symbol']} with score {top_pick['score']}/100")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Entry", f"₹{top_pick['entry']:.2f}")
    col2.metric("Stop Loss", f"₹{top_pick['sl']:.2f}")
    col3.metric("Target 1", f"₹{top_pick['target1']:.2f}")
    col4.metric("Target 2", f"₹{top_pick['target2']:.2f}")

    st.markdown("### How it works")
    st.markdown(
        "- Filters to a quality universe of large-cap and liquid Indian names\n"
        "- Calculates trend, momentum, volatility, and volume signals\n"
        "- Applies simple breakout and structure heuristics\n"
        "- Scores each setup and produces a ranked report"
    )
else:
    st.info("Press the button to run the evening scan and generate the top setups.")
