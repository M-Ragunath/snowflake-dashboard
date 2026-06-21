# Governance lineage map — visual flow from tables to tags to policies to roles
import streamlit as st
from queries import get_sensitive_columns, get_masking_policy_refs, get_grants_on_sensitive_tables, get_databases

st.title(":linked_paperclips: Governance Lineage Map")
st.caption("Trace the governance chain: Table → Classification Tags → Masking Policies → Protected Roles")

try:
    databases = get_databases()
except Exception as e:
    st.error(f"Error listing databases: {e}")
    st.stop()

if databases.empty:
    st.warning("No databases found.")
    st.stop()

selected_db = st.selectbox("Select Database", databases["DATABASE_NAME"].tolist(), key="lineage_db")

if not selected_db:
    st.stop()

try:
    col_tags = get_sensitive_columns(selected_db)
    masking = get_masking_policy_refs()
    grants = get_grants_on_sensitive_tables()
except Exception as e:
    st.error(f"Error loading lineage data: {e}")
    st.stop()

# Filter to selected database
masking_db = masking[masking["DATABASE_NAME"] == selected_db] if not masking.empty else masking
grants_db = grants[grants["DATABASE_NAME"] == selected_db] if not grants.empty else grants

# Build lineage per table
if col_tags.empty:
    st.info(f"No sensitive columns found in **{selected_db}**.")
    st.stop()

tables_with_tags = col_tags["TABLE_NAME"].unique().tolist()
selected_table = st.selectbox("Select Table", sorted(tables_with_tags), key="lineage_tbl")

st.divider()

# Layer 1: Classification Tags
table_tags = col_tags[col_tags["TABLE_NAME"] == selected_table]
st.subheader(f"1. Classification Tags — {selected_db}.*.{selected_table}")
with st.container(border=True):
    if table_tags.empty:
        st.caption("No tags found.")
    else:
        st.dataframe(
            table_tags[["COLUMN_NAME", "TAG_NAME", "TAG_VALUE"]],
            hide_index=True, use_container_width=True,
        )

# Layer 2: Masking Policies
st.subheader("2. Masking Policies Applied")
table_masking = masking_db[masking_db["TABLE_NAME"] == selected_table] if not masking_db.empty else masking_db
with st.container(border=True):
    if table_masking.empty:
        st.warning("No masking policies attached to this table.")
    else:
        st.dataframe(
            table_masking[["COLUMN_NAME", "POLICY_NAME", "TAG_NAME"]],
            hide_index=True, use_container_width=True,
        )

# Layer 3: Roles with Access
st.subheader("3. Roles with Access")
table_grants = grants_db[grants_db["TABLE_NAME"] == selected_table] if not grants_db.empty else grants_db
with st.container(border=True):
    if table_grants.empty:
        st.caption("No privilege grants found for this table.")
    else:
        st.dataframe(
            table_grants[["ROLE_NAME", "PRIVILEGE"]],
            hide_index=True, use_container_width=True,
        )

# Visual summary
st.divider()
st.subheader("Governance Chain Summary")

tagged_cols = len(table_tags) if not table_tags.empty else 0
masked_cols = len(table_masking) if not table_masking.empty else 0
role_count = table_grants["ROLE_NAME"].nunique() if not table_grants.empty else 0

col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("Sensitive Columns", tagged_cols, border=True)
with col2:
    st.metric("Masked Columns", masked_cols, border=True)
with col3:
    unmasked = tagged_cols - masked_cols
    st.metric("Unmasked (Gap)", max(0, unmasked), border=True)
with col4:
    st.metric("Roles with Access", role_count, border=True)

if unmasked > 0:
    st.warning(f"{unmasked} sensitive column(s) on this table are NOT protected by masking policies.")
elif tagged_cols > 0:
    st.success("All sensitive columns on this table are masked.")
