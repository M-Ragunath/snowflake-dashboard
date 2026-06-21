# FinOps warehouse usage — per-warehouse credit consumption and utilization
import streamlit as st
from queries import get_warehouse_credit_usage, get_warehouse_utilization, get_warehouse_tag_mapping

st.title(":factory: Warehouse Usage")
st.caption("Credit consumption and load metrics per warehouse.")

# Filters
col_f1, col_f2, col_f3 = st.columns(3)
with col_f1:
    days_back = st.selectbox("Time Range (days)", [7, 14, 30, 60, 90], index=2, key="wh_days")

try:
    df = get_warehouse_credit_usage(days_back=days_back)
    util_df = get_warehouse_utilization(days_back=min(days_back, 30))
    tag_map = get_warehouse_tag_mapping()
except Exception as e:
    st.error(f"Error querying warehouse data: {e}")
    st.stop()

if df.empty:
    st.info("No warehouse usage data found.")
    st.stop()

with col_f2:
    wh_list = sorted(df["WAREHOUSE_NAME"].dropna().unique().tolist())
    selected_wh = st.selectbox("Warehouse", ["All"] + wh_list, key="wh_filter")

# Tag filter — select tag name first, then tag values
with col_f3:
    if not tag_map.empty:
        tag_name_options = sorted(tag_map["TAG_NAME"].dropna().unique().tolist())
        selected_tag_name = st.selectbox("Tag Name", ["None"] + tag_name_options, key="wh_tag_name")
    else:
        selected_tag_name = "None"
        st.caption("No tags mapped")

# Tag value filter (only show when a tag name is selected)
if selected_tag_name != "None" and not tag_map.empty:
    available_values = sorted(tag_map[tag_map["TAG_NAME"] == selected_tag_name]["TAG_VALUE"].dropna().unique().tolist())
    tag_value_filter = st.multiselect("Tag Value", available_values, default=available_values, key="wh_tag_value")
else:
    tag_value_filter = []

# Apply filters
filtered = df.copy()
if selected_wh != "All":
    filtered = filtered[filtered["WAREHOUSE_NAME"] == selected_wh]

if tag_value_filter and not tag_map.empty:
    tagged_warehouses = tag_map[
        (tag_map["TAG_NAME"] == selected_tag_name) & (tag_map["TAG_VALUE"].isin(tag_value_filter))
    ]["WAREHOUSE_NAME"].unique().tolist()
    filtered = filtered[filtered["WAREHOUSE_NAME"].isin(tagged_warehouses)]

if filtered.empty:
    st.info("No data matches the selected filters.")
    st.stop()

# KPIs
total_credits = float(filtered["CREDITS_USED"].sum())
with st.container(horizontal=True):
    st.metric("Total Credits", f"{total_credits:.2f}", border=True)
    st.metric("Warehouses Active", filtered["WAREHOUSE_NAME"].nunique(), border=True)
    st.metric("Days with Usage", filtered["USAGE_DATE"].nunique(), border=True)
    avg_daily = total_credits / max(filtered["USAGE_DATE"].nunique(), 1)
    st.metric("Avg Daily Credits", f"{avg_daily:.3f}", border=True)

# Daily trend by warehouse
st.subheader("Daily Credits by Warehouse")
pivot = filtered.groupby(["USAGE_DATE", "WAREHOUSE_NAME"])["CREDITS_USED"].sum().reset_index()
pivot_wide = pivot.pivot(index="USAGE_DATE", columns="WAREHOUSE_NAME", values="CREDITS_USED").fillna(0).reset_index()
with st.container(border=True):
    st.area_chart(pivot_wide, x="USAGE_DATE")

# Warehouse summary
st.subheader("Warehouse Credit Summary")
wh_summary = filtered.groupby("WAREHOUSE_NAME").agg(
    TOTAL_CREDITS=("CREDITS_USED", "sum"),
    COMPUTE_CREDITS=("CREDITS_COMPUTE", "sum"),
    CLOUD_CREDITS=("CREDITS_CLOUD", "sum"),
    ACTIVE_DAYS=("USAGE_DATE", "nunique"),
).reset_index().sort_values("TOTAL_CREDITS", ascending=False)

with st.container(border=True):
    st.dataframe(wh_summary, hide_index=True, use_container_width=True)

# Utilization
st.divider()
st.subheader("Warehouse Load & Utilization")
if not util_df.empty:
    with st.container(border=True):
        st.dataframe(util_df, hide_index=True, use_container_width=True)
    st.caption("AVG_RUNNING > 1 means queries are competing for resources. High AVG_QUEUED suggests the warehouse is undersized.")
else:
    st.info("No load history data available.")
