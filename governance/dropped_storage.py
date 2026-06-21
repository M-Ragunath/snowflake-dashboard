# Dropped object storage — tables still consuming time travel/failsafe storage
import streamlit as st
from queries import get_dropped_objects_storage

st.title(":wastebasket: Dropped Object Storage")
st.caption("Dropped tables still consuming storage in time travel or failsafe windows before permanent deletion.")

try:
    df = get_dropped_objects_storage()
except Exception as e:
    st.error(f"Error querying dropped object storage: {e}")
    st.stop()

if df.empty:
    st.success("No dropped objects consuming storage. All clean!")
    st.stop()

# Filters
col_f1, _ = st.columns(2)
with col_f1:
    db_list = sorted(df["DATABASE_NAME"].dropna().unique().tolist())
    selected_db = st.selectbox("Database", ["All"] + db_list, key="drop_db")

filtered = df if selected_db == "All" else df[df["DATABASE_NAME"] == selected_db]

# KPIs
total_tt = float(filtered["TIME_TRAVEL_MB"].sum())
total_fs = float(filtered["FAILSAFE_MB"].sum())
total_wasted = total_tt + total_fs

with st.container(horizontal=True):
    st.metric("Dropped Objects", len(filtered), border=True)
    st.metric("Time Travel Storage", f"{total_tt:.2f} MB", border=True)
    st.metric("Failsafe Storage", f"{total_fs:.2f} MB", border=True)
    st.metric("Total Wasted Storage", f"{total_wasted:.2f} MB", border=True)

st.info("This storage will be automatically reclaimed after the time travel and failsafe windows expire (up to 8 days for permanent tables).")

# Detail
st.subheader("Dropped Objects Still Consuming Storage")
with st.container(border=True):
    st.dataframe(filtered, hide_index=True, use_container_width=True, height=400)

# By database
st.divider()
st.subheader("Storage by Database")
db_summary = filtered.groupby("DATABASE_NAME").agg(
    OBJECTS=("TABLE_NAME", "count"),
    TIME_TRAVEL_MB=("TIME_TRAVEL_MB", "sum"),
    FAILSAFE_MB=("FAILSAFE_MB", "sum"),
).reset_index().sort_values("TIME_TRAVEL_MB", ascending=False)
with st.container(border=True):
    st.dataframe(db_summary, hide_index=True, use_container_width=True)
