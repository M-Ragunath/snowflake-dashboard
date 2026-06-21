"""Shared SQL query functions for the dashboard."""

import streamlit as st
from datetime import timedelta


def _conn():
    return st.session_state.conn


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_databases():
    return _conn().query("""
        SELECT DATABASE_NAME
        FROM SNOWFLAKE.ACCOUNT_USAGE.DATABASES
        WHERE DELETED IS NULL
            AND DATABASE_NAME NOT IN ('SNOWFLAKE', 'SNOWFLAKE_SAMPLE_DATA')
        ORDER BY DATABASE_NAME
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_tag_summary():
    return _conn().query("""
        SELECT
            TAG_NAME,
            TAG_VALUE,
            DOMAIN,
            COUNT(DISTINCT OBJECT_DATABASE || '.' || OBJECT_SCHEMA || '.' || OBJECT_NAME) AS TABLE_COUNT,
            COUNT(DISTINCT CASE WHEN DOMAIN = 'COLUMN' THEN COLUMN_NAME END) AS COLUMN_COUNT
        FROM SNOWFLAKE.ACCOUNT_USAGE.TAG_REFERENCES
        WHERE TAG_DATABASE = 'GOVERNANCE'
            AND TAG_NAME IN ('PERSONAL_INFO', 'PCI_DATA', 'DATA_SENSITIVITY',
                             'INFORMATION_CLASSIFICATION', 'DATA_SUBJECT')
            AND OBJECT_DELETED IS NULL
        GROUP BY TAG_NAME, TAG_VALUE, DOMAIN
        ORDER BY TAG_NAME, TAG_VALUE
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_sensitive_columns(database_name):
    return _conn().query(f"""
        SELECT
            OBJECT_SCHEMA AS SCHEMA_NAME,
            OBJECT_NAME AS TABLE_NAME,
            COLUMN_NAME,
            TAG_NAME,
            TAG_VALUE
        FROM SNOWFLAKE.ACCOUNT_USAGE.TAG_REFERENCES
        WHERE TAG_DATABASE = 'GOVERNANCE'
            AND TAG_NAME IN ('PERSONAL_INFO', 'PCI_DATA', 'DATA_SENSITIVITY')
            AND DOMAIN = 'COLUMN'
            AND OBJECT_DATABASE = '{database_name}'
            AND OBJECT_DELETED IS NULL
        ORDER BY OBJECT_SCHEMA, OBJECT_NAME, COLUMN_NAME, TAG_NAME
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_table_classifications(database_name):
    return _conn().query(f"""
        SELECT
            OBJECT_SCHEMA AS SCHEMA_NAME,
            OBJECT_NAME AS TABLE_NAME,
            TAG_NAME,
            TAG_VALUE
        FROM SNOWFLAKE.ACCOUNT_USAGE.TAG_REFERENCES
        WHERE TAG_DATABASE = 'GOVERNANCE'
            AND TAG_NAME IN ('INFORMATION_CLASSIFICATION', 'DATA_SUBJECT')
            AND DOMAIN = 'TABLE'
            AND OBJECT_DATABASE = '{database_name}'
            AND OBJECT_DELETED IS NULL
        ORDER BY OBJECT_SCHEMA, OBJECT_NAME, TAG_NAME
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_classification_costs():
    return _conn().query("""
        SELECT
            USAGE_DATE,
            CREDITS_USED,
            CREDITS_USED_COMPUTE,
            CREDITS_USED_CLOUD_SERVICES
        FROM SNOWFLAKE.ACCOUNT_USAGE.METERING_DAILY_HISTORY
        WHERE SERVICE_TYPE = 'SENSITIVE_DATA_CLASSIFICATION'
        ORDER BY USAGE_DATE DESC
        LIMIT 90
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_classification_runs():
    return _conn().query("""
        SELECT
            DATABASE_NAME,
            SCHEMA_NAME,
            TABLE_NAME,
            TRIGGER_TYPE,
            STATUS,
            LAST_CLASSIFIED_ON AS CLASSIFICATION_RUN_START_TIME,
            LAST_CLASSIFICATION_ATTEMPT AS CLASSIFICATION_RUN_END_TIME
        FROM SNOWFLAKE.ACCOUNT_USAGE.DATA_CLASSIFICATION_LATEST
        ORDER BY LAST_CLASSIFIED_ON DESC NULLS LAST
        LIMIT 200
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_masking_policy_refs():
    return _conn().query("""
        SELECT
            POLICY_NAME,
            POLICY_KIND,
            REF_DATABASE_NAME AS DATABASE_NAME,
            REF_SCHEMA_NAME AS SCHEMA_NAME,
            REF_ENTITY_NAME AS TABLE_NAME,
            REF_COLUMN_NAME AS COLUMN_NAME,
            TAG_NAME
        FROM SNOWFLAKE.ACCOUNT_USAGE.POLICY_REFERENCES
        WHERE POLICY_KIND = 'MASKING_POLICY'
            AND TAG_DATABASE = 'GOVERNANCE'
        ORDER BY REF_DATABASE_NAME, REF_SCHEMA_NAME, REF_ENTITY_NAME
        LIMIT 500
    """)


def clear_all_caches():
    get_databases.clear()
    get_tag_summary.clear()
    get_sensitive_columns.clear()
    get_table_classifications.clear()
    get_classification_costs.clear()
    get_classification_runs.clear()
    get_masking_policy_refs.clear()
    get_unclassified_tables.clear()
    get_classification_freshness.clear()
    get_unprotected_sensitive_columns.clear()
    get_new_unclassified_objects.clear()
    get_sensitive_column_access_log.clear()
    get_grants_on_sensitive_tables.clear()
    get_recommendation_candidates.clear()


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_unclassified_tables():
    return _conn().query("""
        SELECT
            t.TABLE_CATALOG AS DATABASE_NAME,
            t.TABLE_SCHEMA AS SCHEMA_NAME,
            t.TABLE_NAME,
            t.TABLE_TYPE,
            t.ROW_COUNT,
            t.CREATED
        FROM SNOWFLAKE.ACCOUNT_USAGE.TABLES t
        LEFT JOIN (
            SELECT DISTINCT
                OBJECT_DATABASE,
                OBJECT_SCHEMA,
                OBJECT_NAME
            FROM SNOWFLAKE.ACCOUNT_USAGE.TAG_REFERENCES
            WHERE TAG_NAME IN ('PERSONAL_INFO', 'PCI_DATA', 'DATA_SENSITIVITY',
                               'INFORMATION_CLASSIFICATION', 'DATA_SUBJECT')
                AND OBJECT_DELETED IS NULL
        ) tr
            ON t.TABLE_CATALOG = tr.OBJECT_DATABASE
            AND t.TABLE_SCHEMA = tr.OBJECT_SCHEMA
            AND t.TABLE_NAME = tr.OBJECT_NAME
        WHERE t.DELETED IS NULL
            AND t.TABLE_CATALOG NOT IN ('SNOWFLAKE', 'SNOWFLAKE_SAMPLE_DATA')
            AND t.TABLE_SCHEMA != 'INFORMATION_SCHEMA'
            AND tr.OBJECT_NAME IS NULL
        ORDER BY t.TABLE_CATALOG, t.TABLE_SCHEMA, t.TABLE_NAME
        LIMIT 500
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_classification_freshness():
    return _conn().query("""
        SELECT
            DATABASE_NAME,
            SCHEMA_NAME,
            TABLE_NAME,
            STATUS,
            TRIGGER_TYPE,
            LAST_CLASSIFIED_ON,
            LAST_CLASSIFICATION_ATTEMPT,
            DATEDIFF('day', LAST_CLASSIFIED_ON, CURRENT_TIMESTAMP()) AS DAYS_SINCE_CLASSIFIED
        FROM SNOWFLAKE.ACCOUNT_USAGE.DATA_CLASSIFICATION_LATEST
        ORDER BY LAST_CLASSIFIED_ON ASC NULLS FIRST
        LIMIT 500
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_unprotected_sensitive_columns():
    return _conn().query("""
        SELECT
            tr.OBJECT_DATABASE AS DATABASE_NAME,
            tr.OBJECT_SCHEMA AS SCHEMA_NAME,
            tr.OBJECT_NAME AS TABLE_NAME,
            tr.COLUMN_NAME,
            tr.TAG_NAME,
            tr.TAG_VALUE
        FROM SNOWFLAKE.ACCOUNT_USAGE.TAG_REFERENCES tr
        LEFT JOIN (
            SELECT DISTINCT
                REF_DATABASE_NAME,
                REF_SCHEMA_NAME,
                REF_ENTITY_NAME,
                REF_COLUMN_NAME
            FROM SNOWFLAKE.ACCOUNT_USAGE.POLICY_REFERENCES
            WHERE POLICY_KIND = 'MASKING_POLICY'
        ) pr
            ON tr.OBJECT_DATABASE = pr.REF_DATABASE_NAME
            AND tr.OBJECT_SCHEMA = pr.REF_SCHEMA_NAME
            AND tr.OBJECT_NAME = pr.REF_ENTITY_NAME
            AND tr.COLUMN_NAME = pr.REF_COLUMN_NAME
        WHERE tr.TAG_NAME IN ('PERSONAL_INFO', 'PCI_DATA', 'DATA_SENSITIVITY')
            AND tr.DOMAIN = 'COLUMN'
            AND tr.OBJECT_DELETED IS NULL
            AND pr.REF_COLUMN_NAME IS NULL
        ORDER BY tr.OBJECT_DATABASE, tr.OBJECT_SCHEMA, tr.OBJECT_NAME, tr.COLUMN_NAME
        LIMIT 500
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_new_unclassified_objects(days_back=7):
    return _conn().query(f"""
        SELECT
            t.TABLE_CATALOG AS DATABASE_NAME,
            t.TABLE_SCHEMA AS SCHEMA_NAME,
            t.TABLE_NAME,
            t.TABLE_TYPE,
            t.ROW_COUNT,
            t.CREATED
        FROM SNOWFLAKE.ACCOUNT_USAGE.TABLES t
        LEFT JOIN (
            SELECT DISTINCT OBJECT_DATABASE, OBJECT_SCHEMA, OBJECT_NAME
            FROM SNOWFLAKE.ACCOUNT_USAGE.TAG_REFERENCES
            WHERE TAG_NAME IN ('PERSONAL_INFO', 'PCI_DATA', 'DATA_SENSITIVITY',
                               'INFORMATION_CLASSIFICATION', 'DATA_SUBJECT')
                AND OBJECT_DELETED IS NULL
        ) tr
            ON t.TABLE_CATALOG = tr.OBJECT_DATABASE
            AND t.TABLE_SCHEMA = tr.OBJECT_SCHEMA
            AND t.TABLE_NAME = tr.OBJECT_NAME
        WHERE t.DELETED IS NULL
            AND t.TABLE_CATALOG NOT IN ('SNOWFLAKE', 'SNOWFLAKE_SAMPLE_DATA')
            AND t.TABLE_SCHEMA != 'INFORMATION_SCHEMA'
            AND tr.OBJECT_NAME IS NULL
            AND t.CREATED >= DATEADD('day', -{days_back}, CURRENT_TIMESTAMP())
        ORDER BY t.CREATED DESC
        LIMIT 200
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_sensitive_column_access_log():
    return _conn().query("""
        SELECT
            ah.QUERY_ID,
            ah.QUERY_START_TIME,
            ah.USER_NAME,
            qh.ROLE_NAME,
            doa.VALUE:objectName::STRING AS OBJECT_NAME,
            doa.VALUE:objectDomain::STRING AS OBJECT_DOMAIN,
            col.VALUE:columnName::STRING AS COLUMN_NAME
        FROM SNOWFLAKE.ACCOUNT_USAGE.ACCESS_HISTORY ah
        INNER JOIN SNOWFLAKE.ACCOUNT_USAGE.QUERY_HISTORY qh
            ON ah.QUERY_ID = qh.QUERY_ID
        ,LATERAL FLATTEN(input => ah.DIRECT_OBJECTS_ACCESSED) doa
        ,LATERAL FLATTEN(input => doa.VALUE:columns) col
        WHERE col.VALUE:columnName::STRING IN (
            SELECT DISTINCT COLUMN_NAME
            FROM SNOWFLAKE.ACCOUNT_USAGE.TAG_REFERENCES
            WHERE TAG_NAME IN ('PERSONAL_INFO', 'PCI_DATA')
                AND DOMAIN = 'COLUMN'
                AND OBJECT_DELETED IS NULL
        )
            AND ah.QUERY_START_TIME >= DATEADD('day', -7, CURRENT_TIMESTAMP())
        ORDER BY ah.QUERY_START_TIME DESC
        LIMIT 500
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_grants_on_sensitive_tables():
    return _conn().query("""
        SELECT
            g.GRANTEE_NAME AS ROLE_NAME,
            g.PRIVILEGE,
            g.TABLE_CATALOG AS DATABASE_NAME,
            g.TABLE_SCHEMA AS SCHEMA_NAME,
            g.NAME AS TABLE_NAME,
            tr.TAG_NAME,
            tr.TAG_VALUE
        FROM SNOWFLAKE.ACCOUNT_USAGE.GRANTS_TO_ROLES g
        INNER JOIN (
            SELECT DISTINCT OBJECT_DATABASE, OBJECT_SCHEMA, OBJECT_NAME, TAG_NAME, TAG_VALUE
            FROM SNOWFLAKE.ACCOUNT_USAGE.TAG_REFERENCES
            WHERE TAG_NAME IN ('PERSONAL_INFO', 'PCI_DATA', 'DATA_SENSITIVITY')
                AND DOMAIN IN ('TABLE', 'COLUMN')
                AND OBJECT_DELETED IS NULL
        ) tr
            ON g.TABLE_CATALOG = tr.OBJECT_DATABASE
            AND g.TABLE_SCHEMA = tr.OBJECT_SCHEMA
            AND g.NAME = tr.OBJECT_NAME
        WHERE g.GRANTED_ON = 'TABLE'
            AND g.PRIVILEGE IN ('SELECT', 'INSERT', 'UPDATE', 'DELETE', 'TRUNCATE',
                                'REFERENCES', 'OWNERSHIP', 'ALL', 'ALL PRIVILEGES')
            AND g.DELETED_ON IS NULL
        ORDER BY g.TABLE_CATALOG, g.TABLE_SCHEMA, g.NAME, g.GRANTEE_NAME
        LIMIT 500
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_recommendation_candidates():
    return _conn().query("""
        SELECT
            t.TABLE_CATALOG AS DATABASE_NAME,
            t.TABLE_SCHEMA AS SCHEMA_NAME,
            t.TABLE_NAME,
            t.ROW_COUNT,
            t.CREATED,
            COALESCE(ah.ACCESS_COUNT, 0) AS ACCESS_COUNT
        FROM SNOWFLAKE.ACCOUNT_USAGE.TABLES t
        LEFT JOIN (
            SELECT DISTINCT OBJECT_DATABASE, OBJECT_SCHEMA, OBJECT_NAME
            FROM SNOWFLAKE.ACCOUNT_USAGE.TAG_REFERENCES
            WHERE TAG_NAME IN ('PERSONAL_INFO', 'PCI_DATA', 'DATA_SENSITIVITY',
                               'INFORMATION_CLASSIFICATION', 'DATA_SUBJECT')
                AND OBJECT_DELETED IS NULL
        ) tr
            ON t.TABLE_CATALOG = tr.OBJECT_DATABASE
            AND t.TABLE_SCHEMA = tr.OBJECT_SCHEMA
            AND t.TABLE_NAME = tr.OBJECT_NAME
        LEFT JOIN (
            SELECT
                doa.VALUE:objectName::STRING AS TABLE_NAME,
                SPLIT_PART(doa.VALUE:objectName::STRING, '.', 1) AS DB_NAME,
                SPLIT_PART(doa.VALUE:objectName::STRING, '.', 2) AS SCHEMA_NAME,
                SPLIT_PART(doa.VALUE:objectName::STRING, '.', 3) AS TBL_NAME,
                COUNT(*) AS ACCESS_COUNT
            FROM SNOWFLAKE.ACCOUNT_USAGE.ACCESS_HISTORY,
                LATERAL FLATTEN(input => DIRECT_OBJECTS_ACCESSED) doa
            WHERE QUERY_START_TIME >= DATEADD('day', -30, CURRENT_TIMESTAMP())
            GROUP BY 1, 2, 3, 4
        ) ah
            ON t.TABLE_CATALOG = ah.DB_NAME
            AND t.TABLE_SCHEMA = ah.SCHEMA_NAME
            AND t.TABLE_NAME = ah.TBL_NAME
        WHERE t.DELETED IS NULL
            AND t.TABLE_CATALOG NOT IN ('SNOWFLAKE', 'SNOWFLAKE_SAMPLE_DATA')
            AND t.TABLE_SCHEMA != 'INFORMATION_SCHEMA'
            AND tr.OBJECT_NAME IS NULL
        ORDER BY ah.ACCESS_COUNT DESC NULLS LAST, t.ROW_COUNT DESC NULLS LAST
        LIMIT 100
    """)


# ============================================================
# FinOps Queries
# ============================================================

@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_warehouse_credit_usage(days_back=30):
    return _conn().query(f"""
        SELECT
            WAREHOUSE_NAME,
            DATE_TRUNC('day', START_TIME) AS USAGE_DATE,
            SUM(CREDITS_USED) AS CREDITS_USED,
            SUM(CREDITS_USED_COMPUTE) AS CREDITS_COMPUTE,
            SUM(CREDITS_USED_CLOUD_SERVICES) AS CREDITS_CLOUD
        FROM SNOWFLAKE.ACCOUNT_USAGE.WAREHOUSE_METERING_HISTORY
        WHERE START_TIME >= DATEADD('day', -{days_back}, CURRENT_TIMESTAMP())
        GROUP BY WAREHOUSE_NAME, USAGE_DATE
        ORDER BY USAGE_DATE DESC, CREDITS_USED DESC
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_overall_credit_usage(days_back=30):
    return _conn().query(f"""
        SELECT
            SERVICE_TYPE,
            USAGE_DATE,
            CREDITS_USED,
            CREDITS_USED_COMPUTE,
            CREDITS_USED_CLOUD_SERVICES
        FROM SNOWFLAKE.ACCOUNT_USAGE.METERING_DAILY_HISTORY
        WHERE USAGE_DATE >= DATEADD('day', -{days_back}, CURRENT_DATE())
        ORDER BY USAGE_DATE DESC, CREDITS_USED DESC
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_storage_usage():
    return _conn().query("""
        SELECT
            USAGE_DATE,
            STORAGE_BYTES / POWER(1024, 3) AS STORAGE_TB,
            STAGE_BYTES / POWER(1024, 3) AS STAGE_TB,
            FAILSAFE_BYTES / POWER(1024, 3) AS FAILSAFE_TB
        FROM SNOWFLAKE.ACCOUNT_USAGE.STORAGE_USAGE
        WHERE USAGE_DATE >= DATEADD('day', -90, CURRENT_DATE())
        ORDER BY USAGE_DATE DESC
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_database_storage():
    return _conn().query("""
        SELECT
            DATABASE_NAME,
            USAGE_DATE,
            AVERAGE_DATABASE_BYTES / POWER(1024, 3) AS DATABASE_TB,
            AVERAGE_FAILSAFE_BYTES / POWER(1024, 3) AS FAILSAFE_TB
        FROM SNOWFLAKE.ACCOUNT_USAGE.DATABASE_STORAGE_USAGE_HISTORY
        WHERE USAGE_DATE >= DATEADD('day', -30, CURRENT_DATE())
        ORDER BY USAGE_DATE DESC, DATABASE_TB DESC
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_expensive_queries(days_back=7, limit=50):
    return _conn().query(f"""
        SELECT
            QUERY_ID,
            QUERY_TEXT,
            USER_NAME,
            ROLE_NAME,
            WAREHOUSE_NAME,
            DATABASE_NAME,
            EXECUTION_STATUS,
            TOTAL_ELAPSED_TIME / 1000 AS ELAPSED_SEC,
            CREDITS_USED_CLOUD_SERVICES,
            BYTES_SCANNED / POWER(1024, 3) AS GB_SCANNED,
            ROWS_PRODUCED,
            PARTITIONS_SCANNED,
            PARTITIONS_TOTAL,
            START_TIME
        FROM SNOWFLAKE.ACCOUNT_USAGE.QUERY_HISTORY
        WHERE START_TIME >= DATEADD('day', -{days_back}, CURRENT_TIMESTAMP())
            AND EXECUTION_STATUS = 'SUCCESS'
            AND TOTAL_ELAPSED_TIME > 0
        ORDER BY TOTAL_ELAPSED_TIME DESC
        LIMIT {limit}
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_user_credit_consumption(days_back=30):
    return _conn().query(f"""
        SELECT
            qh.USER_NAME,
            qh.WAREHOUSE_NAME,
            COUNT(*) AS QUERY_COUNT,
            SUM(qh.TOTAL_ELAPSED_TIME) / 1000 / 60 AS TOTAL_MINUTES,
            AVG(qh.TOTAL_ELAPSED_TIME) / 1000 AS AVG_ELAPSED_SEC
        FROM SNOWFLAKE.ACCOUNT_USAGE.QUERY_HISTORY qh
        WHERE qh.START_TIME >= DATEADD('day', -{days_back}, CURRENT_TIMESTAMP())
            AND qh.EXECUTION_STATUS = 'SUCCESS'
        GROUP BY qh.USER_NAME, qh.WAREHOUSE_NAME
        ORDER BY TOTAL_MINUTES DESC
        LIMIT 100
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_serverless_costs(days_back=30):
    return _conn().query(f"""
        SELECT
            SERVICE_TYPE,
            USAGE_DATE,
            SUM(CREDITS_USED) AS CREDITS_USED
        FROM SNOWFLAKE.ACCOUNT_USAGE.METERING_DAILY_HISTORY
        WHERE SERVICE_TYPE NOT IN ('WAREHOUSE_METERING')
            AND USAGE_DATE >= DATEADD('day', -{days_back}, CURRENT_DATE())
        GROUP BY SERVICE_TYPE, USAGE_DATE
        ORDER BY USAGE_DATE DESC, CREDITS_USED DESC
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_warehouse_utilization(days_back=7):
    return _conn().query(f"""
        SELECT
            WAREHOUSE_NAME,
            AVG(AVG_RUNNING) AS AVG_RUNNING,
            AVG(AVG_QUEUED_LOAD) AS AVG_QUEUED,
            AVG(AVG_QUEUED_PROVISIONING) AS AVG_PROVISIONING,
            AVG(AVG_BLOCKED) AS AVG_BLOCKED
        FROM SNOWFLAKE.ACCOUNT_USAGE.WAREHOUSE_LOAD_HISTORY
        WHERE START_TIME >= DATEADD('day', -{days_back}, CURRENT_TIMESTAMP())
        GROUP BY WAREHOUSE_NAME
        ORDER BY AVG_RUNNING DESC
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_daily_credit_totals(days_back=90):
    return _conn().query(f"""
        SELECT
            USAGE_DATE,
            SUM(CREDITS_USED) AS TOTAL_CREDITS
        FROM SNOWFLAKE.ACCOUNT_USAGE.METERING_DAILY_HISTORY
        WHERE USAGE_DATE >= DATEADD('day', -{days_back}, CURRENT_DATE())
        GROUP BY USAGE_DATE
        ORDER BY USAGE_DATE
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_query_errors(days_back=7):
    return _conn().query(f"""
        SELECT
            QUERY_ID,
            USER_NAME,
            ROLE_NAME,
            WAREHOUSE_NAME,
            DATABASE_NAME,
            EXECUTION_STATUS,
            ERROR_CODE,
            ERROR_MESSAGE,
            TOTAL_ELAPSED_TIME / 1000 AS ELAPSED_SEC,
            START_TIME
        FROM SNOWFLAKE.ACCOUNT_USAGE.QUERY_HISTORY
        WHERE START_TIME >= DATEADD('day', -{days_back}, CURRENT_TIMESTAMP())
            AND EXECUTION_STATUS != 'SUCCESS'
        ORDER BY START_TIME DESC
        LIMIT 500
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_task_history(days_back=7):
    return _conn().query(f"""
        SELECT
            DATABASE_NAME,
            SCHEMA_NAME,
            NAME AS TASK_NAME,
            STATE,
            SCHEDULED_TIME,
            COMPLETED_TIME,
            ERROR_CODE,
            ERROR_MESSAGE,
            DATEDIFF('second', SCHEDULED_TIME, COMPLETED_TIME) AS DURATION_SEC
        FROM SNOWFLAKE.ACCOUNT_USAGE.TASK_HISTORY
        WHERE SCHEDULED_TIME >= DATEADD('day', -{days_back}, CURRENT_TIMESTAMP())
        ORDER BY SCHEDULED_TIME DESC
        LIMIT 500
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_idle_warehouses(days_back=7):
    return _conn().query(f"""
        SELECT
            wm.WAREHOUSE_NAME,
            SUM(wm.CREDITS_USED) AS CREDITS_USED,
            COUNT(DISTINCT DATE_TRUNC('hour', wm.START_TIME)) AS ACTIVE_HOURS,
            COALESCE(qc.QUERY_COUNT, 0) AS QUERY_COUNT
        FROM SNOWFLAKE.ACCOUNT_USAGE.WAREHOUSE_METERING_HISTORY wm
        LEFT JOIN (
            SELECT
                WAREHOUSE_NAME,
                COUNT(*) AS QUERY_COUNT
            FROM SNOWFLAKE.ACCOUNT_USAGE.QUERY_HISTORY
            WHERE START_TIME >= DATEADD('day', -{days_back}, CURRENT_TIMESTAMP())
                AND EXECUTION_STATUS = 'SUCCESS'
            GROUP BY WAREHOUSE_NAME
        ) qc ON wm.WAREHOUSE_NAME = qc.WAREHOUSE_NAME
        WHERE wm.START_TIME >= DATEADD('day', -{days_back}, CURRENT_TIMESTAMP())
        GROUP BY wm.WAREHOUSE_NAME, qc.QUERY_COUNT
        ORDER BY CREDITS_USED DESC
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_cost_by_role(days_back=30):
    return _conn().query(f"""
        SELECT
            qh.ROLE_NAME,
            qh.WAREHOUSE_NAME,
            COUNT(*) AS QUERY_COUNT,
            SUM(qh.TOTAL_ELAPSED_TIME) / 1000 / 60 AS TOTAL_MINUTES,
            SUM(qh.CREDITS_USED_CLOUD_SERVICES) AS CLOUD_CREDITS
        FROM SNOWFLAKE.ACCOUNT_USAGE.QUERY_HISTORY qh
        WHERE qh.START_TIME >= DATEADD('day', -{days_back}, CURRENT_TIMESTAMP())
            AND qh.EXECUTION_STATUS = 'SUCCESS'
        GROUP BY qh.ROLE_NAME, qh.WAREHOUSE_NAME
        ORDER BY TOTAL_MINUTES DESC
        LIMIT 200
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_role_hierarchy():
    return _conn().query("""
        SELECT
            GRANTEE_NAME AS CHILD_ROLE,
            NAME AS PARENT_ROLE,
            GRANTED_ON AS ROLE_TYPE,
            GRANTED_TO AS GRANTEE_TYPE,
            TABLE_CATALOG AS DATABASE_CONTEXT,
            GRANTED_BY,
            CREATED_ON
        FROM SNOWFLAKE.ACCOUNT_USAGE.GRANTS_TO_ROLES
        WHERE GRANTED_ON IN ('ROLE', 'DATABASE_ROLE', 'INSTANCE_ROLE')
            AND DELETED_ON IS NULL
        ORDER BY GRANTED_ON, PARENT_ROLE, CHILD_ROLE
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_tag_changes(days_back=30):
    return _conn().query(f"""
        SELECT
            QUERY_ID,
            USER_NAME,
            ROLE_NAME,
            QUERY_TEXT,
            START_TIME
        FROM SNOWFLAKE.ACCOUNT_USAGE.QUERY_HISTORY
        WHERE START_TIME >= DATEADD('day', -{days_back}, CURRENT_TIMESTAMP())
            AND EXECUTION_STATUS = 'SUCCESS'
            AND (QUERY_TEXT ILIKE '%UNSET TAG%'
                 OR QUERY_TEXT ILIKE '%ALTER%TAG%SET%'
                 OR QUERY_TEXT ILIKE '%DROP TAG%')
        ORDER BY START_TIME DESC
        LIMIT 200
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_privileged_access_report(days_back=30):
    return _conn().query(f"""
        SELECT
            g.GRANTEE_NAME AS ROLE_NAME,
            g.PRIVILEGE,
            g.GRANTED_ON AS OBJECT_TYPE,
            g.NAME AS OBJECT_NAME,
            g.TABLE_CATALOG AS DATABASE_NAME,
            g.TABLE_SCHEMA AS SCHEMA_NAME,
            g.GRANTED_BY,
            g.GRANT_OPTION,
            g.CREATED_ON
        FROM SNOWFLAKE.ACCOUNT_USAGE.GRANTS_TO_ROLES g
        WHERE g.PRIVILEGE IN (
            'OWNERSHIP', 'MANAGE GRANTS', 'CREATE ROLE', 'CREATE USER',
            'CREATE DATABASE', 'CREATE WAREHOUSE', 'CREATE INTEGRATION',
            'MONITOR', 'EXECUTE TASK', 'EXECUTE MANAGED TASK',
            'IMPORT SHARE', 'CREATE SHARE', 'APPLY MASKING POLICY',
            'APPLY ROW ACCESS POLICY', 'APPLY TAG', 'OVERRIDE SHARE RESTRICTIONS',
            'CREATE NETWORK POLICY', 'ATTACH POLICY', 'CREATE ACCOUNT',
            'DELETE', 'INSERT', 'UPDATE', 'TRUNCATE', 'ALL', 'ALL PRIVILEGES'
        )
            AND g.DELETED_ON IS NULL
            AND g.CREATED_ON >= DATEADD('day', -{days_back}, CURRENT_TIMESTAMP())
        ORDER BY g.CREATED_ON DESC
        LIMIT 1000
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_all_privileged_grants():
    return _conn().query("""
        SELECT
            g.GRANTEE_NAME AS ROLE_NAME,
            g.PRIVILEGE,
            g.GRANTED_ON AS OBJECT_TYPE,
            g.NAME AS OBJECT_NAME,
            g.TABLE_CATALOG AS DATABASE_NAME,
            g.TABLE_SCHEMA AS SCHEMA_NAME,
            g.GRANTED_BY,
            g.GRANT_OPTION,
            g.CREATED_ON
        FROM SNOWFLAKE.ACCOUNT_USAGE.GRANTS_TO_ROLES g
        WHERE g.PRIVILEGE IN (
            'OWNERSHIP', 'MANAGE GRANTS', 'CREATE ROLE', 'CREATE USER',
            'CREATE DATABASE', 'CREATE WAREHOUSE', 'CREATE INTEGRATION',
            'MONITOR', 'EXECUTE TASK', 'EXECUTE MANAGED TASK',
            'IMPORT SHARE', 'CREATE SHARE', 'APPLY MASKING POLICY',
            'APPLY ROW ACCESS POLICY', 'APPLY TAG', 'OVERRIDE SHARE RESTRICTIONS',
            'CREATE NETWORK POLICY', 'ATTACH POLICY', 'CREATE ACCOUNT',
            'DELETE', 'INSERT', 'UPDATE', 'TRUNCATE', 'ALL', 'ALL PRIVILEGES'
        )
            AND g.DELETED_ON IS NULL
        ORDER BY g.CREATED_ON DESC
        LIMIT 2000
    """)


# ============================================================
# Login, Network, Replication & Data Sharing Queries
# ============================================================

@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_login_history(days_back=7):
    return _conn().query(f"""
        SELECT
            EVENT_TIMESTAMP,
            USER_NAME,
            CLIENT_IP,
            REPORTED_CLIENT_TYPE,
            FIRST_AUTHENTICATION_FACTOR,
            SECOND_AUTHENTICATION_FACTOR,
            IS_SUCCESS,
            ERROR_CODE,
            ERROR_MESSAGE
        FROM SNOWFLAKE.ACCOUNT_USAGE.LOGIN_HISTORY
        WHERE EVENT_TIMESTAMP >= DATEADD('day', -{days_back}, CURRENT_TIMESTAMP())
        ORDER BY EVENT_TIMESTAMP DESC
        LIMIT 1000
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_session_history(days_back=7):
    return _conn().query(f"""
        SELECT
            USER_NAME,
            SESSION_ID,
            CREATED_ON,
            AUTHENTICATION_METHOD,
            CLIENT_APPLICATION_ID,
            CLIENT_ENVIRONMENT
        FROM SNOWFLAKE.ACCOUNT_USAGE.SESSIONS
        WHERE CREATED_ON >= DATEADD('day', -{days_back}, CURRENT_TIMESTAMP())
        ORDER BY CREATED_ON DESC
        LIMIT 1000
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_network_policies():
    return _conn().query("""
        SELECT
            NAME AS POLICY_NAME,
            OWNER AS POLICY_OWNER,
            CREATED,
            LAST_ALTERED,
            COMMENT,
            ALLOWED_IP_LIST,
            BLOCKED_IP_LIST
        FROM SNOWFLAKE.ACCOUNT_USAGE.NETWORK_POLICIES
        WHERE DELETED IS NULL
        ORDER BY CREATED DESC
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_network_rules():
    return _conn().query("""
        SELECT
            NAME AS RULE_NAME,
            DATABASE,
            SCHEMA,
            OWNER,
            TYPE,
            MODE,
            VALUE_LIST,
            CREATED
        FROM SNOWFLAKE.ACCOUNT_USAGE.NETWORK_RULES
        WHERE DELETED IS NULL
        ORDER BY CREATED DESC
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_replication_usage(days_back=30):
    return _conn().query(f"""
        SELECT
            DATABASE_NAME,
            CREDITS_USED,
            BYTES_TRANSFERRED,
            START_TIME,
            END_TIME
        FROM SNOWFLAKE.ACCOUNT_USAGE.REPLICATION_USAGE_HISTORY
        WHERE START_TIME >= DATEADD('day', -{days_back}, CURRENT_TIMESTAMP())
        ORDER BY START_TIME DESC
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_data_sharing_usage(days_back=30):
    return _conn().query(f"""
        SELECT
            APPLICATION_NAME,
            LISTING_GLOBAL_NAME,
            USAGE_DATE,
            CREDITS_USED,
            STORAGE_BYTES / POWER(1024, 2) AS STORAGE_MB
        FROM SNOWFLAKE.ACCOUNT_USAGE.APPLICATION_DAILY_USAGE_HISTORY
        WHERE USAGE_DATE >= DATEADD('day', -{days_back}, CURRENT_DATE())
        ORDER BY USAGE_DATE DESC
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_shares():
    return _conn().query("""
        SELECT
            NAME AS SHARE_NAME,
            DATABASE_NAME,
            OWNER,
            TARGET_ACCOUNTS,
            LISTING_GLOBAL_NAME,
            SECURE_OBJECTS_ONLY,
            CREATED_ON,
            COMMENT
        FROM SNOWFLAKE.ACCOUNT_USAGE.SHARES
        WHERE DELETED_ON IS NULL
        ORDER BY CREATED_ON DESC
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_warehouse_tag_mapping():
    """Maps warehouses to tags by joining warehouse metering with tag references on databases."""
    return _conn().query("""
        SELECT DISTINCT
            wm.WAREHOUSE_NAME,
            tr.TAG_NAME,
            tr.TAG_VALUE,
            tr.OBJECT_DATABASE AS DATABASE_NAME
        FROM SNOWFLAKE.ACCOUNT_USAGE.WAREHOUSE_METERING_HISTORY wm
        INNER JOIN SNOWFLAKE.ACCOUNT_USAGE.QUERY_HISTORY qh
            ON wm.WAREHOUSE_NAME = qh.WAREHOUSE_NAME
            AND DATE_TRUNC('day', wm.START_TIME) = DATE_TRUNC('day', qh.START_TIME)
        INNER JOIN (
            SELECT DISTINCT OBJECT_DATABASE, TAG_NAME, TAG_VALUE
            FROM SNOWFLAKE.ACCOUNT_USAGE.TAG_REFERENCES
            WHERE OBJECT_DELETED IS NULL
                AND TAG_NAME IN ('PERSONAL_INFO', 'PCI_DATA', 'DATA_SENSITIVITY',
                                 'INFORMATION_CLASSIFICATION', 'DATA_SUBJECT')
        ) tr
            ON qh.DATABASE_NAME = tr.OBJECT_DATABASE
        WHERE wm.START_TIME >= DATEADD('day', -30, CURRENT_TIMESTAMP())
            AND qh.START_TIME >= DATEADD('day', -30, CURRENT_TIMESTAMP())
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_time_travel_retention():
    return _conn().query("""
        SELECT
            TABLE_CATALOG AS DATABASE_NAME,
            TABLE_SCHEMA AS SCHEMA_NAME,
            TABLE_NAME,
            TABLE_TYPE,
            RETENTION_TIME,
            ROW_COUNT,
            BYTES / POWER(1024, 2) AS SIZE_MB,
            CREATED
        FROM SNOWFLAKE.ACCOUNT_USAGE.TABLES
        WHERE DELETED IS NULL
            AND TABLE_CATALOG NOT IN ('SNOWFLAKE', 'SNOWFLAKE_SAMPLE_DATA')
            AND TABLE_SCHEMA != 'INFORMATION_SCHEMA'
        ORDER BY RETENTION_TIME DESC, SIZE_MB DESC
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_time_travel_storage():
    return _conn().query("""
        SELECT
            TABLE_CATALOG AS DATABASE_NAME,
            TABLE_SCHEMA AS SCHEMA_NAME,
            TABLE_NAME,
            ACTIVE_BYTES / POWER(1024, 2) AS ACTIVE_MB,
            TIME_TRAVEL_BYTES / POWER(1024, 2) AS TIME_TRAVEL_MB,
            FAILSAFE_BYTES / POWER(1024, 2) AS FAILSAFE_MB,
            RETAINED_FOR_CLONE_BYTES / POWER(1024, 2) AS CLONE_MB
        FROM SNOWFLAKE.ACCOUNT_USAGE.TABLE_STORAGE_METRICS
        WHERE TABLE_CATALOG NOT IN ('SNOWFLAKE', 'SNOWFLAKE_SAMPLE_DATA')
            AND TABLE_DROPPED IS NULL
            AND TABLE_SCHEMA != 'INFORMATION_SCHEMA'
            AND ID IN (
                SELECT MAX(ID)
                FROM SNOWFLAKE.ACCOUNT_USAGE.TABLE_STORAGE_METRICS
                WHERE TABLE_DROPPED IS NULL
                GROUP BY TABLE_CATALOG, TABLE_SCHEMA, TABLE_NAME
            )
        ORDER BY TIME_TRAVEL_MB DESC, FAILSAFE_MB DESC
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_database_retention_settings():
    return _conn().query("""
        SELECT
            DATABASE_NAME,
            RETENTION_TIME AS DB_RETENTION_DAYS,
            TYPE AS DB_TYPE,
            IS_TRANSIENT,
            CREATED
        FROM SNOWFLAKE.ACCOUNT_USAGE.DATABASES
        WHERE DELETED IS NULL
            AND DATABASE_NAME NOT IN ('SNOWFLAKE', 'SNOWFLAKE_SAMPLE_DATA')
        ORDER BY DATABASE_NAME
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_transient_tables():
    return _conn().query("""
        SELECT
            TABLE_CATALOG AS DATABASE_NAME,
            TABLE_SCHEMA AS SCHEMA_NAME,
            TABLE_NAME,
            TABLE_TYPE,
            IS_TRANSIENT,
            RETENTION_TIME,
            ROW_COUNT,
            BYTES / POWER(1024, 2) AS SIZE_MB,
            CREATED
        FROM SNOWFLAKE.ACCOUNT_USAGE.TABLES
        WHERE DELETED IS NULL
            AND TABLE_CATALOG NOT IN ('SNOWFLAKE', 'SNOWFLAKE_SAMPLE_DATA')
            AND TABLE_SCHEMA != 'INFORMATION_SCHEMA'
        ORDER BY IS_TRANSIENT DESC, SIZE_MB DESC
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_dropped_objects_storage():
    return _conn().query("""
        SELECT
            TABLE_CATALOG AS DATABASE_NAME,
            TABLE_SCHEMA AS SCHEMA_NAME,
            TABLE_NAME,
            ACTIVE_BYTES / POWER(1024, 2) AS ACTIVE_MB,
            TIME_TRAVEL_BYTES / POWER(1024, 2) AS TIME_TRAVEL_MB,
            FAILSAFE_BYTES / POWER(1024, 2) AS FAILSAFE_MB
        FROM SNOWFLAKE.ACCOUNT_USAGE.TABLE_STORAGE_METRICS
        WHERE TABLE_DROPPED IS NOT NULL
            AND (TIME_TRAVEL_BYTES > 0 OR FAILSAFE_BYTES > 0)
        ORDER BY TIME_TRAVEL_MB DESC, FAILSAFE_MB DESC
        LIMIT 200
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_clone_storage():
    return _conn().query("""
        SELECT
            TABLE_CATALOG AS DATABASE_NAME,
            TABLE_SCHEMA AS SCHEMA_NAME,
            TABLE_NAME,
            ACTIVE_BYTES / POWER(1024, 2) AS ACTIVE_MB,
            RETAINED_FOR_CLONE_BYTES / POWER(1024, 2) AS CLONE_RETAINED_MB,
            IS_TRANSIENT
        FROM SNOWFLAKE.ACCOUNT_USAGE.TABLE_STORAGE_METRICS
        WHERE RETAINED_FOR_CLONE_BYTES > 0
            AND TABLE_DROPPED IS NULL
            AND TABLE_CATALOG NOT IN ('SNOWFLAKE', 'SNOWFLAKE_SAMPLE_DATA')
        ORDER BY CLONE_RETAINED_MB DESC
        LIMIT 200
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_change_tracking_tables():
    return _conn().query("""
        SELECT
            TABLE_CATALOG AS DATABASE_NAME,
            TABLE_SCHEMA AS SCHEMA_NAME,
            TABLE_NAME,
            TABLE_TYPE,
            CHANGE_TRACKING,
            ROW_COUNT,
            BYTES / POWER(1024, 2) AS SIZE_MB,
            CREATED
        FROM SNOWFLAKE.ACCOUNT_USAGE.TABLES
        WHERE DELETED IS NULL
            AND TABLE_CATALOG NOT IN ('SNOWFLAKE', 'SNOWFLAKE_SAMPLE_DATA')
            AND TABLE_SCHEMA != 'INFORMATION_SCHEMA'
            AND CHANGE_TRACKING = 'ON'
        ORDER BY SIZE_MB DESC
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_materialized_views():
    return _conn().query("""
        SELECT
            TABLE_CATALOG AS DATABASE_NAME,
            TABLE_SCHEMA AS SCHEMA_NAME,
            TABLE_NAME,
            IS_SECURE,
            CREATED,
            LAST_ALTERED
        FROM SNOWFLAKE.ACCOUNT_USAGE.VIEWS
        WHERE DELETED IS NULL
            AND IS_MATERIALIZED = 'YES'
            AND TABLE_CATALOG NOT IN ('SNOWFLAKE', 'SNOWFLAKE_SAMPLE_DATA')
        ORDER BY LAST_ALTERED DESC
    """)


@st.cache_data(ttl=timedelta(minutes=5), show_spinner=False)
def get_dynamic_tables():
    return _conn().query("""
        SELECT
            DATABASE_NAME,
            SCHEMA_NAME,
            NAME AS TABLE_NAME,
            TARGET_LAG,
            REFRESH_MODE,
            SCHEDULING_STATE,
            IS_ICEBERG,
            CREATED_ON
        FROM SNOWFLAKE.ACCOUNT_USAGE.DYNAMIC_TABLES
        WHERE DELETED IS NULL
        ORDER BY CREATED_ON DESC
    """)
