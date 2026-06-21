# Tag drift detection — detect manual removal or modification of classification tags
import streamlit as st
from queries import get_tag_changes

st.title(":arrows_counterclockwise: Tag Drift Detection")
st.caption("Detect when classification tags are manually removed, modified, or dropped after auto-classification.")

col_f1, col_f2 = st.columns(2)
with col_f1:
    days_back = st.selectbox("Time Range (days)", [7, 14, 30, 60, 90], index=2, key="drift_days")

try:
    df = get_tag_changes(days_back=days_back)
except Exception as e:
    st.error(f"Error querying tag changes: {e}")
    st.stop()

if df.empty:
    st.success(f"No manual tag modifications detected in the last {days_back} days. Tags are stable!")
    st.stop()

# Filters
with col_f2:
    user_list = sorted(df["USER_NAME"].dropna().unique().tolist())
    selected_user = st.selectbox("User", ["All"] + user_list, key="drift_user")

filtered = df if selected_user == "All" else df[df["USER_NAME"] == selected_user]

# Classify change types
filtered = filtered.copy()
filtered["CHANGE_TYPE"] = filtered["QUERY_TEXT"].apply(
    lambda q: "TAG REMOVED" if "UNSET TAG" in q.upper()
    else "TAG DROPPED" if "DROP TAG" in q.upper()
    else "TAG MODIFIED"
)

# Alert
st.error(f":rotating_light: **{len(filtered)} tag change(s)** detected in the last {days_back} days!")

# KPIs
with st.container(horizontal=True):
    st.metric("Total Changes", len(filtered), border=True)
    st.metric("Users Involved", filtered["USER_NAME"].nunique(), border=True)
    removals = len(filtered[filtered["CHANGE_TYPE"] == "TAG REMOVED"])
    st.metric("Tags Removed", removals, border=True)
    drops = len(filtered[filtered["CHANGE_TYPE"] == "TAG DROPPED"])
    st.metric("Tags Dropped", drops, border=True)

# By change type
st.subheader("Changes by Type")
type_counts = filtered["CHANGE_TYPE"].value_counts().reset_index()
type_counts.columns = ["CHANGE_TYPE", "COUNT"]
col1, col2 = st.columns([1, 2])
with col1:
    with st.container(border=True):
        st.dataframe(type_counts, hide_index=True, use_container_width=True)
with col2:
    with st.container(border=True):
        st.bar_chart(type_counts, x="CHANGE_TYPE", y="COUNT", color="#FF4B4B")

# By user
st.subheader("Changes by User")
user_counts = filtered["USER_NAME"].value_counts().reset_index()
user_counts.columns = ["USER_NAME", "COUNT"]
with st.container(border=True):
    st.bar_chart(user_counts, x="USER_NAME", y="COUNT")

# Timeline
st.divider()
st.subheader("Change Timeline")
if "START_TIME" in filtered.columns:
    timeline = filtered.copy()
    timeline["CHANGE_DATE"] = timeline["START_TIME"].dt.date
    daily = timeline.groupby("CHANGE_DATE").size().reset_index(name="COUNT")
    with st.container(border=True):
        st.line_chart(daily, x="CHANGE_DATE", y="COUNT")

# Detail
st.divider()
st.subheader("Change Detail")
with st.container(border=True):
    st.dataframe(
        filtered[["START_TIME", "USER_NAME", "ROLE_NAME", "CHANGE_TYPE", "QUERY_TEXT"]],
        hide_index=True, use_container_width=True, height=400,
    )

st.divider()
st.markdown(
    "**Recommendation:** Review these changes to ensure they were authorized. "
    "Consider restricting `ALTER TAG` / `UNSET TAG` privileges to governance roles only."
)
