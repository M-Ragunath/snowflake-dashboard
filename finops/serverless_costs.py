# FinOps serverless costs — non-warehouse service consumption
import streamlit as st
from queries import get_serverless_costs

st.title(":cloud: Serverless & AI Costs")
st.caption("Credit usage from serverless features: Snowpipe, Tasks, Classification, Cortex AI, and more.")

col_f1, col_f2 = st.columns(2)
with col_f1:
    days_back = st.selectbox("Time Range (days)", [7, 14, 30, 60, 90], index=2, key="sless_days")

try:
    df = get_serverless_costs(days_back=days_back)
except Exception as e:
    st.error(f"Error querying serverless costs: {e}")
    st.stop()

if df.empty:
    st.info("No serverless cost data found for this period.")
    st.stop()

with col_f2:
    svc_list = sorted(df["SERVICE_TYPE"].dropna().unique().tolist())
    svc_filter = st.multiselect("Service Type", svc_list, default=svc_list, key="sless_svc")

filtered = df[df["SERVICE_TYPE"].isin(svc_filter)]

total = float(filtered["CREDITS_USED"].sum())
with st.container(horizontal=True):
    st.metric("Total Serverless Credits", f"{total:.4f}", border=True)
    st.metric("Service Types", filtered["SERVICE_TYPE"].nunique(), border=True)
    avg_daily = total / max(filtered["USAGE_DATE"].nunique(), 1)
    st.metric("Avg Daily", f"{avg_daily:.4f}", border=True)

st.subheader("Credits by Service Type")
svc_totals = filtered.groupby("SERVICE_TYPE")["CREDITS_USED"].sum().reset_index().sort_values("CREDITS_USED", ascending=False)
col1, col2 = st.columns([1, 2])
with col1:
    with st.container(border=True):
        st.dataframe(svc_totals, hide_index=True, use_container_width=True)
with col2:
    with st.container(border=True):
        st.bar_chart(svc_totals, x="SERVICE_TYPE", y="CREDITS_USED")

st.divider()
st.subheader("Daily Trend by Service")
daily = filtered.groupby(["USAGE_DATE", "SERVICE_TYPE"])["CREDITS_USED"].sum().reset_index()
pivot = daily.pivot(index="USAGE_DATE", columns="SERVICE_TYPE", values="CREDITS_USED").fillna(0).reset_index()
with st.container(border=True):
    st.area_chart(pivot, x="USAGE_DATE")

st.divider()
with st.container(border=True):
    st.markdown("**Raw Data**")
    st.dataframe(filtered, hide_index=True, use_container_width=True, height=300)
