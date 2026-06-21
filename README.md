# Snowflake Governance & FinOps Dashboard

This project is a Streamlit dashboard for Data platform teams that want one place to track:

- data classification coverage
- governance and access risk
- data lifecycle hygiene
- spend, usage, and operational health

It runs locally in VS Code for development and can be deployed to Snowflake as a Streamlit app.

## Quick Start

If you just want to get running fast:

```bash
make setup
mkdir -p .streamlit
cat > .streamlit/secrets.toml <<'EOF'
[connections.snowflake]
account = "<org-account>"
user = "<username>"
authenticator = "externalbrowser"
role = "<role>"
warehouse = "<warehouse>"
database = "<database>"
schema = "<schema>"
EOF
make run
```

You can also store the connection in `~/.snowflake/connections.toml` instead of `.streamlit/secrets.toml`.

## What Is In This Repository

- `app.py`: Main app entrypoint, global styling, and sidebar navigation.
- `queries.py`: Shared Snowflake SQL access layer (cached query helpers used by pages).
- `classification/`: Pages focused on data classification and policy coverage.
- `governance/`: Pages focused on access controls, lineage, and compliance checks.
- `finops/`: Pages focused on cost, usage, reliability, and monitoring.
- `assets/`: Static assets (logo and images).
- `.streamlit/config.toml`: Local Streamlit theme settings.
- `snowflake.yml`: Deployment definition for Snowflake Streamlit.
- `pyproject.toml` and `uv.lock`: Python dependencies and lock file.
- `Makefile`: Day-to-day setup and run commands.

## Dashboard Areas

### Classification (`classification/`)

- `home.py`: Landing page with navigation tiles.
- `overview.py`: Classification KPIs and overall status.
- `coverage.py`: Tag coverage by database/schema.
- `unclassified.py`: Tables that still need classification tags.
- `freshness.py`: Stale or overdue classification runs.
- `gaps.py`: Sensitive columns without corresponding protection.
- `alerts.py`: New objects that need governance attention.
- `masking.py`: Masking policy references and enforcement visibility.
- `costs.py`: Credit usage tied to sensitive data classification.

### Governance (`governance/`)

- `access_audit.py`: Who can access sensitive data.
- `access_log.py`: Access history for sensitive columns.
- `privileged_access.py`: Elevated role/privilege exposure.
- `login_monitor.py`: Authentication patterns and risk signals.
- `network_security.py`: Network policy and rule posture.
- `data_sharing.py`: Data sharing objects and usage.
- `role_hierarchy.py`: Role inheritance and privilege paths.
- `lineage.py`: Object lineage and governance traceability.
- `tag_drift.py`: Classification tag drift/change detection.
- `recommendations.py`: Prioritized governance actions.
- `compliance.py`: Compliance summary and report exports.
- `time_travel.py`: Retention and time travel usage.
- `retention_inheritance.py`: Retention inheritance validation.
- `transient_audit.py`: Transient objects and protection posture.
- `dropped_storage.py`: Cost impact of dropped objects.
- `clone_storage.py`: Clone storage overhead.
- `change_tracking.py`: Change tracking and stream readiness.
- `dynamic_tables.py`: Dynamic table/materialized view health.

### FinOps (`finops/`)

- `credit_overview.py`: Account-level credit usage overview.
- `warehouse_usage.py`: Warehouse utilization and load profile.
- `idle_warehouses.py`: Warehouses that cost more than they deliver.
- `storage_costs.py`: Storage trend and spend visibility.
- `query_costs.py`: Query cost and heavy query analysis.
- `top_spenders.py`: Top users/roles by compute usage.
- `chargeback.py`: Cost allocation views for teams/roles.
- `serverless_costs.py`: Serverless and platform service costs.
- `budget_alerts.py`: Budget guardrails and threshold monitoring.
- `anomalies.py`: Cost anomaly detection.
- `query_errors.py`: Failure rate and error diagnostics.
- `task_health.py`: Task execution health and failures.
- `replication_health.py`: Replication/DR usage and cost signals.

## Prerequisites

