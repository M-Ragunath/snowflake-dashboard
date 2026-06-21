# Transient table audit — tables without failsafe protection
import streamlit as st
from queries import get_transient_tables

st.title(":zap: Transient Table Audit")
st.caption("Transient tables skip failsafe (saves cost) but have no DR protection beyond time travel.")

try:
    df = get_transient_tables()
except Exception as e:
    st.error(f"Error querying table data: {e}")
    st.stop()

if df.empty:
    st.info("No table data found.")
    st.stop()

# Filters
col_f1, col_f2 = st.columns(2)
with col_f1:
    db_list = sorted(df["DATABASE_NAME"].dropna().unique().tolist())
    selected_db = st.selectbox("Database", ["All"] + db_list, key="trans_db")
with col_f2:
    show_type = st.radio("Show", ["All", "Transient Only", "Permanent Only"], horizontal=True, key="trans_type")

filtered = df.copy()
if selected_db != "All":
    filtered = filtered[filtered["DATABASE_NAME"] == selected_db]
if show_type == "Transient Only":
    filtered = filtered[filtered["IS_TRANSIENT"] == "YES"]
elif show_type == "Permanent Only":
    filtered = filtered[filtered["IS_TRANSIENT"] == "NO"]

# KPIs
transient = filtered[filtered["IS_TRANSIENT"] == "YES"]
permanent = filtered[filtered["IS_TRANSIENT"] == "NO"]

with st.container(horizontal=True):
    st.metric("Total Tables", len(filtered), border=True)
    st.metric("Transient (no failsafe)", len(transient), border=True)
    st.metric("Permanent (with failsafe)", len(permanent), border=True)
    transient_pct = (len(transient) / max(len(filtered), 1)) * 100
    st.metric("Transient %", f"{transient_pct:.1f}%", border=True)

# Size comparison
st.subheader("Storage by Table Type")
col1, col2 = st.columns(2)
with col1:
    with st.container(border=True):
        st.markdown("**Transient Tables**")
        if not transient.empty:
            st.metric("Total Size", f"{float(transient['SIZE_MB'].sum()):.2f} MB")
            st.metric("Tables", len(transient))
        else:
            st.caption("None found")
with col2:
    with st.container(border=True):
        st.markdown("**Permanent Tables**")
        if not permanent.empty:
            st.metric("Total Size", f"{float(permanent['SIZE_MB'].sum()):.2f} MB")
            st.metric("Tables", len(permanent))
        else:
            st.caption("None found")

# Large transient tables (risk)
if not transient.empty:
    st.divider()
    st.subheader(":warning: Large Transient Tables")
    st.caption("Large transient tables have no failsafe — data loss is permanent after retention window.")
    large_transient = transient.sort_values("SIZE_MB", ascending=False).head(20)
    with st.container(border=True):
        st.dataframe(large_transient, hide_index=True, use_container_width=True)

# Full detail
st.divider()
st.subheader("Full Table Detail")
with st.container(border=True):
    st.dataframe(filtered, hide_index=True, use_container_width=True, height=400)
