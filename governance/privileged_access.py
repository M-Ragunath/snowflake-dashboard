# Privileged access report — elevated permissions audit with date range filters
import streamlit as st
import pandas as pd
from datetime import date, timedelta
from queries import get_all_privileged_grants

st.title(":key: Privileged Access Report")
st.caption("Audit elevated privileges: OWNERSHIP, MANAGE GRANTS, CREATE USER/ROLE/DATABASE, DML writes, and policy-related grants.")

# Time range filters
st.subheader("Filters")
col_f1, col_f2, col_f3 = st.columns(3)
with col_f1:
    time_preset = st.selectbox(
        "Time Range",
        ["Last 7 Days", "Last 30 Days", "Last 3 Months", "Last 6 Months", "Custom Range"],
        index=1,
        key="priv_preset",
    )
with col_f2:
    if time_preset == "Custom Range":
        date_from = st.date_input("From", value=date.today() - timedelta(days=30), key="priv_from")
    else:
        date_from = None
with col_f3:
    if time_preset == "Custom Range":
        date_to = st.date_input("To", value=date.today(), key="priv_to")
    else:
        date_to = None

# Calculate date range
if time_preset == "Last 7 Days":
    start_date = date.today() - timedelta(days=7)
    end_date = date.today()
elif time_preset == "Last 30 Days":
    start_date = date.today() - timedelta(days=30)
    end_date = date.today()
elif time_preset == "Last 3 Months":
    start_date = date.today() - timedelta(days=90)
    end_date = date.today()
elif time_preset == "Last 6 Months":
    start_date = date.today() - timedelta(days=180)
    end_date = date.today()
else:
    start_date = date_from
    end_date = date_to

try:
    df = get_all_privileged_grants()
except Exception as e:
    st.error(f"Error querying privileged grants: {e}")
    st.stop()

if df.empty:
    st.info("No privileged access grants found.")
    st.stop()

# Apply date filter
df["CREATED_ON"] = pd.to_datetime(df["CREATED_ON"])
filtered = df[(df["CREATED_ON"].dt.date >= start_date) & (df["CREATED_ON"].dt.date <= end_date)]

# Additional filters
col_f4, col_f5, col_f6 = st.columns(3)
with col_f4:
    role_list = sorted(filtered["ROLE_NAME"].dropna().unique().tolist())
    selected_role = st.selectbox("Role", ["All"] + role_list, key="priv_role")
with col_f5:
    priv_options = sorted(filtered["PRIVILEGE"].dropna().unique().tolist())
    priv_filter = st.multiselect("Privilege", priv_options, default=priv_options, key="priv_priv")
with col_f6:
    obj_types = sorted(filtered["OBJECT_TYPE"].dropna().unique().tolist())
    obj_filter = st.multiselect("Object Type", obj_types, default=obj_types, key="priv_obj")

# Apply additional filters
if selected_role != "All":
    filtered = filtered[filtered["ROLE_NAME"] == selected_role]
if priv_filter:
    filtered = filtered[filtered["PRIVILEGE"].isin(priv_filter)]
if obj_filter:
    filtered = filtered[filtered["OBJECT_TYPE"].isin(obj_filter)]

if filtered.empty:
    st.info("No grants match the selected filters.")
    st.stop()

# KPIs
st.divider()
with st.container(horizontal=True):
    st.metric("Privileged Grants", len(filtered), border=True)
    st.metric("Roles with Elevated Access", filtered["ROLE_NAME"].nunique(), border=True)
    st.metric("Privilege Types", filtered["PRIVILEGE"].nunique(), border=True)
    with_grant = filtered[filtered["GRANT_OPTION"] == True]
    st.metric("WITH GRANT OPTION", len(with_grant), border=True)

# Risk classification
st.subheader("Risk Classification")

