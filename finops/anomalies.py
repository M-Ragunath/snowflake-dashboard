# FinOps anomaly detection — detect unusual spikes in credit usage or query volume
import streamlit as st
import pandas as pd
from queries import get_daily_credit_totals

st.title(":mag: Anomaly Detection")
st.caption("Detect unusual spikes in daily credit usage using statistical deviation (Z-score).")

# Config
col_f1, col_f2 = st.columns(2)
with col_f1:
    lookback = st.selectbox("Baseline Period (days)", [30, 60, 90], index=2, key="anom_lookback")
with col_f2:
    threshold = st.slider("Anomaly Threshold (std deviations)", min_value=1.0, max_value=4.0, value=2.0, step=0.5, key="anom_thresh")

try:
    df = get_daily_credit_totals(days_back=lookback)
except Exception as e:
    st.error(f"Error querying credit data: {e}")
    st.stop()

if df.empty or len(df) < 7:
    st.info("Insufficient data for anomaly detection (need at least 7 days).")
    st.stop()

# Calculate statistics
df["USAGE_DATE"] = pd.to_datetime(df["USAGE_DATE"])
df = df.sort_values("USAGE_DATE")

mean_credits = df["TOTAL_CREDITS"].mean()
std_credits = df["TOTAL_CREDITS"].std()

df["Z_SCORE"] = (df["TOTAL_CREDITS"] - mean_credits) / std_credits if std_credits > 0 else 0
df["IS_ANOMALY"] = df["Z_SCORE"].abs() > threshold
df["UPPER_BOUND"] = mean_credits + (threshold * std_credits)
df["LOWER_BOUND"] = max(0, mean_credits - (threshold * std_credits))

anomalies = df[df["IS_ANOMALY"]]

# KPIs
with st.container(horizontal=True):
    st.metric("Mean Daily Credits", f"{mean_credits:.4f}", border=True)
    st.metric("Std Deviation", f"{std_credits:.4f}", border=True)
    st.metric("Anomalies Detected", len(anomalies), border=True)
    st.metric("Upper Threshold", f"{float(df['UPPER_BOUND'].iloc[0]):.4f}", border=True)

# Chart with anomaly bands
st.subheader("Credit Usage with Anomaly Bands")
chart_df = df[["USAGE_DATE", "TOTAL_CREDITS", "UPPER_BOUND"]].copy()
chart_df = chart_df.rename(columns={"UPPER_BOUND": "THRESHOLD"})
with st.container(border=True):
    st.line_chart(chart_df, x="USAGE_DATE", y=["TOTAL_CREDITS", "THRESHOLD"])

# Anomaly detail
st.divider()
if anomalies.empty:
    st.success(f"No anomalies detected in the last {lookback} days at {threshold}x standard deviations.")
else:
    st.error(f":rotating_light: {len(anomalies)} anomalous day(s) detected!")
    st.subheader("Anomalous Days")

    # Spikes vs drops
    spikes = anomalies[anomalies["Z_SCORE"] > 0]
    drops = anomalies[anomalies["Z_SCORE"] < 0]

    if not spikes.empty:
        st.warning(f"**{len(spikes)} spike(s)** — usage significantly above normal")
        with st.container(border=True):
            st.dataframe(
                spikes[["USAGE_DATE", "TOTAL_CREDITS", "Z_SCORE"]].sort_values("Z_SCORE", ascending=False),
                hide_index=True, use_container_width=True,
            )

    if not drops.empty:
        st.info(f"**{len(drops)} drop(s)** — usage significantly below normal (could be a weekend/holiday)")
        with st.container(border=True):
            st.dataframe(
                drops[["USAGE_DATE", "TOTAL_CREDITS", "Z_SCORE"]].sort_values("Z_SCORE"),
                hide_index=True, use_container_width=True,
            )

# Distribution
st.divider()
st.subheader("Credit Distribution")
st.caption(f"Mean: {mean_credits:.4f} | Std: {std_credits:.4f} | Threshold: ±{threshold}σ")
with st.container(border=True):
    st.bar_chart(df, x="USAGE_DATE", y="Z_SCORE")
