# FinOps budget alerts — set thresholds and monitor credit spend against limits
import streamlit as st
from queries import get_daily_credit_totals

st.title(":dart: Budget Alerts & Thresholds")
st.caption("Set credit budgets and get visual alerts when spending exceeds your targets.")

# Budget configuration
st.subheader("Budget Configuration")
col_b1, col_b2, col_b3 = st.columns(3)
with col_b1:
    daily_budget = st.number_input("Daily Budget (credits)", min_value=0.0, value=5.0, step=0.5, key="budget_daily")
with col_b2:
    weekly_budget = st.number_input("Weekly Budget (credits)", min_value=0.0, value=30.0, step=1.0, key="budget_weekly")
with col_b3:
    monthly_budget = st.number_input("Monthly Budget (credits)", min_value=0.0, value=100.0, step=5.0, key="budget_monthly")

try:
    df = get_daily_credit_totals(days_back=90)
except Exception as e:
    st.error(f"Error querying credit data: {e}")
    st.stop()

if df.empty:
    st.info("No credit data available.")
    st.stop()

# Calculate actuals
import pandas as pd
from datetime import date, timedelta

today = date.today()
df["USAGE_DATE"] = pd.to_datetime(df["USAGE_DATE"]).dt.date

# Today's spend
today_spend = float(df[df["USAGE_DATE"] == today]["TOTAL_CREDITS"].sum())

# This week (last 7 days)
week_start = today - timedelta(days=6)
week_spend = float(df[(df["USAGE_DATE"] >= week_start) & (df["USAGE_DATE"] <= today)]["TOTAL_CREDITS"].sum())

# This month (last 30 days)
month_start = today - timedelta(days=29)
month_spend = float(df[(df["USAGE_DATE"] >= month_start) & (df["USAGE_DATE"] <= today)]["TOTAL_CREDITS"].sum())

# Alert status
st.divider()
st.subheader("Budget Status")

col1, col2, col3 = st.columns(3)
with col1:
    pct = (today_spend / daily_budget * 100) if daily_budget > 0 else 0
    st.metric("Today", f"{today_spend:.3f} / {daily_budget:.1f}", border=True)
    if pct > 100:
        st.error(f":rotating_light: OVER BUDGET by {pct - 100:.0f}%")
    elif pct > 80:
        st.warning(f":warning: {pct:.0f}% of daily budget used")
    else:
        st.success(f":white_check_mark: {pct:.0f}% — within budget")
    st.progress(min(pct / 100, 1.0))

with col2:
    pct = (week_spend / weekly_budget * 100) if weekly_budget > 0 else 0
    st.metric("This Week (7d)", f"{week_spend:.3f} / {weekly_budget:.1f}", border=True)
    if pct > 100:
        st.error(f":rotating_light: OVER BUDGET by {pct - 100:.0f}%")
    elif pct > 80:
        st.warning(f":warning: {pct:.0f}% of weekly budget used")
    else:
        st.success(f":white_check_mark: {pct:.0f}% — within budget")
    st.progress(min(pct / 100, 1.0))

with col3:
    pct = (month_spend / monthly_budget * 100) if monthly_budget > 0 else 0
    st.metric("This Month (30d)", f"{month_spend:.3f} / {monthly_budget:.1f}", border=True)
    if pct > 100:
        st.error(f":rotating_light: OVER BUDGET by {pct - 100:.0f}%")
    elif pct > 80:
        st.warning(f":warning: {pct:.0f}% of monthly budget used")
    else:
        st.success(f":white_check_mark: {pct:.0f}% — within budget")
    st.progress(min(pct / 100, 1.0))

# Daily trend with budget line
st.divider()
st.subheader("Daily Spend vs Budget")
chart_df = df[df["USAGE_DATE"] >= month_start].copy()
chart_df["BUDGET"] = daily_budget
chart_df = chart_df.sort_values("USAGE_DATE")

with st.container(border=True):
    st.line_chart(chart_df, x="USAGE_DATE", y=["TOTAL_CREDITS", "BUDGET"])

# Days over budget
over_days = chart_df[chart_df["TOTAL_CREDITS"] > daily_budget]
if not over_days.empty:
    st.warning(f"{len(over_days)} day(s) exceeded the daily budget in the last 30 days.")
    with st.container(border=True):
        st.dataframe(over_days[["USAGE_DATE", "TOTAL_CREDITS"]], hide_index=True, use_container_width=True)
else:
    st.success("No days exceeded the daily budget in the last 30 days.")
