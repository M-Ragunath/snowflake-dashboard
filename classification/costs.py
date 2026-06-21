# Cost analysis with date range and database filters
import streamlit as st
from datetime import date, timedelta
from queries import get_classification_costs, get_classification_runs

st.title(":bar_chart: Auto-Classification Cost Analysis")

# --- Daily credit costs ---
st.subheader("Daily Credit Usage")

try:
    costs_df = get_classification_costs()
except Exception as e:
    st.error(f"Error querying cost data: {e}")
    costs_df = None

if costs_df is None or costs_df.empty:
    st.info(
        "No auto-classification costs recorded yet. "
        "Costs appear after classification runs complete (up to 2hr latency)."
    )
else:
    # Date range filter for costs
    col_f1, col_f2 = st.columns(2)
    with col_f1:
        cost_date_from = st.date_input(
            "From", value=date.today() - timedelta(days=30), key="cost_date_from"
        )
    with col_f2:
        cost_date_to = st.date_input("To", value=date.today(), key="cost_date_to")

    # Apply date filter
    filtered_costs = costs_df.copy()
    if "USAGE_DATE" in filtered_costs.columns:
        filtered_costs["USAGE_DATE"] = filtered_costs["USAGE_DATE"].astype(str).str.strip('"')
        filtered_costs = filtered_costs[
            (filtered_costs["USAGE_DATE"] >= str(cost_date_from))
            & (filtered_costs["USAGE_DATE"] <= str(cost_date_to))
        ]

    total_credits = float(filtered_costs["CREDITS_USED"].sum())
    avg_daily = float(filtered_costs["CREDITS_USED"].mean()) if not filtered_costs.empty else 0

    with st.container(horizontal=True):
        st.metric("Total Credits Used", f"{total_credits:.4f}", border=True)
        st.metric("Avg Daily Cost", f"{avg_daily:.4f} credits", border=True)
        st.metric("Days Tracked", len(filtered_costs), border=True)

    with st.container(border=True):
        st.markdown("**Daily Classification Credits**")
        chart_data = filtered_costs[["USAGE_DATE", "CREDITS_USED"]].copy()
        chart_data = chart_data.sort_values("USAGE_DATE")
        st.bar_chart(chart_data, x="USAGE_DATE", y="CREDITS_USED")

    with st.container(border=True):
        st.markdown("**Cost Detail**")
        st.dataframe(filtered_costs, hide_index=True, use_container_width=True)

# --- Per-database classification runs ---
st.divider()
st.subheader("Classification Runs per Database")

try:
    runs_df = get_classification_runs()
except Exception:
    runs_df = None

if runs_df is None or runs_df.empty:
    st.info(
        "No classification run history available yet. "
        "DATA_CLASSIFICATION_LATEST populates after auto-classification runs."
    )
else:
    # Filters for runs
    col_r1, col_r2 = st.columns(2)
    with col_r1:
        db_list = sorted(runs_df["DATABASE_NAME"].dropna().unique().tolist())
        selected_db = st.selectbox("Database", ["All"] + db_list, key="cost_db_filter")
    with col_r2:
        status_options = sorted(runs_df["STATUS"].dropna().unique().tolist()) if "STATUS" in runs_df.columns else []
        status_filter = st.multiselect("Status", status_options, default=status_options, key="cost_status")

    filtered = runs_df.copy()
    if selected_db != "All":
        filtered = filtered[filtered["DATABASE_NAME"] == selected_db]
    if "STATUS" in filtered.columns and status_filter:
        filtered = filtered[filtered["STATUS"].isin(status_filter)]

    # Summary by database
    db_summary = (
        filtered.groupby("DATABASE_NAME")
        .agg(
            TABLES_CLASSIFIED=("TABLE_NAME", "nunique"),
            TOTAL_RUNS=("TABLE_NAME", "count"),
            LAST_RUN=("CLASSIFICATION_RUN_START_TIME", "max"),
        )
        .reset_index()
        .sort_values("LAST_RUN", ascending=False)
    )

    with st.container(border=True):
        st.markdown("**Classification Summary by Database**")
        st.dataframe(db_summary, hide_index=True, use_container_width=True)

    with st.container(border=True):
        st.markdown("**Run Detail**")
        st.dataframe(
            filtered[["DATABASE_NAME", "SCHEMA_NAME", "TABLE_NAME",
                       "CLASSIFICATION_RUN_START_TIME", "CLASSIFICATION_RUN_END_TIME"]],
            hide_index=True,
            use_container_width=True,
            height=400,
        )
