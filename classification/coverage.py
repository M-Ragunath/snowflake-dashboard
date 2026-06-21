# Tag coverage by database with schema and tag type filters
import streamlit as st
from queries import get_databases, get_sensitive_columns, get_table_classifications

st.title(":label: Tag Coverage by Database")

try:
    databases = get_databases()
except Exception as e:
    st.error(f"Error listing databases: {e}")
    st.stop()

if databases.empty:
    st.warning("No databases found in your account.")
    st.stop()

# Filters
col_f1, col_f2, col_f3 = st.columns(3)
with col_f1:
    selected_db = st.selectbox(
        "Database",
        databases["DATABASE_NAME"].tolist(),
        key="coverage_db_select",
    )
with col_f2:
    tag_type_filter = st.multiselect(
        "Tag Types",
        ["PERSONAL_INFO", "PCI_DATA", "DATA_SENSITIVITY"],
        default=["PERSONAL_INFO", "PCI_DATA", "DATA_SENSITIVITY"],
        key="coverage_tag_filter",
    )

if not selected_db:
    st.stop()

try:
    col_detail = get_sensitive_columns(selected_db)
    tbl_detail = get_table_classifications(selected_db)
except Exception as e:
    st.error(f"Error querying tags for {selected_db}: {e}")
    st.stop()

if col_detail.empty and tbl_detail.empty:
    st.info(
        f"No governance tags found in **{selected_db}**. "
        "It may not have been classified yet."
    )
    st.stop()

# Apply tag type filter
if not col_detail.empty:
    col_detail = col_detail[col_detail["TAG_NAME"].isin(tag_type_filter)]

# Schema filter (based on loaded data)
with col_f3:
    schema_options = sorted(col_detail["SCHEMA_NAME"].dropna().unique().tolist()) if not col_detail.empty else []
    selected_schema = st.selectbox("Schema", ["All"] + schema_options, key="coverage_schema")

if selected_schema != "All" and not col_detail.empty:
    col_detail = col_detail[col_detail["SCHEMA_NAME"] == selected_schema]
if selected_schema != "All" and not tbl_detail.empty:
    tbl_detail = tbl_detail[tbl_detail["SCHEMA_NAME"] == selected_schema]

if not col_detail.empty:
    with st.container(border=True):
        st.markdown(f"**Sensitive Column Inventory — {selected_db}**")
        st.dataframe(col_detail, hide_index=True, use_container_width=True, height=400)

    with st.container(horizontal=True):
        st.metric("Tables with Tags", col_detail["TABLE_NAME"].nunique(), border=True)
        st.metric("Columns Tagged", col_detail["COLUMN_NAME"].nunique(), border=True)
        st.metric("PII Columns", int((col_detail["TAG_NAME"] == "PERSONAL_INFO").sum()), border=True)
        st.metric("PCI Columns", int((col_detail["TAG_NAME"] == "PCI_DATA").sum()), border=True)

if not tbl_detail.empty:
    with st.container(border=True):
        st.markdown(f"**Table-Level Classifications — {selected_db}**")
        st.dataframe(tbl_detail, hide_index=True, use_container_width=True)
