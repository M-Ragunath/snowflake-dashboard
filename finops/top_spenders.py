# FinOps top spenders — users and roles consuming the most compute
import streamlit as st
from queries import get_user_credit_consumption, get_warehouse_tag_mapping

st.title(":busts_in_silhouette: Top Spenders")
st.caption("Which users and warehouses are consuming the most compute time?")

col_f1, col_f2, col_f3 = st.columns(3)
with col_f1:
    days_back = st.selectbox("Time Range (days)", [7, 14, 30, 60, 90], index=2, key="spend_days")

try:
    df = get_user_credit_consumption(days_back=days_back)
    tag_map = get_warehouse_tag_mapping()
except Exception as e:
    st.error(f"Error querying user consumption: {e}")
    st.stop()

if df.empty:
    st.info("No query activity found for this period.")
    st.stop()

with col_f2:
    wh_list = sorted(df["WAREHOUSE_NAME"].dropna().unique().tolist())
    selected_wh = st.selectbox("Warehouse", ["All"] + wh_list, key="spend_wh")

# Tag filter — select tag name first, then tag values
with col_f3:
    if not tag_map.empty:
        tag_name_options = sorted(tag_map["TAG_NAME"].dropna().unique().tolist())
        selected_tag_name = st.selectbox("Tag Name", ["None"] + tag_name_options, key="spend_tag_name")
    else:
        selected_tag_name = "None"
        st.caption("No tags mapped")

if selected_tag_name != "None" and not tag_map.empty:
    available_values = sorted(tag_map[tag_map["TAG_NAME"] == selected_tag_name]["TAG_VALUE"].dropna().unique().tolist())
    tag_value_filter = st.multiselect("Tag Value", available_values, default=available_values, key="spend_tag_value")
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

with st.container(horizontal=True):
    st.metric("Active Users", filtered["USER_NAME"].nunique(), border=True)
    st.metric("Total Query Minutes", f"{float(filtered['TOTAL_MINUTES'].sum()):.0f}", border=True)
    st.metric("Total Queries", int(filtered["QUERY_COUNT"].sum()), border=True)

st.subheader("Top Users by Compute Time")
user_totals = filtered.groupby("USER_NAME").agg(
    TOTAL_MINUTES=("TOTAL_MINUTES", "sum"),
    QUERY_COUNT=("QUERY_COUNT", "sum"),
    AVG_SEC=("AVG_ELAPSED_SEC", "mean"),
).reset_index().sort_values("TOTAL_MINUTES", ascending=False)

col1, col2 = st.columns([1, 2])
with col1:
    with st.container(border=True):
        st.dataframe(user_totals.head(10), hide_index=True, use_container_width=True)
with col2:
    with st.container(border=True):
        st.bar_chart(user_totals.head(10), x="USER_NAME", y="TOTAL_MINUTES")

st.divider()
st.subheader("Full Detail")
with st.container(border=True):
    st.dataframe(filtered, hide_index=True, use_container_width=True, height=400)
