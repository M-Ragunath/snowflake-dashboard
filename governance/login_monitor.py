# Login and session monitoring — failed logins, MFA status, IP tracking
import streamlit as st
from queries import get_login_history, get_session_history

st.title(":unlock: Login & Session Monitoring")
st.caption("Track login attempts, failed authentication, MFA usage, and session activity.")

col_f1, col_f2 = st.columns(2)
with col_f1:
    days_back = st.selectbox("Time Range (days)", [1, 3, 7, 14, 30], index=2, key="login_days")

try:
    login_df = get_login_history(days_back=days_back)
    session_df = get_session_history(days_back=days_back)
except Exception as e:
    st.error(f"Error querying login data: {e}")
    st.stop()

if login_df.empty:
    st.info(f"No login events in the last {days_back} days.")
    st.stop()

# Filters
with col_f2:
    user_list = sorted(login_df["USER_NAME"].dropna().unique().tolist())
    selected_user = st.selectbox("User", ["All"] + user_list, key="login_user")

col_f3, col_f4 = st.columns(2)
with col_f3:
    success_filter = st.selectbox("Status", ["All", "Success", "Failed"], key="login_status")
with col_f4:
    client_list = sorted(login_df["REPORTED_CLIENT_TYPE"].dropna().unique().tolist())
    client_filter = st.multiselect("Client Type", client_list, default=client_list, key="login_client")

# Apply filters
filtered = login_df.copy()
if selected_user != "All":
    filtered = filtered[filtered["USER_NAME"] == selected_user]
if success_filter == "Success":
    filtered = filtered[filtered["IS_SUCCESS"] == "YES"]
elif success_filter == "Failed":
    filtered = filtered[filtered["IS_SUCCESS"] == "NO"]
if client_filter:
    filtered = filtered[filtered["REPORTED_CLIENT_TYPE"].isin(client_filter)]

# KPIs
total = len(filtered)
success = len(filtered[filtered["IS_SUCCESS"] == "YES"])
failed = len(filtered[filtered["IS_SUCCESS"] == "NO"])
mfa_count = len(filtered[filtered["SECOND_AUTHENTICATION_FACTOR"].notna() & (filtered["SECOND_AUTHENTICATION_FACTOR"] != "")])
unique_ips = filtered["CLIENT_IP"].nunique()

with st.container(horizontal=True):
    st.metric("Total Logins", total, border=True)
    st.metric("Successful", success, border=True)
    st.metric("Failed", failed, border=True)
    st.metric("With MFA", mfa_count, border=True)
    st.metric("Unique IPs", unique_ips, border=True)

# Failed logins alert
if failed > 0:
    st.error(f":rotating_light: **{failed} failed login attempt(s)** in the last {days_back} days.")

# Login timeline
st.subheader("Login Timeline")
if "EVENT_TIMESTAMP" in filtered.columns:
    timeline = filtered.copy()
    timeline["LOGIN_DATE"] = timeline["EVENT_TIMESTAMP"].dt.date
    daily = timeline.groupby(["LOGIN_DATE", "IS_SUCCESS"]).size().reset_index(name="COUNT")
    daily_pivot = daily.pivot(index="LOGIN_DATE", columns="IS_SUCCESS", values="COUNT").fillna(0).reset_index()
    with st.container(border=True):
        st.bar_chart(daily_pivot, x="LOGIN_DATE")

# Authentication methods
st.subheader("Authentication Factors")
col1, col2 = st.columns(2)
with col1:
    with st.container(border=True):
        st.markdown("**Primary Auth Method**")
        auth1 = filtered["FIRST_AUTHENTICATION_FACTOR"].value_counts().reset_index()
        auth1.columns = ["METHOD", "COUNT"]
        st.bar_chart(auth1, x="METHOD", y="COUNT")
with col2:
    with st.container(border=True):
        st.markdown("**MFA (Second Factor)**")
        auth2 = filtered["SECOND_AUTHENTICATION_FACTOR"].value_counts().reset_index()
        auth2.columns = ["METHOD", "COUNT"]
        if not auth2.empty:
            st.bar_chart(auth2, x="METHOD", y="COUNT")
        else:
            st.caption("No MFA data recorded.")

# Top IPs
st.divider()
st.subheader("Top Client IPs")
ip_counts = filtered["CLIENT_IP"].value_counts().reset_index().head(15)
ip_counts.columns = ["CLIENT_IP", "LOGIN_COUNT"]
with st.container(border=True):
    st.dataframe(ip_counts, hide_index=True, use_container_width=True)

# Failed login detail
if failed > 0:
    st.divider()
    st.subheader(":x: Failed Login Detail")
    failed_df = filtered[filtered["IS_SUCCESS"] == "NO"]
    with st.container(border=True):
        st.dataframe(
            failed_df[["EVENT_TIMESTAMP", "USER_NAME", "CLIENT_IP", "REPORTED_CLIENT_TYPE", "ERROR_CODE", "ERROR_MESSAGE"]],
            hide_index=True, use_container_width=True, height=300,
        )

# Sessions
st.divider()
st.subheader("Active Sessions")
if not session_df.empty:
    session_filtered = session_df if selected_user == "All" else session_df[session_df["USER_NAME"] == selected_user]
    with st.container(horizontal=True):
        st.metric("Total Sessions", len(session_filtered), border=True)
        st.metric("Unique Users", session_filtered["USER_NAME"].nunique(), border=True)

    with st.container(border=True):
        st.dataframe(session_filtered.head(50), hide_index=True, use_container_width=True, height=300)
else:
    st.info("No session data available.")
