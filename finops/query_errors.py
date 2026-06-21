# FinOps query error monitoring — failed queries, error rates, and patterns
import streamlit as st
from queries import get_query_errors

st.title(":x: Query Error Monitoring")
st.caption("Track failed queries, error rates by user/warehouse, and common failure patterns.")

col_f1, col_f2 = st.columns(2)
with col_f1:
    days_back = st.selectbox("Time Range (days)", [1, 3, 7, 14, 30], index=2, key="qerr_days")

try:
    df = get_query_errors(days_back=days_back)
except Exception as e:
    st.error(f"Error querying failed queries: {e}")
    st.stop()

if df.empty:
    st.success(f"No failed queries in the last {days_back} days!")
    st.stop()

# Filters
with col_f2:
    user_list = sorted(df["USER_NAME"].dropna().unique().tolist())
    selected_user = st.selectbox("User", ["All"] + user_list, key="qerr_user")

col_f3, col_f4 = st.columns(2)
with col_f3:
    wh_list = sorted(df["WAREHOUSE_NAME"].dropna().unique().tolist())
    selected_wh = st.selectbox("Warehouse", ["All"] + wh_list, key="qerr_wh")
with col_f4:
    status_list = sorted(df["EXECUTION_STATUS"].dropna().unique().tolist())
    status_filter = st.multiselect("Status", status_list, default=status_list, key="qerr_status")

# Apply filters
filtered = df.copy()
if selected_user != "All":
    filtered = filtered[filtered["USER_NAME"] == selected_user]
if selected_wh != "All":
    filtered = filtered[filtered["WAREHOUSE_NAME"] == selected_wh]
if status_filter:
    filtered = filtered[filtered["EXECUTION_STATUS"].isin(status_filter)]

# KPIs
with st.container(horizontal=True):
    st.metric("Failed Queries", len(filtered), border=True)
    st.metric("Affected Users", filtered["USER_NAME"].nunique(), border=True)
    st.metric("Error Codes", filtered["ERROR_CODE"].nunique(), border=True)
    st.metric("Warehouses", filtered["WAREHOUSE_NAME"].nunique(), border=True)

# Error breakdown
st.subheader("Errors by Status")
status_counts = filtered["EXECUTION_STATUS"].value_counts().reset_index()
status_counts.columns = ["STATUS", "COUNT"]
with st.container(border=True):
    st.bar_chart(status_counts, x="STATUS", y="COUNT")

# Top error codes
st.subheader("Top Error Codes")
error_codes = filtered["ERROR_CODE"].value_counts().reset_index().head(10)
error_codes.columns = ["ERROR_CODE", "COUNT"]
col1, col2 = st.columns([1, 2])
with col1:
    with st.container(border=True):
        st.dataframe(error_codes, hide_index=True, use_container_width=True)
with col2:
    with st.container(border=True):
        st.bar_chart(error_codes, x="ERROR_CODE", y="COUNT", color="#FF4B4B")

# Errors by user
st.subheader("Errors by User")
user_errors = filtered["USER_NAME"].value_counts().reset_index().head(10)
user_errors.columns = ["USER_NAME", "ERROR_COUNT"]
with st.container(border=True):
    st.bar_chart(user_errors, x="USER_NAME", y="ERROR_COUNT")

# Timeline
st.divider()
st.subheader("Error Timeline")
if "START_TIME" in filtered.columns:
    timeline = filtered.copy()
    timeline["ERROR_DATE"] = timeline["START_TIME"].dt.date
    daily = timeline.groupby("ERROR_DATE").size().reset_index(name="COUNT")
    with st.container(border=True):
        st.line_chart(daily, x="ERROR_DATE", y="COUNT")

# Detail
st.divider()
st.subheader("Error Detail")
with st.container(border=True):
    display_cols = ["START_TIME", "USER_NAME", "WAREHOUSE_NAME", "EXECUTION_STATUS", "ERROR_CODE", "ERROR_MESSAGE"]
    st.dataframe(filtered[display_cols].head(100), hide_index=True, use_container_width=True, height=400)
