# Classification freshness and staleness monitoring page
import streamlit as st
from queries import get_classification_freshness

st.title(":clock3: Classification Freshness")
st.caption("How recent are your classification results? Stale classifications may miss new sensitive data.")

try:
    df = get_classification_freshness()
except Exception as e:
    st.error(f"Error querying classification freshness: {e}")
    st.stop()

if df.empty:
    st.info("No classification history found. Run classification on your tables first.")
    st.stop()

# Filters
col_f1, col_f2, col_f3 = st.columns(3)
with col_f1:
    db_list = sorted(df["DATABASE_NAME"].dropna().unique().tolist())
    selected_db = st.selectbox("Database", ["All"] + db_list, key="fresh_db")
with col_f2:
    status_options = sorted(df["STATUS"].dropna().unique().tolist())
    status_filter = st.multiselect("Status", status_options, default=status_options, key="fresh_status")
with col_f3:
    trigger_options = sorted(df["TRIGGER_TYPE"].dropna().unique().tolist())
    trigger_filter = st.multiselect("Trigger Type", trigger_options, default=trigger_options, key="fresh_trigger")

# Apply filters
filtered = df.copy()
if selected_db != "All":
    filtered = filtered[filtered["DATABASE_NAME"] == selected_db]
filtered = filtered[filtered["STATUS"].isin(status_filter)]
filtered = filtered[filtered["TRIGGER_TYPE"].isin(trigger_filter)]

# Freshness buckets
fresh = filtered[filtered["DAYS_SINCE_CLASSIFIED"] <= 7] if "DAYS_SINCE_CLASSIFIED" in filtered.columns else filtered.head(0)
stale = filtered[(filtered["DAYS_SINCE_CLASSIFIED"] > 7) & (filtered["DAYS_SINCE_CLASSIFIED"] <= 30)]
very_stale = filtered[filtered["DAYS_SINCE_CLASSIFIED"] > 30]

with st.container(horizontal=True):
    st.metric("Fresh (≤7 days)", len(fresh), border=True)
    st.metric("Stale (8–30 days)", len(stale), border=True)
    st.metric("Very Stale (>30 days)", len(very_stale), border=True)
    st.metric("Total Classified", len(filtered), border=True)

# Status breakdown
status_counts = filtered["STATUS"].value_counts().reset_index()
status_counts.columns = ["STATUS", "COUNT"]
col1, col2 = st.columns(2)
with col1:
    with st.container(border=True):
        st.markdown("**Classification Status**")
        st.bar_chart(status_counts, x="STATUS", y="COUNT")
with col2:
    with st.container(border=True):
        st.markdown("**Trigger Type**")
        trigger_counts = filtered["TRIGGER_TYPE"].value_counts().reset_index()
        trigger_counts.columns = ["TRIGGER_TYPE", "COUNT"]
        st.bar_chart(trigger_counts, x="TRIGGER_TYPE", y="COUNT")

# Stale tables detail
st.divider()
st.subheader("Tables Needing Re-Classification")

threshold = st.slider("Flag tables older than (days)", min_value=1, max_value=90, value=7)

flagged = filtered[filtered["DAYS_SINCE_CLASSIFIED"] > threshold] if "DAYS_SINCE_CLASSIFIED" in filtered.columns else filtered.head(0)

if flagged.empty:
    st.success(f"All tables were classified within the last {threshold} days.")
else:
    st.warning(f"{len(flagged)} table(s) classified more than {threshold} days ago.")
    with st.container(border=True):
        st.dataframe(
            flagged[["DATABASE_NAME", "SCHEMA_NAME", "TABLE_NAME", "STATUS",
                     "LAST_CLASSIFIED_ON", "DAYS_SINCE_CLASSIFIED"]],
            hide_index=True, use_container_width=True, height=400,
        )
