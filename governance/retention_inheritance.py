# Retention policy inheritance — database vs table level retention settings
import streamlit as st
from queries import get_database_retention_settings, get_time_travel_retention

st.title(":inheritance: Retention Policy Inheritance")
st.caption("Compare database-level retention settings vs table-level overrides. Identify where tables inherit vs override.")

try:
    db_df = get_database_retention_settings()
    table_df = get_time_travel_retention()
except Exception as e:
    st.error(f"Error querying retention data: {e}")
    st.stop()

if db_df.empty:
    st.info("No database retention data found.")
    st.stop()

# Database-level settings
st.subheader("Database-Level Retention Settings")
with st.container(horizontal=True):
    st.metric("Databases", len(db_df), border=True)
    transient_dbs = db_df[db_df["IS_TRANSIENT"] == "YES"]
    st.metric("Transient Databases", len(transient_dbs), border=True)
    zero_ret_dbs = db_df[db_df["DB_RETENTION_DAYS"] == 0]
    st.metric("0-Day Retention DBs", len(zero_ret_dbs), border=True)

with st.container(border=True):
    st.dataframe(db_df, hide_index=True, use_container_width=True)

# Inheritance analysis
st.divider()
st.subheader("Table Override Analysis")
st.caption("Tables where retention differs from their parent database setting.")

if not table_df.empty:
    # Merge to compare
    merged = table_df.merge(
        db_df[["DATABASE_NAME", "DB_RETENTION_DAYS"]],
        on="DATABASE_NAME",
        how="left"
    )
    merged["OVERRIDES_DB"] = merged["RETENTION_TIME"] != merged["DB_RETENTION_DAYS"]

    overrides = merged[merged["OVERRIDES_DB"]]
    inherits = merged[~merged["OVERRIDES_DB"]]

    col_f1, col_f2 = st.columns(2)
    with col_f1:
        db_filter = st.selectbox("Database", ["All"] + sorted(merged["DATABASE_NAME"].unique().tolist()), key="ret_inh_db")

    filtered = merged if db_filter == "All" else merged[merged["DATABASE_NAME"] == db_filter]
    overrides_filtered = filtered[filtered["OVERRIDES_DB"]]

    with st.container(horizontal=True):
        st.metric("Total Tables", len(filtered), border=True)
        st.metric("Inheriting DB Setting", len(filtered[~filtered["OVERRIDES_DB"]]), border=True)
        st.metric("Overriding DB Setting", len(overrides_filtered), border=True)

    if not overrides_filtered.empty:
        st.warning(f"{len(overrides_filtered)} table(s) override their database retention setting.")
        with st.container(border=True):
            st.markdown("**Tables with Non-Inherited Retention**")
            st.dataframe(
                overrides_filtered[["DATABASE_NAME", "SCHEMA_NAME", "TABLE_NAME", "RETENTION_TIME", "DB_RETENTION_DAYS", "SIZE_MB"]],
                hide_index=True, use_container_width=True, height=400,
            )
    else:
        st.success("All tables inherit their database retention setting.")
