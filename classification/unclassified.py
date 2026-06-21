# Unclassified tables gap analysis page
import streamlit as st
from datetime import date, timedelta
from queries import get_unclassified_tables

st.title(":warning: Unclassified Tables")
st.caption("Tables with no governance classification tags — potential coverage gaps.")

try:
    df = get_unclassified_tables()
except Exception as e:
    st.error(f"Error querying unclassified tables: {e}")
    st.stop()

if df.empty:
    st.success("All tables have classification tags. Full coverage achieved!")
    st.stop()

# Filters
col_f1, col_f2, col_f3 = st.columns(3)
with col_f1:
    db_list = sorted(df["DATABASE_NAME"].dropna().unique().tolist())
    selected_db = st.selectbox("Database", ["All"] + db_list, key="unclass_db")
with col_f2:
    table_type_filter = st.multiselect(
        "Table Type", df["TABLE_TYPE"].dropna().unique().tolist(),
        default=df["TABLE_TYPE"].dropna().unique().tolist(), key="unclass_type"
    )
with col_f3:
    created_after = st.date_input(
        "Created After",
        value=date.today() - timedelta(days=90),
        key="unclass_date",
    )

# Apply filters
filtered = df.copy()
if selected_db != "All":
    filtered = filtered[filtered["DATABASE_NAME"] == selected_db]
if table_type_filter:
    filtered = filtered[filtered["TABLE_TYPE"].isin(table_type_filter)]
if "CREATED" in filtered.columns:
    filtered = filtered[filtered["CREATED"].dt.date >= created_after]

# KPIs
with st.container(horizontal=True):
    st.metric("Unclassified Tables", len(filtered), border=True)
    st.metric("Databases Affected", filtered["DATABASE_NAME"].nunique(), border=True)
    total_rows = int(filtered["ROW_COUNT"].sum()) if "ROW_COUNT" in filtered.columns else 0
    st.metric("Total Rows at Risk", f"{total_rows:,}", border=True)

# Priority: tables with the most rows first
with st.container(border=True):
    st.markdown("**Unclassified Tables (sorted by row count)**")
    display_df = filtered.sort_values("ROW_COUNT", ascending=False, na_position="last")
    st.dataframe(display_df, hide_index=True, use_container_width=True, height=500)