- Linux/macOS/WSL terminal
- Python `3.11+`
- `uv` (recommended package/environment manager)
- Snowflake account with permissions to query `SNOWFLAKE.ACCOUNT_USAGE` views

Optional for deployment:

- Snowflake CLI (`snow`)

## Local Setup (VS Code)

### 1. Open the workspace in VS Code

Open this folder in VS Code, then open an integrated terminal in the project root.

### 2. Create local environment and install dependencies

```bash
make setup
```

This will:

- install `uv` if missing
- create `.venv`
- install dependencies from `pyproject.toml`/`uv.lock`

### 3. Configure Snowflake connection

The app uses `st.connection("snowflake")`, so configure Streamlit/Snowflake credentials locally.

You can configure the connection in either of these two places:

- `~/.snowflake/connections.toml`
- `.streamlit/secrets.toml`

If both are present, Streamlit secrets are typically the project-local option teams use for local development consistency.

#### Option A: `~/.snowflake/connections.toml`

Example (external browser auth):

```toml
[default]
account = "<org-account>"
user = "<username>"
authenticator = "externalbrowser"
role = "<role>"
warehouse = "<warehouse>"
database = "<database>"
schema = "<schema>"
```

#### Option B: `.streamlit/secrets.toml`

Example (external browser auth):

```toml
[connections.snowflake]
account = "<org-account>"
user = "<username>"
authenticator = "externalbrowser"
role = "<role>"
warehouse = "<warehouse>"
database = "<database>"
schema = "<schema>"
```

Example (token/OAuth auth):

```toml
[connections.snowflake]
account = "<org-account>"
user = "<username>"
authenticator = "oauth"
token = "<token>"
role = "<role>"
warehouse = "<warehouse>"
database = "<database>"
schema = "<schema>"
```

Example (token/OAuth auth):

```toml
[default]
account = "<org-account>"
user = "<username>"
authenticator = "oauth"
token = "<token>"
role = "<role>"
warehouse = "<warehouse>"
database = "<database>"
schema = "<schema>"
```

### 4. Run the app locally

```bash
make run
```

Useful alternatives:

- `make run-venv`: run Streamlit directly from `.venv`
- `make run-uv`: run via `uv run`

### 5. Sanity checks

```bash
make check
```

## Data Access Expectations

Most pages query `SNOWFLAKE.ACCOUNT_USAGE` views. Data can lag by up to around 2 hours (normal Snowflake metadata latency).

For best results, ensure the runtime role has read access required for ACCOUNT_USAGE-based queries used in `queries.py`.

## Deploy To Snowflake

This repo already includes `snowflake.yml` with Streamlit app definition:

- database: `<database>`
- schema: `<schema>`
- app name: `AUTO_CLASSIFICATION_DASHBOARD`
- main file: `app.py`

### 1. Authenticate Snowflake CLI

```bash
snow connection test --connection default
```

If needed, create/update your Snowflake CLI connection profile first.

### 2. Deploy the Streamlit app

```bash
snow streamlit deploy --replace --connection default
```

Notes:

- `--replace` updates an existing deployed app with the latest code.
- Artifacts included in deployment are controlled by `snowflake.yml`.

### 3. Open and verify

After deploy, open the Streamlit app in Snowsight and validate a few key pages:

- Classification Overview
- Compliance Report
- Credit Overview
- Query Errors

## Daily Development Workflow

```bash
make setup   # first-time machine setup
make run     # start local dashboard
make check   # quick syntax validation
```

If dependencies changed:

```bash
make lock
```

## Troubleshooting

- Connection/auth errors:
  - confirm `~/.snowflake/connections.toml`
  - validate account/user/role/warehouse values
  - test with `snow connection test --connection default`
- Empty charts/tables:
  - verify role permissions on ACCOUNT_USAGE
  - confirm selected time range and filters
- App starts but some pages fail:
  - run `make check`
  - inspect terminal logs for SQL errors from specific views

## Tech Stack

- Python 3.11+
- Streamlit (`streamlit[snowflake]`)
- Pandas
- Pillow

## TODO

- Add Windows-compatible setup instructions.
- Move filtering from client side to server side.
