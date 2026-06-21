# Home page with clickable navigation tiles organized by dashboard section
import streamlit as st

st.title(":house: APT Governance & FinOps")
st.caption("Unified monitoring dashboard for data classification, access governance, data lifecycle, cost analysis, and operational monitoring.")

st.markdown("""
<style>
    .section-header {
        color: #00833E;
        font-size: 1.15rem;
        font-weight: 700;
        margin-top: 20px;
        margin-bottom: 10px;
        padding-bottom: 4px;
        border-bottom: 1px solid #2D3748;
    }
</style>
""", unsafe_allow_html=True)

# --- Access & Identity ---
st.markdown('<div class="section-header">🔐 Access & Identity</div>', unsafe_allow_html=True)
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.page_link("governance/access_audit.py", label=":material/admin_panel_settings: **Access Audit**")
    st.caption("Roles accessing sensitive data.")
with col2:
    st.page_link("governance/access_log.py", label=":material/visibility: **Access Log**")
    st.caption("PII/PCI column access history.")
with col3:
    st.page_link("governance/privileged_access.py", label=":material/vpn_key: **Privileged Access**")
    st.caption("Elevated privilege grants.")
with col4:
    st.page_link("governance/login_monitor.py", label=":material/lock_open: **Login Monitor**")
    st.caption("Auth attempts, MFA, IPs.")

col5, col6, col7, col8 = st.columns(4)
with col5:
    st.page_link("governance/network_security.py", label=":material/shield: **Network Security**")
    st.caption("Policies, rules, IP analysis.")
with col6:
    st.page_link("governance/role_hierarchy.py", label=":material/account_tree: **Role Hierarchy**")
    st.caption("Visual role tree (Graphviz).")
with col7:
    st.page_link("governance/data_sharing.py", label=":material/handshake: **Data Sharing**")
    st.caption("Shares and listing usage.")
with col8:
    st.page_link("governance/lineage.py", label=":material/link: **Lineage**")
    st.caption("Table → Tag → Policy → Role.")

col9, col10, col11, _ = st.columns(4)
with col9:
    st.page_link("governance/tag_drift.py", label=":material/sync_problem: **Tag Drift**")
    st.caption("Tag modifications and removals.")
with col10:
    st.page_link("governance/recommendations.py", label=":material/lightbulb: **Recommendations**")
    st.caption("Priority tables to classify.")
with col11:
    st.page_link("governance/compliance.py", label=":material/description: **Compliance**")
    st.caption("Downloadable governance report.")

# --- Data Lifecycle ---
st.markdown('<div class="section-header">🔄 Data Lifecycle</div>', unsafe_allow_html=True)
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.page_link("governance/time_travel.py", label=":material/history: **Time Travel**")
    st.caption("Retention settings & storage.")
with col2:
    st.page_link("governance/retention_inheritance.py", label=":material/layers: **Retention Inheritance**")
    st.caption("DB vs table-level overrides.")
with col3:
    st.page_link("governance/transient_audit.py", label=":material/flash_on: **Transient Audit**")
    st.caption("Tables without failsafe.")
with col4:
    st.page_link("governance/dropped_storage.py", label=":material/delete: **Dropped Storage**")
    st.caption("Dropped objects still costing.")

col5, col6, col7, _ = st.columns(4)
with col5:
    st.page_link("governance/clone_storage.py", label=":material/content_copy: **Clone Storage**")
    st.caption("Copy-on-write overhead.")
with col6:
    st.page_link("governance/change_tracking.py", label=":material/track_changes: **Change Tracking**")
    st.caption("Tables with streams enabled.")
with col7:
    st.page_link("governance/dynamic_tables.py", label=":material/autorenew: **MVs & Dynamic Tables**")
    st.caption("Refresh state and scheduling.")

# --- Cost Analysis ---
st.markdown('<div class="section-header">💰 Cost Analysis</div>', unsafe_allow_html=True)
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.page_link("finops/credit_overview.py", label=":material/trending_up: **Credit Overview**")
    st.caption("Total spend by service type.")
with col2:
    st.page_link("finops/warehouse_usage.py", label=":material/precision_manufacturing: **Warehouses**")
    st.caption("Per-warehouse credits & load.")
with col3:
    st.page_link("finops/idle_warehouses.py", label=":material/pause_circle: **Idle Warehouses**")
    st.caption("Low-usage, high-cost warehouses.")
with col4:
    st.page_link("finops/storage_costs.py", label=":material/storage: **Storage**")
    st.caption("Account & database storage.")

col5, col6, col7, col8 = st.columns(4)
with col5:
    st.page_link("finops/query_costs.py", label=":material/bolt: **Query Costs**")
    st.caption("Slowest queries & scan efficiency.")
with col6:
    st.page_link("finops/top_spenders.py", label=":material/group: **Top Spenders**")
    st.caption("Users by compute time.")
with col7:
    st.page_link("finops/chargeback.py", label=":material/receipt_long: **Chargeback**")
    st.caption("Cost allocation by role.")
with col8:
    st.page_link("finops/serverless_costs.py", label=":material/cloud: **Serverless & AI**")
    st.caption("Non-warehouse service costs.")

col9, _, _, _ = st.columns(4)
with col9:
    st.page_link("finops/replication_health.py", label=":material/sync: **Replication & DR**")
    st.caption("Replication credits & transfer.")

# --- Monitoring ---
st.markdown('<div class="section-header">📡 Monitoring</div>', unsafe_allow_html=True)
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.page_link("finops/budget_alerts.py", label=":material/savings: **Budget Alerts**")
    st.caption("Credit budgets & thresholds.")
with col2:
    st.page_link("finops/anomalies.py", label=":material/search: **Anomaly Detection**")
    st.caption("Unusual spend spikes (Z-score).")
with col3:
    st.page_link("finops/query_errors.py", label=":material/error: **Query Errors**")
    st.caption("Failed queries & error rates.")
with col4:
    st.page_link("finops/task_health.py", label=":material/settings: **Task Health**")
    st.caption("Task execution & failures.")

# --- Classification ---
st.markdown('<div class="section-header">🛡️ Classification</div>', unsafe_allow_html=True)
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.page_link("classification/overview.py", label=":material/dashboard: **Overview**")
    st.caption("KPI summary of all classification tags.")
with col2:
    st.page_link("classification/coverage.py", label=":material/label: **Tag Coverage**")
    st.caption("Per-database tag breakdown.")
with col3:
    st.page_link("classification/unclassified.py", label=":material/warning: **Unclassified**")
    st.caption("Tables missing governance tags.")
with col4:
    st.page_link("classification/freshness.py", label=":material/schedule: **Freshness**")
    st.caption("Stale classification detection.")

col5, col6, col7, col8 = st.columns(4)
with col5:
    st.page_link("classification/gaps.py", label=":material/gpp_maybe: **Policy Gaps**")
    st.caption("Sensitive columns without masking.")
with col6:
    st.page_link("classification/alerts.py", label=":material/notifications: **Alerts**")
    st.caption("New unclassified tables.")
with col7:
    st.page_link("classification/masking.py", label=":material/visibility_off: **Masking**")
    st.caption("Active masking policy enforcement.")
with col8:
    st.page_link("classification/costs.py", label=":material/payments: **Costs**")
    st.caption("Classification credit usage.")

st.divider()
st.caption("Click any tile above or use the sidebar to navigate. Data refreshes every 5 minutes from ACCOUNT_USAGE views.")
