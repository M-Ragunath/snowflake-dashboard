# FinOps query cost analysis — expensive queries and optimization opportunities
import streamlit as st
from queries import get_expensive_queries

st.title(":zap: Query Cost Analysis")
st.caption("Identify the most expensive queries by execution time and data scanned.")

# Filters
col_f1, col_f2 = st.columns(2)
with col_f1:
    days_back = st.selectbox("Time Range (days)", [1, 3, 7, 14, 30], index=2, key="qcost_days")
with col_f2:
    limit = st.selectbox("Top N Queries", [25, 50, 100], index=1, key="qcost_limit")

try:
    df = get_expensive_queries(days_back=days_back, limit=limit)
except Exception as e:
    st.error(f"Error querying expensive queries: {e}")
    st.stop()

if df.empty:
    st.info("No query data found for this period.")
    st.stop()

# Additional filters
col_f3, col_f4 = st.columns(2)
with col_f3:
    wh_list = sorted(df["WAREHOUSE_NAME"].dropna().unique().tolist())
    selected_wh = st.selectbox("Warehouse", ["All"] + wh_list, key="qcost_wh")
with col_f4:
    user_list = sorted(df["USER_NAME"].dropna().unique().tolist())
    selected_user = st.selectbox("User", ["All"] + user_list, key="qcost_user")

filtered = df.copy()
if selected_wh != "All":
    filtered = filtered[filtered["WAREHOUSE_NAME"] == selected_wh]
if selected_user != "All":
    filtered = filtered[filtered["USER_NAME"] == selected_user]

# KPIs
with st.container(horizontal=True):
    st.metric("Queries Analyzed", len(filtered), border=True)
    st.metric("Total Elapsed (min)", f"{float(filtered['ELAPSED_SEC'].sum()) / 60:.1f}", border=True)
    st.metric("Total GB Scanned", f"{float(filtered['GB_SCANNED'].sum()):.2f}", border=True)
    avg_elapsed = float(filtered["ELAPSED_SEC"].mean())
    st.metric("Avg Elapsed (sec)", f"{avg_elapsed:.1f}", border=True)

# Top queries by elapsed time
st.subheader("Slowest Queries")
with st.container(border=True):
    display_cols = ["START_TIME", "USER_NAME", "WAREHOUSE_NAME", "ELAPSED_SEC", "GB_SCANNED", "ROWS_PRODUCED"]
    st.dataframe(filtered[display_cols].head(20), hide_index=True, use_container_width=True, height=400)

# Partition efficiency
st.divider()
st.subheader("Partition Scan Efficiency")
st.caption("Queries scanning a high % of total partitions may benefit from clustering keys.")

if "PARTITIONS_SCANNED" in filtered.columns and "PARTITIONS_TOTAL" in filtered.columns:
    eff = filtered.copy()
    eff["SCAN_PCT"] = (eff["PARTITIONS_SCANNED"] / eff["PARTITIONS_TOTAL"].replace(0, 1) * 100).round(1)
    full_scans = eff[eff["SCAN_PCT"] > 80]

    if not full_scans.empty:
        st.warning(f"{len(full_scans)} queries scanned >80% of partitions — consider clustering keys.")
        with st.container(border=True):
            st.dataframe(
                full_scans[["START_TIME", "USER_NAME", "WAREHOUSE_NAME", "ELAPSED_SEC", "SCAN_PCT", "PARTITIONS_SCANNED", "PARTITIONS_TOTAL"]].head(15),
                hide_index=True, use_container_width=True,
            )
    else:
        st.success("No full-scan queries detected in this period.")

# Query text detail
st.divider()
st.subheader("Query Text (Top 5 Slowest)")
for _, row in filtered.head(5).iterrows():
    with st.expander(f"{row['USER_NAME']} — {row['ELAPSED_SEC']:.1f}s — {row['START_TIME']}"):
        st.code(str(row["QUERY_TEXT"])[:2000], language="sql")
