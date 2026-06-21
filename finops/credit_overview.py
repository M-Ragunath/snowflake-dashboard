# FinOps credit overview — total spend by service type with date and tag filters
import streamlit as st
from queries import get_overall_credit_usage, get_warehouse_tag_mapping

st.title(":chart_with_upwards_trend: Credit Overview")
st.caption("Total credit consumption across all Snowflake services.")

# Filters
col_f1, col_f2, col_f3 = st.columns(3)
with col_f1:
    days_back = st.selectbox("Time Range", [7, 14, 30, 60, 90], index=2, key="credit_days")

try:
    df = get_overall_credit_usage(days_back=days_back)
    tag_map = get_warehouse_tag_mapping()
except Exception as e:
    st.error(f"Error querying credit usage: {e}")
    st.stop()

if df.empty:
    st.info("No credit usage data found for this period.")
    st.stop()

with col_f2:
    svc_options = sorted(df["SERVICE_TYPE"].dropna().unique().tolist())
    svc_filter = st.multiselect("Service Type", svc_options, default=svc_options, key="credit_svc")

# Tag filter — select tag name first, then tag values
with col_f3:
    if not tag_map.empty:
        tag_name_options = sorted(tag_map["TAG_NAME"].dropna().unique().tolist())
        selected_tag_name = st.selectbox("Tag Name", ["None"] + tag_name_options, key="credit_tag_name")
    else:
        selected_tag_name = "None"
        st.caption("No tags mapped")

if selected_tag_name != "None" and not tag_map.empty:
    available_values = sorted(tag_map[tag_map["TAG_NAME"] == selected_tag_name]["TAG_VALUE"].dropna().unique().tolist())
    tag_value_filter = st.multiselect("Tag Value", available_values, default=available_values, key="credit_tag_value")
else:
    tag_value_filter = []

filtered = df[df["SERVICE_TYPE"].isin(svc_filter)]

if tag_value_filter and not tag_map.empty:
    tagged_warehouses = tag_map[
        (tag_map["TAG_NAME"] == selected_tag_name) & (tag_map["TAG_VALUE"].isin(tag_value_filter))
    ]["WAREHOUSE_NAME"].unique().tolist()
    st.caption(f"Tag filter active — warehouses: {', '.join(tagged_warehouses)}")


# KPIs
total_credits = float(filtered["CREDITS_USED"].sum())
total_compute = float(filtered["CREDITS_USED_COMPUTE"].sum())
total_cloud = float(filtered["CREDITS_USED_CLOUD_SERVICES"].sum())

with st.container(horizontal=True):
    st.metric("Total Credits", f"{total_credits:.2f}", border=True)
    st.metric("Compute Credits", f"{total_compute:.2f}", border=True)
    st.metric("Cloud Services", f"{total_cloud:.2f}", border=True)
    st.metric("Service Types", filtered["SERVICE_TYPE"].nunique(), border=True)

# Daily trend
st.subheader("Daily Credit Usage")
daily = filtered.groupby("USAGE_DATE")["CREDITS_USED"].sum().reset_index()
daily = daily.sort_values("USAGE_DATE")
with st.container(border=True):
    st.area_chart(daily, x="USAGE_DATE", y="CREDITS_USED")

# By service type
st.subheader("Credits by Service Type")
svc_totals = filtered.groupby("SERVICE_TYPE")["CREDITS_USED"].sum().reset_index().sort_values("CREDITS_USED", ascending=False)
col1, col2 = st.columns([1, 2])
with col1:
    with st.container(border=True):
        st.dataframe(svc_totals, hide_index=True, use_container_width=True)
with col2:
    with st.container(border=True):
        st.bar_chart(svc_totals, x="SERVICE_TYPE", y="CREDITS_USED")

# Detail
st.divider()
with st.container(border=True):
    st.markdown("**Daily Detail**")
    st.dataframe(filtered, hide_index=True, use_container_width=True, height=300)
