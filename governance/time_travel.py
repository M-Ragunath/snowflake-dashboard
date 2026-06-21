# Time travel governance — retention settings, storage costs, and policy compliance
import streamlit as st
from queries import get_time_travel_retention, get_time_travel_storage

st.title(":rewind: Time Travel Governance")
st.caption("Monitor retention periods, time travel storage costs, and failsafe usage across all tables.")

# Load data
try:
    retention_df = get_time_travel_retention()
    storage_df = get_time_travel_storage()
except Exception as e:
    st.error(f"Error querying time travel data: {e}")
    st.stop()

if retention_df.empty:
    st.info("No table retention data found.")
    st.stop()

# Filters
col_f1, col_f2, col_f3 = st.columns(3)
with col_f1:
    db_list = sorted(retention_df["DATABASE_NAME"].dropna().unique().tolist())
    selected_db = st.selectbox("Database", ["All"] + db_list, key="tt_db")
with col_f2:
    retention_options = sorted(retention_df["RETENTION_TIME"].dropna().unique().tolist())
    retention_filter = st.multiselect("Retention (days)", retention_options, default=retention_options, key="tt_ret")
with col_f3:
    min_size = st.number_input("Min Table Size (MB)", min_value=0.0, value=0.0, step=1.0, key="tt_size")

# Apply filters
filtered = retention_df.copy()
if selected_db != "All":
    filtered = filtered[filtered["DATABASE_NAME"] == selected_db]
if retention_filter:
    filtered = filtered[filtered["RETENTION_TIME"].isin(retention_filter)]
if "SIZE_MB" in filtered.columns:
    filtered = filtered[filtered["SIZE_MB"] >= min_size]

# KPIs
st.subheader("Retention Overview")
with st.container(horizontal=True):
    st.metric("Total Tables", len(filtered), border=True)
    zero_retention = filtered[filtered["RETENTION_TIME"] == 0]
    st.metric("No Time Travel (0 days)", len(zero_retention), border=True)
    default_retention = filtered[filtered["RETENTION_TIME"] == 1]
    st.metric("Default (1 day)", len(default_retention), border=True)
    extended = filtered[filtered["RETENTION_TIME"] > 1]
    st.metric("Extended (>1 day)", len(extended), border=True)

# Retention distribution
st.subheader("Retention Period Distribution")
ret_dist = filtered["RETENTION_TIME"].value_counts().reset_index()
ret_dist.columns = ["RETENTION_DAYS", "TABLE_COUNT"]
ret_dist = ret_dist.sort_values("RETENTION_DAYS")
with st.container(border=True):
    st.bar_chart(ret_dist, x="RETENTION_DAYS", y="TABLE_COUNT")

# Tables with no time travel — governance risk
if not zero_retention.empty:
    st.divider()
    st.subheader(":warning: Tables with No Time Travel (0 days)")
    st.caption("These tables cannot be recovered after accidental deletion or modification.")
    with st.container(border=True):
        st.dataframe(
            zero_retention[["DATABASE_NAME", "SCHEMA_NAME", "TABLE_NAME", "SIZE_MB", "ROW_COUNT"]],
            hide_index=True, use_container_width=True,
        )

# Extended retention tables — cost impact
if not extended.empty:
    st.divider()
    st.subheader(":moneybag: Extended Retention Tables (>1 day)")
    st.caption("Higher retention = more time travel storage cost. Ensure this is intentional.")
    with st.container(border=True):
        st.dataframe(
            extended[["DATABASE_NAME", "SCHEMA_NAME", "TABLE_NAME", "RETENTION_TIME", "SIZE_MB", "ROW_COUNT"]].sort_values("RETENTION_TIME", ascending=False),
            hide_index=True, use_container_width=True,
        )

# Storage breakdown
st.divider()
st.subheader("Time Travel & Failsafe Storage")

if not storage_df.empty:
    storage_filtered = storage_df.copy()
    if selected_db != "All":
        storage_filtered = storage_filtered[storage_filtered["DATABASE_NAME"] == selected_db]

    total_active = float(storage_filtered["ACTIVE_MB"].sum())
    total_tt = float(storage_filtered["TIME_TRAVEL_MB"].sum())
    total_fs = float(storage_filtered["FAILSAFE_MB"].sum())
    total_clone = float(storage_filtered["CLONE_MB"].sum())

    with st.container(horizontal=True):
        st.metric("Active Storage", f"{total_active:.2f} MB", border=True)
        st.metric("Time Travel Storage", f"{total_tt:.2f} MB", border=True)
        st.metric("Failsafe Storage", f"{total_fs:.2f} MB", border=True)
        st.metric("Clone Retained", f"{total_clone:.2f} MB", border=True)

    # Top tables by time travel storage
    top_tt = storage_filtered[storage_filtered["TIME_TRAVEL_MB"] > 0].sort_values("TIME_TRAVEL_MB", ascending=False).head(20)
    if not top_tt.empty:
        st.markdown("**Top Tables by Time Travel Storage**")
        with st.container(border=True):
            st.dataframe(top_tt, hide_index=True, use_container_width=True)

    # Top tables by failsafe
    top_fs = storage_filtered[storage_filtered["FAILSAFE_MB"] > 0].sort_values("FAILSAFE_MB", ascending=False).head(20)
    if not top_fs.empty:
        st.markdown("**Top Tables by Failsafe Storage**")
        with st.container(border=True):
            st.dataframe(top_fs, hide_index=True, use_container_width=True)
else:
    st.info("No storage metrics available.")

# Recommendations
st.divider()
st.subheader("Recommendations")
with st.container(border=True):
    st.markdown("""
    - **Tables with 0-day retention**: Consider setting at least 1 day for accidental recovery.
    - **Large tables with extended retention (>1 day)**: Review if the extra cost is justified.
    - **Failsafe (7 days, non-configurable)**: This is automatic for permanent tables. Use transient tables to avoid failsafe costs for staging data.
    - **Cost formula**: Time Travel Storage Cost = (data changed during retention window) × storage rate.
    """)

# Full detail
st.divider()
st.subheader("Full Table Retention Detail")
with st.container(border=True):
    st.dataframe(filtered, hide_index=True, use_container_width=True, height=400)
