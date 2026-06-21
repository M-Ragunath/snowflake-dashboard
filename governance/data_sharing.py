# Data sharing audit — outbound shares, listings, and consumer access
import streamlit as st
from queries import get_shares, get_data_sharing_usage

st.title(":handshake: Data Sharing Audit")
st.caption("Monitor outbound data shares, marketplace listings, and consumer access patterns.")

# Shares inventory
st.subheader("Shares Inventory")
try:
    shares_df = get_shares()
except Exception as e:
    st.error(f"Error querying shares: {e}")
    shares_df = None

if shares_df is not None and not shares_df.empty:
    col_f1, col_f2 = st.columns(2)
    with col_f1:
        db_list = sorted(shares_df["DATABASE_NAME"].dropna().unique().tolist())
        selected_db = st.selectbox("Database", ["All"] + db_list, key="share_db")
    with col_f2:
        owner_list = sorted(shares_df["OWNER"].dropna().unique().tolist())
        selected_owner = st.selectbox("Owner", ["All"] + owner_list, key="share_owner")

    filtered_shares = shares_df.copy()
    if selected_db != "All":
        filtered_shares = filtered_shares[filtered_shares["DATABASE_NAME"] == selected_db]
    if selected_owner != "All":
        filtered_shares = filtered_shares[filtered_shares["OWNER"] == selected_owner]

    with st.container(horizontal=True):
        st.metric("Total Shares", len(filtered_shares), border=True)
        st.metric("Databases Shared", filtered_shares["DATABASE_NAME"].nunique(), border=True)
        with_targets = filtered_shares[filtered_shares["TARGET_ACCOUNTS"].notna() & (filtered_shares["TARGET_ACCOUNTS"] != "")]
        st.metric("With Target Accounts", len(with_targets), border=True)
        secure_only = filtered_shares[filtered_shares["SECURE_OBJECTS_ONLY"] == True]
        st.metric("Secure Objects Only", len(secure_only), border=True)

    with st.container(border=True):
        st.markdown("**Share Detail**")
        st.dataframe(filtered_shares, hide_index=True, use_container_width=True, height=300)
else:
    st.info("No data shares found in this account.")

# Sharing usage / marketplace
st.divider()
st.subheader("Application & Listing Usage")

days_back = st.selectbox("Usage Lookback (days)", [7, 14, 30, 60, 90], index=2, key="share_usage_days")

try:
    usage_df = get_data_sharing_usage(days_back=days_back)
except Exception as e:
    st.error(f"Error querying sharing usage: {e}")
    usage_df = None

if usage_df is not None and not usage_df.empty:
    with st.container(horizontal=True):
        st.metric("Applications", usage_df["APPLICATION_NAME"].nunique(), border=True)
        st.metric("Total Credits", f"{float(usage_df['CREDITS_USED'].sum()):.4f}", border=True)
        st.metric("Total Storage (MB)", f"{float(usage_df['STORAGE_MB'].sum()):.2f}", border=True)
        st.metric("Usage Days", usage_df["USAGE_DATE"].nunique(), border=True)

    # By application
    st.subheader("Usage by Application")
    app_summary = usage_df.groupby("APPLICATION_NAME")["CREDITS_USED"].sum().reset_index().sort_values("CREDITS_USED", ascending=False)
    with st.container(border=True):
        st.bar_chart(app_summary, x="APPLICATION_NAME", y="CREDITS_USED")

    # Daily trend
    st.subheader("Daily Usage")
    daily = usage_df.groupby("USAGE_DATE")["CREDITS_USED"].sum().reset_index()
    with st.container(border=True):
        st.line_chart(daily, x="USAGE_DATE", y="CREDITS_USED")

    # Detail
    st.divider()
    with st.container(border=True):
        st.markdown("**Usage Detail**")
        st.dataframe(usage_df, hide_index=True, use_container_width=True, height=300)
else:
    st.info(f"No application/listing usage in the last {days_back} days.")
