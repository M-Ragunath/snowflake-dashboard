# Compliance report export — generate downloadable governance report
import streamlit as st
import pandas as pd
from datetime import datetime
from queries import (
    get_tag_summary,
    get_unclassified_tables,
    get_unprotected_sensitive_columns,
    get_masking_policy_refs,
    get_classification_freshness,
)

st.title(":page_facing_up: Compliance Report Export")
st.caption("Generate a downloadable governance compliance report for auditors.")

st.info("Click **Generate Report** to compile all governance data into a downloadable CSV bundle.")

if st.button("Generate Report", type="primary"):
    with st.spinner("Compiling governance data..."):
        try:
            tag_summary = get_tag_summary()
            unclassified = get_unclassified_tables()
            unprotected = get_unprotected_sensitive_columns()
            masking = get_masking_policy_refs()
            freshness = get_classification_freshness()
        except Exception as e:
            st.error(f"Error compiling report: {e}")
            st.stop()

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # Summary stats
    st.subheader("Report Summary")
    st.markdown(f"**Generated:** {timestamp}")

    with st.container(horizontal=True):
        st.metric("Tags Applied", len(tag_summary) if not tag_summary.empty else 0, border=True)
        st.metric("Unclassified Tables", len(unclassified) if not unclassified.empty else 0, border=True)
        st.metric("Unprotected Columns", len(unprotected) if not unprotected.empty else 0, border=True)
        st.metric("Masking Policies Active", masking["POLICY_NAME"].nunique() if not masking.empty else 0, border=True)

    # Compliance score
    total_sensitive = len(tag_summary) if not tag_summary.empty else 0
    total_unprotected = len(unprotected) if not unprotected.empty else 0
    total_unclassified = len(unclassified) if not unclassified.empty else 0

    if total_sensitive > 0:
        protection_pct = max(0, 100 - (total_unprotected / max(total_sensitive, 1)) * 100)
    else:
        protection_pct = 0

    st.divider()
    st.subheader("Governance Score")
    st.progress(int(protection_pct) / 100)
    st.markdown(f"**{protection_pct:.0f}%** of sensitive data is protected by masking policies.")

    # Downloadable CSVs
    st.divider()
    st.subheader("Download Report Data")

    col1, col2 = st.columns(2)
    with col1:
        if not tag_summary.empty:
            st.download_button(
                "Download Tag Summary",
                tag_summary.to_csv(index=False),
                file_name=f"tag_summary_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv",
            )
        if not unclassified.empty:
            st.download_button(
                "Download Unclassified Tables",
                unclassified.to_csv(index=False),
                file_name=f"unclassified_tables_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv",
            )
        if not freshness.empty:
            st.download_button(
                "Download Freshness Report",
                freshness.to_csv(index=False),
                file_name=f"freshness_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv",
            )

    with col2:
        if not unprotected.empty:
            st.download_button(
                "Download Unprotected Columns",
                unprotected.to_csv(index=False),
                file_name=f"unprotected_columns_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv",
            )
        if not masking.empty:
            st.download_button(
                "Download Masking Policies",
                masking.to_csv(index=False),
                file_name=f"masking_policies_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv",
            )

    # Full combined report
    st.divider()
    report_sections = []
    if not tag_summary.empty:
        section = tag_summary.copy()
        section.insert(0, "SECTION", "TAG_SUMMARY")
        report_sections.append(section)
    if not unclassified.empty:
        section = unclassified.copy()
        section.insert(0, "SECTION", "UNCLASSIFIED_TABLES")
        report_sections.append(section)
    if not unprotected.empty:
        section = unprotected.copy()
        section.insert(0, "SECTION", "UNPROTECTED_COLUMNS")
        report_sections.append(section)

    if report_sections:
        full_report = pd.concat(report_sections, ignore_index=True)
        st.download_button(
            ":inbox_tray: Download Full Compliance Report",
            full_report.to_csv(index=False),
            file_name=f"compliance_report_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv",
            type="primary",
        )
