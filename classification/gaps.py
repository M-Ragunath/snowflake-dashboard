# Policy coverage gaps — sensitive columns without masking policies
import streamlit as st
from queries import get_unprotected_sensitive_columns

st.title(":rotating_light: Policy Coverage Gaps")
st.caption("Sensitive columns tagged by classification but NOT protected by a masking policy.")

try:
    df = get_unprotected_sensitive_columns()
except Exception as e:
    st.error(f"Error querying policy gaps: {e}")
    st.stop()

if df.empty:
    st.success("All sensitive columns are protected by masking policies. No gaps detected!")
    st.stop()

# Filters
col_f1, col_f2, col_f3 = st.columns(3)
with col_f1:
    db_list = sorted(df["DATABASE_NAME"].dropna().unique().tolist())
    selected_db = st.selectbox("Database", ["All"] + db_list, key="gaps_db")
with col_f2:
    tag_options = sorted(df["TAG_NAME"].dropna().unique().tolist())
    tag_filter = st.multiselect("Tag Type", tag_options, default=tag_options, key="gaps_tag")
with col_f3:
    schema_options = sorted(df["SCHEMA_NAME"].dropna().unique().tolist())
    selected_schema = st.selectbox("Schema", ["All"] + schema_options, key="gaps_schema")

# Apply filters
filtered = df.copy()
if selected_db != "All":
    filtered = filtered[filtered["DATABASE_NAME"] == selected_db]
if tag_filter:
    filtered = filtered[filtered["TAG_NAME"].isin(tag_filter)]
if selected_schema != "All":
    filtered = filtered[filtered["SCHEMA_NAME"] == selected_schema]

# KPIs
with st.container(horizontal=True):
    st.metric("Unprotected Columns", len(filtered), border=True)
    st.metric("Tables Affected", filtered["TABLE_NAME"].nunique(), border=True)
    st.metric("Databases Affected", filtered["DATABASE_NAME"].nunique(), border=True)
    pii_count = int((filtered["TAG_NAME"] == "PERSONAL_INFO").sum())
    st.metric("Exposed PII Columns", pii_count, border=True)

# Breakdown by tag type
st.subheader("Risk by Sensitivity Type")
tag_breakdown = filtered["TAG_NAME"].value_counts().reset_index()
tag_breakdown.columns = ["TAG_NAME", "COUNT"]

col1, col2 = st.columns([1, 2])
with col1:
    with st.container(border=True):
        st.dataframe(tag_breakdown, hide_index=True, use_container_width=True)
with col2:
    with st.container(border=True):
        st.bar_chart(tag_breakdown, x="TAG_NAME", y="COUNT", color="#FF4B4B")

# Detail table
st.divider()
st.subheader("Unprotected Column Detail")

with st.container(border=True):
    st.dataframe(filtered, hide_index=True, use_container_width=True, height=500)

st.divider()
st.markdown(
    "**Recommended action:** Attach masking policies to the `DATA_SENSITIVITY` or "
    "`PERSONAL_INFO` tags to automatically protect these columns."
)
