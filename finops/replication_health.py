# Replication and disaster recovery health monitoring
import streamlit as st
from queries import get_replication_usage

st.title(":arrows_counterclockwise: Replication & DR Health")
st.caption("Monitor database replication lag, credits, and data transfer for disaster recovery readiness.")

col_f1, _ = st.columns(2)
with col_f1:
    days_back = st.selectbox("Time Range (days)", [7, 14, 30, 60, 90], index=2, key="repl_days")

try:
    df = get_replication_usage(days_back=days_back)
except Exception as e:
    st.error(f"Error querying replication data: {e}")
    st.stop()

if df.empty:
    st.info(f"No replication activity in the last {days_back} days. Replication may not be configured.")
    st.stop()

# Filters
db_list = sorted(df["DATABASE_NAME"].dropna().unique().tolist())
selected_db = st.selectbox("Database", ["All"] + db_list, key="repl_db")

filtered = df if selected_db == "All" else df[df["DATABASE_NAME"] == selected_db]

# KPIs
total_credits = float(filtered["CREDITS_USED"].sum())
total_bytes = float(filtered["BYTES_TRANSFERRED"].sum())
total_gb = total_bytes / (1024**3)

with st.container(horizontal=True):
    st.metric("Replication Credits", f"{total_credits:.4f}", border=True)
    st.metric("Data Transferred", f"{total_gb:.3f} GB", border=True)
    st.metric("Replicated Databases", filtered["DATABASE_NAME"].nunique(), border=True)
    st.metric("Replication Events", len(filtered), border=True)

# Credit trend
st.subheader("Replication Credit Usage Over Time")
if "START_TIME" in filtered.columns:
    trend = filtered.copy()
    trend["REPL_DATE"] = trend["START_TIME"].dt.date
    daily = trend.groupby("REPL_DATE").agg(
        CREDITS=("CREDITS_USED", "sum"),
        GB_TRANSFERRED=("BYTES_TRANSFERRED", lambda x: x.sum() / (1024**3)),
    ).reset_index()

    with st.container(border=True):
        st.line_chart(daily, x="REPL_DATE", y="CREDITS")

    st.subheader("Data Transfer Volume")
    with st.container(border=True):
        st.area_chart(daily, x="REPL_DATE", y="GB_TRANSFERRED")

# Per-database summary
st.divider()
st.subheader("Per-Database Replication Summary")
db_summary = filtered.groupby("DATABASE_NAME").agg(
    TOTAL_CREDITS=("CREDITS_USED", "sum"),
    TOTAL_GB=("BYTES_TRANSFERRED", lambda x: x.sum() / (1024**3)),
    REPLICATION_EVENTS=("DATABASE_NAME", "count"),
    LAST_REPLICATION=("START_TIME", "max"),
).reset_index().sort_values("TOTAL_CREDITS", ascending=False)

with st.container(border=True):
    st.dataframe(db_summary, hide_index=True, use_container_width=True)

# Detail
st.divider()
st.subheader("Replication Event Detail")
with st.container(border=True):
    st.dataframe(filtered, hide_index=True, use_container_width=True, height=300)
