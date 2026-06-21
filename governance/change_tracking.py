# Change tracking audit — tables with CHANGE_TRACKING enabled
import streamlit as st
from queries import get_change_tracking_tables

st.title(":track_next: Change Tracking Audit")
st.caption("Tables with CHANGE_TRACKING enabled — adds storage overhead but enables streams.")

try:
    df = get_change_tracking_tables()
except Exception as e:
    st.error(f"Error querying change tracking data: {e}")
    st.stop()

if df.empty:
    st.info("No tables with change tracking enabled.")
    st.stop()

col_f1, _ = st.columns(2)
with col_f1:
    db_list = sorted(df["DATABASE_NAME"].dropna().unique().tolist())
    selected_db = st.selectbox("Database", ["All"] + db_list, key="ct_db")

filtered = df if selected_db == "All" else df[df["DATABASE_NAME"] == selected_db]

with st.container(horizontal=True):
    st.metric("Tables with Change Tracking", len(filtered), border=True)
    st.metric("Total Size (MB)", f"{float(filtered['SIZE_MB'].sum()):.2f}", border=True)
    st.metric("Databases", filtered["DATABASE_NAME"].nunique(), border=True)

st.subheader("Change Tracking Tables")
with st.container(border=True):
    st.dataframe(filtered, hide_index=True, use_container_width=True, height=400)
