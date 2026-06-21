# FinOps idle warehouse detection — flag warehouses burning credits with no queries
import streamlit as st
from queries import get_idle_warehouses

st.title(":zzz: Idle Warehouse Detection")
st.caption("Identify warehouses consuming credits but executing few or zero queries — wasted spend.")

col_f1, _ = st.columns(2)
with col_f1:
    days_back = st.selectbox("Time Range (days)", [1, 3, 7, 14, 30], index=2, key="idle_days")

try:
    df = get_idle_warehouses(days_back=days_back)
except Exception as e:
    st.error(f"Error querying warehouse data: {e}")
    st.stop()

if df.empty:
    st.info("No warehouse metering data found.")
    st.stop()

# Calculate efficiency
import pandas as pd
df["CREDITS_USED"] = pd.to_numeric(df["CREDITS_USED"], errors="coerce").fillna(0)
df["QUERY_COUNT"] = pd.to_numeric(df["QUERY_COUNT"], errors="coerce").fillna(0)
df["QUERIES_PER_CREDIT"] = (df["QUERY_COUNT"] / df["CREDITS_USED"].replace(0, 1)).round(1)

# KPIs
total_credits = float(df["CREDITS_USED"].sum())
idle_wh = df[df["QUERY_COUNT"] == 0]
low_util = df[(df["QUERY_COUNT"] > 0) & (df["QUERIES_PER_CREDIT"] < 10)]

with st.container(horizontal=True):
    st.metric("Total Warehouses", len(df), border=True)
    st.metric("Idle (0 queries)", len(idle_wh), border=True)
    st.metric("Low Utilization (<10 q/credit)", len(low_util), border=True)
    wasted = float(idle_wh["CREDITS_USED"].sum()) if not idle_wh.empty else 0
    st.metric("Wasted Credits (Idle)", f"{wasted:.4f}", border=True)

# Idle warehouses
if not idle_wh.empty:
    st.error(f":rotating_light: {len(idle_wh)} warehouse(s) consumed credits with ZERO queries!")
    with st.container(border=True):
        st.markdown("**Idle Warehouses — Burning Credits with No Work**")
        st.dataframe(idle_wh, hide_index=True, use_container_width=True)
    st.markdown("**Action:** Consider suspending these warehouses or setting `AUTO_SUSPEND` to a shorter interval.")

# Low utilization
st.divider()
st.subheader("Low Utilization Warehouses")
if not low_util.empty:
    st.warning(f"{len(low_util)} warehouse(s) with low query-to-credit ratio.")
    with st.container(border=True):
        st.dataframe(low_util, hide_index=True, use_container_width=True)
else:
    st.success("All active warehouses have reasonable utilization.")

# Full summary
st.divider()
st.subheader("All Warehouse Efficiency")
with st.container(border=True):
    st.bar_chart(df.sort_values("QUERIES_PER_CREDIT"), x="WAREHOUSE_NAME", y="QUERIES_PER_CREDIT")

with st.container(border=True):
    st.dataframe(df, hide_index=True, use_container_width=True)
