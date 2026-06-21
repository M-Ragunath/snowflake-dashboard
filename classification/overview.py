# Overview page with tag type filter
import streamlit as st
from queries import get_tag_summary, clear_all_caches

st.title(":shield: Auto-Classification Overview")

# Filters
col_f1, col_f2 = st.columns([1, 1])
with col_f1:
    if st.button("Refresh Data", type="secondary"):
        clear_all_caches()
        st.rerun()
with col_f2:
    tag_filter = st.multiselect(
        "Filter by Tag Type",
        ["PERSONAL_INFO", "PCI_DATA", "DATA_SENSITIVITY", "INFORMATION_CLASSIFICATION", "DATA_SUBJECT"],
        default=["PERSONAL_INFO", "PCI_DATA", "DATA_SENSITIVITY", "INFORMATION_CLASSIFICATION", "DATA_SUBJECT"],
        key="overview_tag_filter",
    )

try:
    tag_summary = get_tag_summary()
except Exception as e:
    st.error(f"Error querying tag references: {e}")
    st.stop()

if tag_summary.empty:
    st.info(
        "No governance tags found. Run the Auto-Classification notebook first "
        "to classify your data."
    )
    st.stop()

# Apply tag filter
tag_summary = tag_summary[tag_summary["TAG_NAME"].isin(tag_filter)]

col_tags = tag_summary[
    tag_summary["TAG_NAME"].isin(["PERSONAL_INFO", "PCI_DATA", "DATA_SENSITIVITY"])
]
tbl_tags = tag_summary[
    tag_summary["TAG_NAME"].isin(["INFORMATION_CLASSIFICATION", "DATA_SUBJECT"])
]

# KPI metrics
with st.container(horizontal=True):
    st.metric(
        "PII Columns",
        int(col_tags[col_tags["TAG_NAME"] == "PERSONAL_INFO"]["COLUMN_COUNT"].sum()),
        border=True,
    )
    st.metric(
        "PCI Columns",
        int(col_tags[col_tags["TAG_NAME"] == "PCI_DATA"]["COLUMN_COUNT"].sum()),
        border=True,
    )
    st.metric(
        "Sensitive Columns",
        int(col_tags[col_tags["TAG_NAME"] == "DATA_SENSITIVITY"]["COLUMN_COUNT"].sum()),
        border=True,
    )
    st.metric(
        "Classified Tables",
        int(tbl_tags[tbl_tags["TAG_NAME"] == "INFORMATION_CLASSIFICATION"]["TABLE_COUNT"].sum()),
        border=True,
    )

# Detail tables
col1, col2 = st.columns(2)
with col1:
    with st.container(border=True):
        st.markdown("**Column-Level Tags**")
        if not col_tags.empty:
            st.dataframe(
                col_tags[["TAG_NAME", "TAG_VALUE", "TABLE_COUNT", "COLUMN_COUNT"]],
                hide_index=True,
                use_container_width=True,
            )
        else:
            st.caption("No column-level tags found")

with col2:
    with st.container(border=True):
        st.markdown("**Table-Level Tags**")
        if not tbl_tags.empty:
            st.dataframe(
                tbl_tags[["TAG_NAME", "TAG_VALUE", "TABLE_COUNT"]],
                hide_index=True,
                use_container_width=True,
            )
        else:
            st.caption("No table-level tags found")
