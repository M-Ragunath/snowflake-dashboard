# Access control audit for sensitive tables — who has access to PII/PCI data
import streamlit as st
from queries import get_grants_on_sensitive_tables

st.title(":closed_lock_with_key: Access Control Audit")
st.caption("Which roles have access to tables containing sensitive (PII/PCI) data?")

try:
    df = get_grants_on_sensitive_tables()
except Exception as e:
    st.error(f"Error querying grants: {e}")
    st.stop()

if df.empty:
    st.info("No privilege grants found on sensitive tables.")
    st.stop()

# Filters
col_f1, col_f2, col_f3 = st.columns(3)
with col_f1:
    db_list = sorted(df["DATABASE_NAME"].dropna().unique().tolist())
    selected_db = st.selectbox("Database", ["All"] + db_list, key="audit_db")
with col_f2:
    role_list = sorted(df["ROLE_NAME"].dropna().unique().tolist())
    selected_role = st.selectbox("Role", ["All"] + role_list, key="audit_role")
with col_f3:
    priv_options = sorted(df["PRIVILEGE"].dropna().unique().tolist())
    priv_filter = st.multiselect("Privilege", priv_options, default=priv_options, key="audit_priv")

# Apply filters
filtered = df.copy()
if selected_db != "All":
    filtered = filtered[filtered["DATABASE_NAME"] == selected_db]
if selected_role != "All":
    filtered = filtered[filtered["ROLE_NAME"] == selected_role]
if priv_filter:
    filtered = filtered[filtered["PRIVILEGE"].isin(priv_filter)]

# KPIs
with st.container(horizontal=True):
    st.metric("Roles with Access", filtered["ROLE_NAME"].nunique(), border=True)
    st.metric("Sensitive Tables", filtered["TABLE_NAME"].nunique(), border=True)
    st.metric("Total Grants", len(filtered), border=True)

# Privilege breakdown
st.subheader("Grants by Privilege Type")
priv_counts = filtered["PRIVILEGE"].value_counts().reset_index()
priv_counts.columns = ["PRIVILEGE", "COUNT"]

col1, col2 = st.columns([1, 2])
with col1:
    with st.container(border=True):
        st.dataframe(priv_counts, hide_index=True, use_container_width=True)
with col2:
    with st.container(border=True):
        st.bar_chart(priv_counts, x="PRIVILEGE", y="COUNT")

# Role-level detail
st.divider()
st.subheader("Role Access Detail")

with st.container(border=True):
    st.dataframe(filtered, hide_index=True, use_container_width=True, height=400)

# High-risk: roles with write/destructive privileges on PII tables
st.divider()
st.subheader(":warning: High-Risk Grants")
st.caption("Roles with write or destructive privileges (INSERT, UPDATE, DELETE, TRUNCATE, OWNERSHIP) on sensitive data.")

high_risk = filtered[filtered["PRIVILEGE"].isin(["INSERT", "UPDATE", "DELETE", "TRUNCATE", "OWNERSHIP", "ALL", "ALL PRIVILEGES"])]
if high_risk.empty:
    st.success("No high-risk grants detected.")
else:
    st.warning(f"{len(high_risk)} high-risk grant(s) found.")
    with st.container(border=True):
        st.dataframe(high_risk, hide_index=True, use_container_width=True)
