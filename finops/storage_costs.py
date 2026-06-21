# FinOps storage costs — account and database-level storage trends
import streamlit as st
from queries import get_storage_usage, get_database_storage

st.title(":floppy_disk: Storage Costs")
st.caption("Track storage growth across your account and per-database.")

# Account-level storage
st.subheader("Account Storage Trend (90 days)")
try:
    storage_df = get_storage_usage()
except Exception as e:
    st.error(f"Error querying storage: {e}")
    storage_df = None

if storage_df is not None and not storage_df.empty:
    latest = storage_df.iloc[0]
    with st.container(horizontal=True):
        st.metric("Database Storage", f"{float(latest['STORAGE_TB']):.4f} TB", border=True)
        st.metric("Stage Storage", f"{float(latest['STAGE_TB']):.4f} TB", border=True)
        st.metric("Failsafe Storage", f"{float(latest['FAILSAFE_TB']):.4f} TB", border=True)
        total = float(latest["STORAGE_TB"]) + float(latest["STAGE_TB"]) + float(latest["FAILSAFE_TB"])
        st.metric("Total", f"{total:.4f} TB", border=True)

    chart_data = storage_df.sort_values("USAGE_DATE")
    with st.container(border=True):
        st.area_chart(chart_data, x="USAGE_DATE", y=["STORAGE_TB", "STAGE_TB", "FAILSAFE_TB"])
else:
    st.info("No account storage data available.")

# Database-level storage
st.divider()
st.subheader("Storage by Database (30 days)")

try:
    db_storage = get_database_storage()
except Exception as e:
    st.error(f"Error querying database storage: {e}")
    db_storage = None

if db_storage is not None and not db_storage.empty:
    # Filter
    db_list = sorted(db_storage["DATABASE_NAME"].dropna().unique().tolist())
    selected_db = st.selectbox("Database", ["All"] + db_list, key="storage_db")

    filtered = db_storage if selected_db == "All" else db_storage[db_storage["DATABASE_NAME"] == selected_db]

    # Latest snapshot per database
    latest_per_db = filtered.sort_values("USAGE_DATE", ascending=False).drop_duplicates("DATABASE_NAME")
    latest_per_db = latest_per_db.sort_values("DATABASE_TB", ascending=False)

    with st.container(border=True):
        st.markdown("**Current Database Sizes**")
        st.bar_chart(latest_per_db, x="DATABASE_NAME", y="DATABASE_TB")

    with st.container(border=True):
        st.markdown("**Database Storage Detail**")
        st.dataframe(latest_per_db[["DATABASE_NAME", "DATABASE_TB", "FAILSAFE_TB"]],
                     hide_index=True, use_container_width=True)
else:
    st.info("No database storage data available.")
