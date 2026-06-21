# Materialized views and dynamic table health monitoring
import streamlit as st
from queries import get_materialized_views, get_dynamic_tables

st.title(":gear: Materialized Views & Dynamic Tables")
st.caption("Monitor materialized views and dynamic tables — refresh state, lag, and scheduling.")

# Materialized Views
st.subheader("Materialized Views")
try:
    mv_df = get_materialized_views()
except Exception as e:
    st.error(f"Error querying materialized views: {e}")
    mv_df = None

if mv_df is not None and not mv_df.empty:
    col_f1, _ = st.columns(2)
    with col_f1:
        db_list = sorted(mv_df["DATABASE_NAME"].dropna().unique().tolist())
        selected_db = st.selectbox("Database (MVs)", ["All"] + db_list, key="mv_db")
    filtered_mv = mv_df if selected_db == "All" else mv_df[mv_df["DATABASE_NAME"] == selected_db]
    with st.container(horizontal=True):
        st.metric("Materialized Views", len(filtered_mv), border=True)
        secure = filtered_mv[filtered_mv["IS_SECURE"] == "YES"]
        st.metric("Secure MVs", len(secure), border=True)
    with st.container(border=True):
        st.dataframe(filtered_mv, hide_index=True, use_container_width=True, height=300)
else:
    st.info("No materialized views found.")

# Dynamic Tables
st.divider()
st.subheader("Dynamic Tables")
try:
    dt_df = get_dynamic_tables()
except Exception as e:
    st.error(f"Error querying dynamic tables: {e}")
    dt_df = None

if dt_df is not None and not dt_df.empty:
    col_f2, col_f3 = st.columns(2)
    with col_f2:
        dt_db_list = sorted(dt_df["DATABASE_NAME"].dropna().unique().tolist())
        selected_dt_db = st.selectbox("Database (DTs)", ["All"] + dt_db_list, key="dt_db")
    with col_f3:
        state_options = sorted(dt_df["SCHEDULING_STATE"].dropna().unique().tolist())
        state_filter = st.multiselect("Scheduling State", state_options, default=state_options, key="dt_state")

    filtered_dt = dt_df.copy()
    if selected_dt_db != "All":
        filtered_dt = filtered_dt[filtered_dt["DATABASE_NAME"] == selected_dt_db]
    filtered_dt = filtered_dt[filtered_dt["SCHEDULING_STATE"].isin(state_filter)]

    with st.container(horizontal=True):
        st.metric("Dynamic Tables", len(filtered_dt), border=True)
        active = filtered_dt[filtered_dt["SCHEDULING_STATE"] == "ACTIVE"]
        st.metric("Active", len(active), border=True)
        suspended = filtered_dt[filtered_dt["SCHEDULING_STATE"] != "ACTIVE"]
        st.metric("Suspended/Other", len(suspended), border=True)

    with st.container(border=True):
        st.dataframe(filtered_dt, hide_index=True, use_container_width=True, height=300)
else:
    st.info("No dynamic tables found.")
