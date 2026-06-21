# Network security audit — policies, rules, and IP access monitoring
import streamlit as st
from queries import get_network_policies, get_network_rules, get_login_history

st.title(":shield: Network Security Audit")
st.caption("Monitor network policies, network rules, and client IP access patterns.")

# Network Policies
st.subheader("Network Policies")
try:
    policies_df = get_network_policies()
except Exception as e:
    st.error(f"Error querying network policies: {e}")
    policies_df = None

if policies_df is not None and not policies_df.empty:
    with st.container(horizontal=True):
        st.metric("Active Policies", len(policies_df), border=True)
        st.metric("Policy Owners", policies_df["POLICY_OWNER"].nunique(), border=True)

    with st.container(border=True):
        st.dataframe(policies_df, hide_index=True, use_container_width=True)
else:
    st.info("No network policies configured.")

# Network Rules
st.divider()
st.subheader("Network Rules")
try:
    rules_df = get_network_rules()
except Exception as e:
    st.error(f"Error querying network rules: {e}")
    rules_df = None

if rules_df is not None and not rules_df.empty:
    col_f1, col_f2 = st.columns(2)
    with col_f1:
        type_options = sorted(rules_df["TYPE"].dropna().unique().tolist())
        type_filter = st.multiselect("Rule Type", type_options, default=type_options, key="net_type")
    with col_f2:
        mode_options = sorted(rules_df["MODE"].dropna().unique().tolist())
        mode_filter = st.multiselect("Mode", mode_options, default=mode_options, key="net_mode")

    filtered_rules = rules_df[rules_df["TYPE"].isin(type_filter) & rules_df["MODE"].isin(mode_filter)]

    with st.container(horizontal=True):
        st.metric("Total Rules", len(filtered_rules), border=True)
        st.metric("Rule Types", filtered_rules["TYPE"].nunique(), border=True)
        st.metric("Databases", filtered_rules["DATABASE"].nunique(), border=True)

    with st.container(border=True):
        st.dataframe(filtered_rules, hide_index=True, use_container_width=True, height=300)
else:
    st.info("No network rules configured.")

# IP Access Analysis
st.divider()
st.subheader("Client IP Access Analysis")
st.caption("IP addresses used for logins in the recent period.")

days_back = st.selectbox("Lookback (days)", [3, 7, 14, 30], index=1, key="net_ip_days")

try:
    login_df = get_login_history(days_back=days_back)
except Exception as e:
    st.error(f"Error querying login history: {e}")
    login_df = None

if login_df is not None and not login_df.empty:
    # IP summary
    ip_summary = login_df.groupby("CLIENT_IP").agg(
        LOGIN_COUNT=("USER_NAME", "count"),
        UNIQUE_USERS=("USER_NAME", "nunique"),
        LAST_SEEN=("EVENT_TIMESTAMP", "max"),
        FAILED_COUNT=("IS_SUCCESS", lambda x: (x == "NO").sum()),
    ).reset_index().sort_values("LOGIN_COUNT", ascending=False)

    with st.container(horizontal=True):
        st.metric("Unique IPs", len(ip_summary), border=True)
        suspicious = ip_summary[ip_summary["FAILED_COUNT"] > 3]
        st.metric("Suspicious IPs (>3 failures)", len(suspicious), border=True)
        multi_user_ips = ip_summary[ip_summary["UNIQUE_USERS"] > 1]
        st.metric("Shared IPs (multi-user)", len(multi_user_ips), border=True)

    # Suspicious IPs
    if not suspicious.empty:
        st.error(f":rotating_light: **{len(suspicious)} IP(s)** with more than 3 failed login attempts.")
        with st.container(border=True):
            st.dataframe(suspicious, hide_index=True, use_container_width=True)

    # All IPs
    with st.container(border=True):
        st.markdown("**All Client IPs**")
        st.dataframe(ip_summary.head(50), hide_index=True, use_container_width=True, height=300)

    # Users per IP distribution
    st.subheader("Login Distribution by Client Type")
    client_counts = login_df["REPORTED_CLIENT_TYPE"].value_counts().reset_index()
    client_counts.columns = ["CLIENT_TYPE", "COUNT"]
    with st.container(border=True):
        st.bar_chart(client_counts, x="CLIENT_TYPE", y="COUNT")
else:
    st.info("No login data available for IP analysis.")
