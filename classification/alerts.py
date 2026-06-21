# New object alerts — recently created tables without classification
import streamlit as st
from queries import get_new_unclassified_objects

st.title(":bell: New Object Alerts")
st.caption("Recently created tables that haven't been classified yet — potential blind spots.")

# Filters
col_f1, col_f2 = st.columns(2)
with col_f1:
    days_back = st.slider("Look back (days)", min_value=1, max_value=30, value=7)

try:
    df = get_new_unclassified_objects(days_back=days_back)
except Exception as e:
    st.error(f"Error querying new objects: {e}")
    st.stop()

if df.empty:
    st.success(f"No unclassified tables created in the last {days_back} days. You're covered!")
    st.stop()

with col_f2:
    db_list = sorted(df["DATABASE_NAME"].dropna().unique().tolist())
    selected_db = st.selectbox("Database", ["All"] + db_list, key="alerts_db")

# Apply filter
filtered = df if selected_db == "All" else df[df["DATABASE_NAME"] == selected_db]

# Alert banner
st.error(f":rotating_light: **{len(filtered)} new table(s)** created in the last {days_back} days without classification.")

# KPIs
with st.container(horizontal=True):
    st.metric("New Unclassified Tables", len(filtered), border=True)
    st.metric("Databases Affected", filtered["DATABASE_NAME"].nunique(), border=True)
    total_rows = int(filtered["ROW_COUNT"].sum()) if "ROW_COUNT" in filtered.columns else 0
    st.metric("Total Rows Unscanned", f"{total_rows:,}", border=True)

# Timeline
st.subheader("Creation Timeline")
if "CREATED" in filtered.columns:
    timeline = filtered.copy()
    timeline["CREATED_DATE"] = timeline["CREATED"].dt.date
    daily_counts = timeline.groupby("CREATED_DATE").size().reset_index(name="COUNT")
    with st.container(border=True):
        st.bar_chart(daily_counts, x="CREATED_DATE", y="COUNT")

# Detail table
st.divider()
st.subheader("Unclassified New Tables")

with st.container(border=True):
    st.dataframe(
        filtered.sort_values("CREATED", ascending=False),
        hide_index=True, use_container_width=True, height=400,
    )