critical_privs = ["MANAGE GRANTS", "CREATE ACCOUNT", "OVERRIDE SHARE RESTRICTIONS", "ALL", "ALL PRIVILEGES"]
high_privs = ["OWNERSHIP", "CREATE ROLE", "CREATE USER", "CREATE DATABASE", "CREATE WAREHOUSE"]
medium_privs = ["DELETE", "TRUNCATE", "INSERT", "UPDATE", "APPLY MASKING POLICY", "APPLY ROW ACCESS POLICY"]

critical = filtered[filtered["PRIVILEGE"].isin(critical_privs)]
high = filtered[filtered["PRIVILEGE"].isin(high_privs)]
medium = filtered[filtered["PRIVILEGE"].isin(medium_privs)]
other = filtered[~filtered["PRIVILEGE"].isin(critical_privs + high_privs + medium_privs)]

col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("Critical", len(critical), border=True)
with col2:
    st.metric("High", len(high), border=True)
with col3:
    st.metric("Medium", len(medium), border=True)
with col4:
    st.metric("Standard", len(other), border=True)

if not critical.empty:
    st.error(f":rotating_light: **{len(critical)} critical privilege grant(s)** — MANAGE GRANTS, CREATE ACCOUNT, ALL")
    with st.container(border=True):
        st.dataframe(
            critical[["CREATED_ON", "ROLE_NAME", "PRIVILEGE", "OBJECT_TYPE", "OBJECT_NAME", "GRANTED_BY"]],
            hide_index=True, use_container_width=True,
        )

if not high.empty:
    st.warning(f":warning: **{len(high)} high privilege grant(s)** — OWNERSHIP, CREATE ROLE/USER/DATABASE/WAREHOUSE")
    with st.container(border=True):
        st.dataframe(
            high[["CREATED_ON", "ROLE_NAME", "PRIVILEGE", "OBJECT_TYPE", "OBJECT_NAME", "GRANTED_BY"]],
            hide_index=True, use_container_width=True,
        )

# Grants by privilege
st.divider()
st.subheader("Grants by Privilege")
priv_counts = filtered["PRIVILEGE"].value_counts().reset_index()
priv_counts.columns = ["PRIVILEGE", "COUNT"]
col1, col2 = st.columns([1, 2])
with col1:
    with st.container(border=True):
        st.dataframe(priv_counts, hide_index=True, use_container_width=True)
with col2:
    with st.container(border=True):
        st.bar_chart(priv_counts, x="PRIVILEGE", y="COUNT")

# Grants by role
st.subheader("Grants by Role")
role_counts = filtered["ROLE_NAME"].value_counts().reset_index().head(15)
role_counts.columns = ["ROLE_NAME", "COUNT"]
with st.container(border=True):
    st.bar_chart(role_counts, x="ROLE_NAME", y="COUNT")

# Timeline
st.divider()
st.subheader("Grant Timeline")
timeline = filtered.copy()
timeline["GRANT_DATE"] = timeline["CREATED_ON"].dt.date
daily = timeline.groupby("GRANT_DATE").size().reset_index(name="COUNT")
with st.container(border=True):
    st.line_chart(daily, x="GRANT_DATE", y="COUNT")

# WITH GRANT OPTION detail
if not with_grant.empty:
    st.divider()
    st.subheader(":rotating_light: Grants WITH GRANT OPTION")
    st.caption("These roles can propagate their privileges to other roles — high escalation risk.")
    with st.container(border=True):
        st.dataframe(
            with_grant[["CREATED_ON", "ROLE_NAME", "PRIVILEGE", "OBJECT_TYPE", "OBJECT_NAME", "GRANTED_BY"]],
            hide_index=True, use_container_width=True, height=300,
        )

# Full detail
st.divider()
st.subheader("Full Grant Detail")
with st.container(border=True):
    st.dataframe(filtered, hide_index=True, use_container_width=True, height=400)

# Download
st.download_button(
    "Download Report (CSV)",
    filtered.to_csv(index=False),
    file_name=f"privileged_access_report_{start_date}_{end_date}.csv",
    mime="text/csv",
)
