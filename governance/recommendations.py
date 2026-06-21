# Smart recommendations — prioritize which tables to classify next
import streamlit as st
from queries import get_recommendation_candidates

st.title(":bulb: Smart Recommendations")
st.caption("Prioritized list of unclassified tables based on access frequency and data volume.")

try:
    df = get_recommendation_candidates()
except Exception as e:
    st.error(f"Error querying recommendations: {e}")
    st.stop()

if df.empty:
    st.success("All tables are classified. Nothing to recommend!")
    st.stop()

# Filters
col_f1, col_f2 = st.columns(2)
with col_f1:
    db_list = sorted(df["DATABASE_NAME"].dropna().unique().tolist())
    selected_db = st.selectbox("Database", ["All"] + db_list, key="rec_db")
with col_f2:
    min_rows = st.number_input("Min Row Count", min_value=0, value=0, step=1000, key="rec_rows")

# Apply filters
filtered = df.copy()
if selected_db != "All":
    filtered = filtered[filtered["DATABASE_NAME"] == selected_db]
if "ROW_COUNT" in filtered.columns:
    filtered = filtered[filtered["ROW_COUNT"] >= min_rows]

st.markdown(
    "Tables are ranked by **access frequency** (last 30 days) and **row count**. "
    "High-access, large tables pose the greatest risk if they contain undetected sensitive data."
)

# KPIs
with st.container(horizontal=True):
    st.metric("Tables to Review", len(filtered), border=True)
    high_access = filtered[filtered["ACCESS_COUNT"] > 10] if "ACCESS_COUNT" in filtered.columns else filtered.head(0)
    st.metric("High-Access (>10 queries)", len(high_access), border=True)
    large_tables = filtered[filtered["ROW_COUNT"] > 10000] if "ROW_COUNT" in filtered.columns else filtered.head(0)
    st.metric("Large Tables (>10K rows)", len(large_tables), border=True)

# Priority tiers
st.divider()
st.subheader("Priority Tiers")

if "ACCESS_COUNT" in filtered.columns and "ROW_COUNT" in filtered.columns:
    critical = filtered[(filtered["ACCESS_COUNT"] > 10) & (filtered["ROW_COUNT"] > 10000)]
    high = filtered[(filtered["ACCESS_COUNT"] > 10) | (filtered["ROW_COUNT"] > 10000)]
    high = high[~high.index.isin(critical.index)]
    medium = filtered[~filtered.index.isin(critical.index) & ~filtered.index.isin(high.index)]

    if not critical.empty:
        st.error(f":rotating_light: **Critical** — {len(critical)} table(s): frequently accessed AND large")
        with st.container(border=True):
            st.dataframe(critical, hide_index=True, use_container_width=True)

    if not high.empty:
        st.warning(f":warning: **High** — {len(high)} table(s): frequently accessed OR large")
        with st.container(border=True):
            st.dataframe(high, hide_index=True, use_container_width=True)

    if not medium.empty:
        with st.expander(f"Medium — {len(medium)} table(s): lower access, smaller size"):
            st.dataframe(medium, hide_index=True, use_container_width=True)
else:
    with st.container(border=True):
        st.dataframe(filtered, hide_index=True, use_container_width=True, height=500)

# Chart
st.divider()
st.subheader("Access vs Size Distribution")
if "ACCESS_COUNT" in filtered.columns and "ROW_COUNT" in filtered.columns:
    chart_df = filtered[["TABLE_NAME", "ACCESS_COUNT", "ROW_COUNT"]].head(20)
    with st.container(border=True):
        st.scatter_chart(chart_df, x="ROW_COUNT", y="ACCESS_COUNT", size="ACCESS_COUNT")
