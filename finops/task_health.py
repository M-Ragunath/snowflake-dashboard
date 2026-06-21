# FinOps task & scheduler health — task execution history and failure monitoring
import streamlit as st
from queries import get_task_history

st.title(":gear: Task & Scheduler Health")
st.caption("Monitor task execution history, success rates, failures, and scheduling gaps.")

col_f1, col_f2 = st.columns(2)
with col_f1:
    days_back = st.selectbox("Time Range (days)", [1, 3, 7, 14, 30], index=2, key="task_days")

try:
    df = get_task_history(days_back=days_back)
except Exception as e:
    st.error(f"Error querying task history: {e}")
    st.stop()

if df.empty:
    st.info(f"No task executions found in the last {days_back} days.")
    st.stop()

# Filters
with col_f2:
    task_list = sorted(df["TASK_NAME"].dropna().unique().tolist())
    selected_task = st.selectbox("Task", ["All"] + task_list, key="task_filter")

col_f3, col_f4 = st.columns(2)
with col_f3:
    state_options = sorted(df["STATE"].dropna().unique().tolist())
    state_filter = st.multiselect("State", state_options, default=state_options, key="task_state")
with col_f4:
    db_list = sorted(df["DATABASE_NAME"].dropna().unique().tolist())
    selected_db = st.selectbox("Database", ["All"] + db_list, key="task_db")

# Apply filters
filtered = df.copy()
if selected_task != "All":
    filtered = filtered[filtered["TASK_NAME"] == selected_task]
if state_filter:
    filtered = filtered[filtered["STATE"].isin(state_filter)]
if selected_db != "All":
    filtered = filtered[filtered["DATABASE_NAME"] == selected_db]

# KPIs
total = len(filtered)
succeeded = len(filtered[filtered["STATE"] == "SUCCEEDED"])
failed = len(filtered[filtered["STATE"] == "FAILED"])
success_rate = (succeeded / total * 100) if total > 0 else 0

with st.container(horizontal=True):
    st.metric("Total Executions", total, border=True)
    st.metric("Succeeded", succeeded, border=True)
    st.metric("Failed", failed, border=True)
    st.metric("Success Rate", f"{success_rate:.1f}%", border=True)

# State breakdown
st.subheader("Execution State")
state_counts = filtered["STATE"].value_counts().reset_index()
state_counts.columns = ["STATE", "COUNT"]
col1, col2 = st.columns([1, 2])
with col1:
    with st.container(border=True):
        st.dataframe(state_counts, hide_index=True, use_container_width=True)
with col2:
    with st.container(border=True):
        st.bar_chart(state_counts, x="STATE", y="COUNT")

# Task-level summary
st.divider()
st.subheader("Per-Task Summary")
task_summary = filtered.groupby("TASK_NAME").agg(
    TOTAL=("STATE", "count"),
    SUCCEEDED=("STATE", lambda x: (x == "SUCCEEDED").sum()),
    FAILED=("STATE", lambda x: (x == "FAILED").sum()),
    AVG_DURATION_SEC=("DURATION_SEC", "mean"),
).reset_index()
task_summary["SUCCESS_RATE"] = (task_summary["SUCCEEDED"] / task_summary["TOTAL"] * 100).round(1)
task_summary = task_summary.sort_values("FAILED", ascending=False)

with st.container(border=True):
    st.dataframe(task_summary, hide_index=True, use_container_width=True)

# Failed tasks detail
if failed > 0:
    st.divider()
    st.subheader(":x: Failed Task Executions")
    failed_df = filtered[filtered["STATE"] == "FAILED"]
    with st.container(border=True):
        st.dataframe(
            failed_df[["SCHEDULED_TIME", "TASK_NAME", "DATABASE_NAME", "ERROR_CODE", "ERROR_MESSAGE"]],
            hide_index=True, use_container_width=True, height=300,
        )

# Timeline
st.divider()
st.subheader("Execution Timeline")
if "SCHEDULED_TIME" in filtered.columns:
    timeline = filtered.copy()
    timeline["EXEC_DATE"] = timeline["SCHEDULED_TIME"].dt.date
    daily = timeline.groupby(["EXEC_DATE", "STATE"]).size().reset_index(name="COUNT")
    daily_pivot = daily.pivot(index="EXEC_DATE", columns="STATE", values="COUNT").fillna(0).reset_index()
    with st.container(border=True):
        st.bar_chart(daily_pivot, x="EXEC_DATE")
