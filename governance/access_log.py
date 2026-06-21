# Sensitive data access log — who accessed PII/PCI columns and when
import streamlit as st
from datetime import date, timedelta
from queries import get_sensitive_column_access_log

st.title(":eye: Sensitive Data Access Log")
st.caption("Track who accessed PII/PCI columns in the last 7 days via ACCESS_HISTORY.")

try:
    df = get_sensitive_column_access_log()
except Exception as e:
    st.error(f"Error querying access history: {e}")
    st.stop()

if df.empty:
    st.info("No access to sensitive columns recorded in the last 7 days.")
    st.stop()

# Filters
col_f1, col_f2, col_f3, col_f4 = st.columns(4)
with col_f1:
    user_list = sorted(df["USER_NAME"].dropna().unique().tolist())
    selected_user = st.selectbox("User", ["All"] + user_list, key="access_user")
with col_f2:
    role_list = sorted(df["ROLE_NAME"].dropna().unique().tolist())
    selected_role = st.selectbox("Role", ["All"] + role_list, key="access_role")
with col_f3:
    col_list = sorted(df["COLUMN_NAME"].dropna().unique().tolist())
    selected_col = st.selectbox("Column", ["All"] + col_list, key="access_col")
with col_f4:
    date_from = st.date_input("From Date", value=date.today() - timedelta(days=7), key="access_date")

# Apply filters
filtered = df.copy()
if selected_user != "All":
    filtered = filtered[filtered["USER_NAME"] == selected_user]
if selected_role != "All":
    filtered = filtered[filtered["ROLE_NAME"] == selected_role]
if selected_col != "All":
    filtered = filtered[filtered["COLUMN_NAME"] == selected_col]
if "QUERY_START_TIME" in filtered.columns:
    filtered = filtered[filtered["QUERY_START_TIME"].dt.date >= date_from]

# KPIs
with st.container(horizontal=True):
    st.metric("Total Access Events", len(filtered), border=True)
    st.metric("Unique Users", filtered["USER_NAME"].nunique(), border=True)
    st.metric("Unique Roles", filtered["ROLE_NAME"].nunique(), border=True)
    st.metric("Columns Accessed", filtered["COLUMN_NAME"].nunique(), border=True)

# Access by user
st.subheader("Access by User")
user_counts = filtered["USER_NAME"].value_counts().reset_index()
user_counts.columns = ["USER_NAME", "ACCESS_COUNT"]

col1, col2 = st.columns([1, 2])
with col1:
    with st.container(border=True):
        st.dataframe(user_counts.head(10), hide_index=True, use_container_width=True)
with col2:
    with st.container(border=True):
        st.bar_chart(user_counts.head(10), x="USER_NAME", y="ACCESS_COUNT")

# Access by role
st.subheader("Access by Role")
role_counts = filtered["ROLE_NAME"].value_counts().reset_index()
role_counts.columns = ["ROLE_NAME", "ACCESS_COUNT"]
with st.container(border=True):
    st.bar_chart(role_counts, x="ROLE_NAME", y="ACCESS_COUNT")

# Detailed log
st.divider()
st.subheader("Access Detail")

with st.container(border=True):
    st.dataframe(
        filtered[["QUERY_START_TIME", "USER_NAME", "ROLE_NAME", "OBJECT_NAME", "COLUMN_NAME"]],
        hide_index=True, use_container_width=True, height=400,
    )

# Timeline
st.divider()
st.subheader("Access Timeline")
if "QUERY_START_TIME" in filtered.columns and not filtered.empty:
    timeline = filtered.copy()
    timeline["ACCESS_DATE"] = timeline["QUERY_START_TIME"].dt.date
    daily = timeline.groupby("ACCESS_DATE").size().reset_index(name="COUNT")
    with st.container(border=True):
        st.line_chart(daily, x="ACCESS_DATE", y="COUNT")
