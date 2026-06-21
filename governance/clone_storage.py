# Clone storage tracking — copy-on-write retained bytes from cloned objects
import streamlit as st
from queries import get_clone_storage

st.title(":copy: Clone Storage Tracking")
st.caption("Monitor storage retained for cloned tables (copy-on-write overhead).")

try:
    df = get_clone_storage()
except Exception as e:
    st.error(f"Error querying clone storage: {e}")
    st.stop()

if df.empty:
    st.info("No clone-retained storage found. No active clones are consuming extra storage.")
    st.stop()

# Filters
col_f1, _ = st.columns(2)
with col_f1:
    db_list = sorted(df["DATABASE_NAME"].dropna().unique().tolist())
    selected_db = st.selectbox("Database", ["All"] + db_list, key="clone_db")

filtered = df if selected_db == "All" else df[df["DATABASE_NAME"] == selected_db]

# KPIs
total_clone = float(filtered["CLONE_RETAINED_MB"].sum())
total_active = float(filtered["ACTIVE_MB"].sum())
clone_ratio = (total_clone / max(total_active, 0.001)) * 100

with st.container(horizontal=True):
    st.metric("Tables with Clone Storage", len(filtered), border=True)
    st.metric("Clone Retained Storage", f"{total_clone:.2f} MB", border=True)
    st.metric("Active Storage", f"{total_active:.2f} MB", border=True)
    st.metric("Clone Overhead Ratio", f"{clone_ratio:.1f}%", border=True)

st.caption("Clone-retained storage is data that can't be purged from the source because a clone still references it.")

# Top tables
st.subheader("Top Tables by Clone Retained Storage")
with st.container(border=True):
    st.dataframe(filtered.head(50), hide_index=True, use_container_width=True, height=400)

# By database
st.divider()
st.subheader("Clone Storage by Database")
db_summary = filtered.groupby("DATABASE_NAME").agg(
    TABLES=("TABLE_NAME", "count"),
    CLONE_RETAINED_MB=("CLONE_RETAINED_MB", "sum"),
    ACTIVE_MB=("ACTIVE_MB", "sum"),
).reset_index().sort_values("CLONE_RETAINED_MB", ascending=False)
with st.container(border=True):
    st.bar_chart(db_summary, x="DATABASE_NAME", y="CLONE_RETAINED_MB")
with st.container(border=True):
    st.dataframe(db_summary, hide_index=True, use_container_width=True)
