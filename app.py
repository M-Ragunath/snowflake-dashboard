# APT Governance & FinOps Dashboard with dark theme and branding
import os
import base64
from pathlib import Path
from PIL import Image
import streamlit as st

# Load APT logo
LOGO_PATH = Path(__file__).parent / "assets" / "APT.png"
logo_image = Image.open(LOGO_PATH)

# Base64 encode for sidebar HTML display
with open(LOGO_PATH, "rb") as f:
    LOGO_B64 = base64.b64encode(f.read()).decode()

st.set_page_config(
    page_title="APT - Governance & FinOps",
    page_icon=logo_image,
    layout="wide",
)

# Custom CSS for dark theme enhancements
st.markdown("""
<style>
    .stApp {
        background: linear-gradient(180deg, #0E1117 0%, #131920 100%);
    }
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #1A1F2B 0%, #0E1117 100%);
        border-right: 1px solid #2D3748;
    }
    .apt-logo {
        display: flex;
        align-items: center;
        gap: 12px;
        padding: 8px 0;
        margin-bottom: 8px;
    }
    .apt-logo img {
        border-radius: 8px;
    }
    .apt-title {
        color: #00833E;
        font-size: 1.3rem;
        font-weight: 700;
        letter-spacing: -0.5px;
    }
    .apt-subtitle {
        color: #8B9DAF;
        font-size: 0.78rem;
        margin-top: 2px;
    }
</style>
""", unsafe_allow_html=True)

# Shared Snowflake connection (available to all pages via session_state)
if "conn" not in st.session_state:
    st.session_state.conn = st.connection("snowflake", ttl=os.getenv("SNOWFLAKE_CONNECTION_TTL"))

page = st.navigation(
    {
        "": [
            st.Page("classification/home.py", title="Home", icon=":material/home:", default=True),
        ],
        "Classification": [
            st.Page("classification/overview.py", title="Overview", icon=":material/dashboard:"),
            st.Page("classification/coverage.py", title="Tag Coverage", icon=":material/label:"),
            st.Page("classification/unclassified.py", title="Unclassified", icon=":material/warning:"),
            st.Page("classification/freshness.py", title="Freshness", icon=":material/schedule:"),
            st.Page("classification/gaps.py", title="Policy Gaps", icon=":material/gpp_maybe:"),
            st.Page("classification/alerts.py", title="Alerts", icon=":material/notifications:"),
            st.Page("classification/masking.py", title="Masking Policies", icon=":material/visibility_off:"),
            st.Page("classification/costs.py", title="Classification Costs", icon=":material/payments:"),
        ],
        "Access & Identity": [
            st.Page("governance/access_audit.py", title="Access Audit", icon=":material/admin_panel_settings:"),
            st.Page("governance/access_log.py", title="Access Log", icon=":material/visibility:"),
            st.Page("governance/privileged_access.py", title="Privileged Access", icon=":material/vpn_key:"),
            st.Page("governance/login_monitor.py", title="Login Monitor", icon=":material/lock_open:"),
            st.Page("governance/network_security.py", title="Network Security", icon=":material/shield:"),
            st.Page("governance/role_hierarchy.py", title="Role Hierarchy", icon=":material/account_tree:"),
            st.Page("governance/data_sharing.py", title="Data Sharing", icon=":material/handshake:"),
            st.Page("governance/lineage.py", title="Lineage", icon=":material/link:"),
            st.Page("governance/tag_drift.py", title="Tag Drift", icon=":material/sync_problem:"),
            st.Page("governance/recommendations.py", title="Recommendations", icon=":material/lightbulb:"),
            st.Page("governance/compliance.py", title="Compliance Report", icon=":material/description:"),
        ],
        "Data Lifecycle": [
            st.Page("governance/time_travel.py", title="Time Travel", icon=":material/history:"),
            st.Page("governance/retention_inheritance.py", title="Retention Inheritance", icon=":material/layers:"),
            st.Page("governance/transient_audit.py", title="Transient Audit", icon=":material/flash_on:"),
            st.Page("governance/dropped_storage.py", title="Dropped Storage", icon=":material/delete:"),
            st.Page("governance/clone_storage.py", title="Clone Storage", icon=":material/content_copy:"),
            st.Page("governance/change_tracking.py", title="Change Tracking", icon=":material/track_changes:"),
            st.Page("governance/dynamic_tables.py", title="MVs & Dynamic Tables", icon=":material/autorenew:"),
        ],
        "Cost Analysis": [
            st.Page("finops/credit_overview.py", title="Credit Overview", icon=":material/trending_up:"),
            st.Page("finops/warehouse_usage.py", title="Warehouse Usage", icon=":material/precision_manufacturing:"),
            st.Page("finops/idle_warehouses.py", title="Idle Warehouses", icon=":material/pause_circle:"),
            st.Page("finops/storage_costs.py", title="Storage Costs", icon=":material/storage:"),
            st.Page("finops/query_costs.py", title="Query Costs", icon=":material/bolt:"),
            st.Page("finops/top_spenders.py", title="Top Spenders", icon=":material/group:"),
            st.Page("finops/chargeback.py", title="Cost Chargeback", icon=":material/receipt_long:"),
            st.Page("finops/serverless_costs.py", title="Serverless & AI", icon=":material/cloud:"),
            st.Page("finops/replication_health.py", title="Replication & DR", icon=":material/sync:"),
        ],
        "Monitoring": [
            st.Page("finops/budget_alerts.py", title="Budget Alerts", icon=":material/savings:"),
            st.Page("finops/anomalies.py", title="Anomaly Detection", icon=":material/search:"),
            st.Page("finops/query_errors.py", title="Query Errors", icon=":material/error:"),
            st.Page("finops/task_health.py", title="Task Health", icon=":material/settings:"),
        ],
    },
    position="sidebar",
)

with st.sidebar:
    st.markdown(
        f"""<div class="apt-logo">
            <img src="data:image/png;base64,{LOGO_B64}" width="48" height="48"/>
            <div>
                <div class="apt-title">APT</div>
                <div class="apt-subtitle">Governance & FinOps</div>
            </div>
        </div>""",
        unsafe_allow_html=True,
    )
    st.divider()
    st.caption("Data from ACCOUNT_USAGE views (up to 2hr latency)")

page.run()
