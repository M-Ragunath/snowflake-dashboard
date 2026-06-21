# FinOps cost chargeback — attribute compute costs to teams/roles for internal billing
import streamlit as st
import pandas as pd
from queries import get_cost_by_role

st.title(":receipt: Cost Chargeback")
st.caption("Attribute compute time to roles and warehouses for internal cost allocation and team billing.")

col_f1, col_f2 = st.columns(2)
with col_f1:
    days_back = st.selectbox("Time Range (days)", [7, 14, 30, 60, 90], index=2, key="cb_days")

try:
    df = get_cost_by_role(days_back=days_back)
except Exception as e:
    st.error(f"Error querying cost data: {e}")
    st.stop()

if df.empty:
    st.info("No query activity found for this period.")
    st.stop()

# Convert numeric columns
df["TOTAL_MINUTES"] = pd.to_numeric(df["TOTAL_MINUTES"], errors="coerce").fillna(0)
df["QUERY_COUNT"] = pd.to_numeric(df["QUERY_COUNT"], errors="coerce").fillna(0)
df["CLOUD_CREDITS"] = pd.to_numeric(df["CLOUD_CREDITS"], errors="coerce").fillna(0)

with col_f2:
    wh_list = sorted(df["WAREHOUSE_NAME"].dropna().unique().tolist())
    selected_wh = st.selectbox("Warehouse", ["All"] + wh_list, key="cb_wh")

filtered = df if selected_wh == "All" else df[df["WAREHOUSE_NAME"] == selected_wh]

# KPIs
with st.container(horizontal=True):
    st.metric("Roles Active", filtered["ROLE_NAME"].nunique(), border=True)
    st.metric("Total Query Minutes", f"{float(filtered['TOTAL_MINUTES'].sum()):.0f}", border=True)
    st.metric("Total Queries", int(filtered["QUERY_COUNT"].sum()), border=True)
    st.metric("Cloud Credits", f"{float(filtered['CLOUD_CREDITS'].sum()):.4f}", border=True)

# Cost allocation by role
st.subheader("Compute Allocation by Role")
role_totals = filtered.groupby("ROLE_NAME").agg(
    TOTAL_MINUTES=("TOTAL_MINUTES", "sum"),
    QUERY_COUNT=("QUERY_COUNT", "sum"),
    CLOUD_CREDITS=("CLOUD_CREDITS", "sum"),
).reset_index().sort_values("TOTAL_MINUTES", ascending=False)

# Percentage allocation
total_min = role_totals["TOTAL_MINUTES"].sum()
role_totals["PCT_OF_TOTAL"] = (role_totals["TOTAL_MINUTES"] / total_min * 100).round(1) if total_min > 0 else 0

col1, col2 = st.columns([2, 1])
with col1:
    with st.container(border=True):
        st.bar_chart(role_totals.head(15), x="ROLE_NAME", y="TOTAL_MINUTES")
with col2:
    with st.container(border=True):
        st.markdown("**% Allocation**")
        st.dataframe(
            role_totals[["ROLE_NAME", "PCT_OF_TOTAL", "QUERY_COUNT"]].head(15),
            hide_index=True, use_container_width=True,
        )

# By warehouse
st.divider()
st.subheader("Cost by Warehouse")
wh_totals = filtered.groupby("WAREHOUSE_NAME").agg(
    TOTAL_MINUTES=("TOTAL_MINUTES", "sum"),
    QUERY_COUNT=("QUERY_COUNT", "sum"),
    ROLES_USING=("ROLE_NAME", "nunique"),
).reset_index().sort_values("TOTAL_MINUTES", ascending=False)

with st.container(border=True):
    st.dataframe(wh_totals, hide_index=True, use_container_width=True)

# Full detail for export
st.divider()
st.subheader("Chargeback Detail")
st.caption("Use this data for internal billing. Download as CSV for finance teams.")

with st.container(border=True):
    st.dataframe(filtered, hide_index=True, use_container_width=True, height=400)

st.download_button(
    "Download Chargeback CSV",
    filtered.to_csv(index=False),
    file_name="chargeback_report.csv",
    mime="text/csv",
)
