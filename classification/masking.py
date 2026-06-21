# Masking policy enforcement with database and policy filters
import streamlit as st
from queries import get_masking_policy_refs

st.title(":lock: Masking Policy Enforcement")

try:
    masking_df = get_masking_policy_refs()
except Exception as e:
    st.error(f"Error querying policy references: {e}")
    st.stop()

if masking_df.empty:
    st.info(
        "No tag-based masking policies detected. "
        "Attach masking policies to the DATA_SENSITIVITY tag to see enforcement here."
    )
    st.stop()

# Filters
col_f1, col_f2, col_f3 = st.columns(3)
with col_f1:
    db_list = sorted(masking_df["DATABASE_NAME"].dropna().unique().tolist())
    selected_db = st.selectbox("Database", ["All"] + db_list, key="mask_db_filter")
with col_f2:
    policy_list = sorted(masking_df["POLICY_NAME"].dropna().unique().tolist())
    selected_policy = st.selectbox("Policy", ["All"] + policy_list, key="mask_policy")
with col_f3:
    schema_list = sorted(masking_df["SCHEMA_NAME"].dropna().unique().tolist())
    selected_schema = st.selectbox("Schema", ["All"] + schema_list, key="mask_schema")

# Apply filters
filtered = masking_df.copy()
if selected_db != "All":
    filtered = filtered[filtered["DATABASE_NAME"] == selected_db]
if selected_policy != "All":
    filtered = filtered[filtered["POLICY_NAME"] == selected_policy]
if selected_schema != "All":
    filtered = filtered[filtered["SCHEMA_NAME"] == selected_schema]

# KPIs
with st.container(horizontal=True):
    st.metric("Policies Active", filtered["POLICY_NAME"].nunique(), border=True)
    st.metric("Columns Protected", len(filtered), border=True)
    st.metric("Tables Affected", filtered["TABLE_NAME"].nunique(), border=True)
    st.metric("Databases Covered", filtered["DATABASE_NAME"].nunique(), border=True)

with st.container(border=True):
    st.markdown("**Protected Columns (via Tag-Based Masking)**")
    st.dataframe(filtered, hide_index=True, use_container_width=True, height=400)
