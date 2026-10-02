# -*- coding: utf-8 -*-

import json
import sqlite3


class _AutoClosingConnection(sqlite3.Connection):
    """SQLite connection that closes itself when used as a context manager."""

    def __exit__(self, exc_type, exc_value, traceback):
        try:
            return super().__exit__(exc_type, exc_value, traceback)
        finally:
            self.close()
from contextlib import closing
from pathlib import Path
from datetime import datetime, timezone
from database_sql import (
    begin_write_transaction,
    configure_connection_defaults,
    connection_uses_postgres,
    has_unique_index,
    open_store_connection,
    table_columns,
    execute_insert_returning_id,
)



BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "marketing_agent_memory.db"


class MemoryStore:
    """
    MRHOMES Marketing Agent persistent memory store.

    Phase 1-D:
    - Shared Memory logs
    - Approval history
    - Runtime approval state
    """

    def __init__(self, db_path=None):
        self.db_path = Path(db_path) if db_path else DB_PATH
        self._migrate_delivery_receipts_schema_if_needed()
        self._initialize()
        self._migrate_phase3finala_schema_if_needed()

    def _migrate_phase3finala_schema_if_needed(self):
        """Idempotently add Phase 3-FINAL-A LIVE safety schema."""
        conn = self._connect()
        try:
            columns = set(
                table_columns(
                    conn,
                    "marketing_delivery_receipts",
                )
            )
            additions = (
                ("execution_mode", "TEXT NOT NULL DEFAULT 'NO_NETWORK'"),
                ("provider_request_id", "TEXT NOT NULL DEFAULT ''"),
                ("provider_http_status", "INTEGER"),
                ("published_at", "TEXT NOT NULL DEFAULT ''"),
                ("permalink", "TEXT NOT NULL DEFAULT ''"),
                ("failure_class", "TEXT NOT NULL DEFAULT ''"),
                ("safe_error_code", "TEXT NOT NULL DEFAULT ''"),
                ("safe_error_message", "TEXT NOT NULL DEFAULT ''"),
            )
            for name, declaration in additions:
                if name not in columns:
                    conn.execute(
                        f"ALTER TABLE marketing_delivery_receipts "
                        f"ADD COLUMN {name} {declaration}"
                    )
            conn.commit()
        finally:
            conn.close()

    # =====================================================
    # Connection
    # =====================================================

    def _connect(self):
        conn = open_store_connection(
            str(self.db_path),
        )
        configure_connection_defaults(conn)
        return conn

    def _now(self):
        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def _has_single_column_unique_index(
        conn,
        table_name,
        column_name,
    ):
        return has_unique_index(
            conn,
            table_name,
            column_name,
        )

    def _migrate_delivery_receipts_schema_if_needed(self):
        """Atomically upgrade legacy Phase 3-I receipt identity.

        The legacy table used Job-level idempotency_key as UNIQUE. Phase
        3-L.1 preserves that value as a repeatable trace and moves immutable
        receipt uniqueness to execution_attempt_key.
        """
        if not self.db_path.exists():
            return

        conn = open_store_connection(str(self.db_path))
        try:
            if connection_uses_postgres(conn):
                return
            conn.execute("PRAGMA journal_mode=WAL")
            table = conn.execute(
                """
                SELECT name
                FROM sqlite_master
                WHERE type = 'table'
                  AND name = 'marketing_delivery_receipts'
                LIMIT 1
                """
            ).fetchone()
            if table is None:
                return

            columns = {
                row[1]
                for row in conn.execute(
                    "PRAGMA table_info(marketing_delivery_receipts)"
                ).fetchall()
            }
            has_attempt_key = (
                "execution_attempt_key" in columns
            )
            idempotency_is_unique = (
                self._has_single_column_unique_index(
                    conn,
                    "marketing_delivery_receipts",
                    "idempotency_key",
                )
            )
            attempt_is_unique = (
                self._has_single_column_unique_index(
                    conn,
                    "marketing_delivery_receipts",
                    "execution_attempt_key",
                )
                if has_attempt_key
                else False
            )

            if has_attempt_key:
                if idempotency_is_unique or not attempt_is_unique:
                    raise RuntimeError(
                        "DELIVERY_RECEIPT_SCHEMA_INCONSISTENT"
                    )
                return

            conn.execute("PRAGMA foreign_keys=OFF")
            conn.execute("BEGIN IMMEDIATE")
            try:
                conn.execute(
                    """
                    CREATE TABLE marketing_delivery_receipts_phase3l1 (
                        receipt_id TEXT PRIMARY KEY,
                        queue_id TEXT NOT NULL,
                        job_id TEXT NOT NULL,
                        request_id TEXT NOT NULL,
                        channel TEXT NOT NULL,
                        adapter_id TEXT NOT NULL,
                        idempotency_key TEXT NOT NULL,
                        execution_attempt_key TEXT NOT NULL UNIQUE,
                        provider_reference TEXT NOT NULL,
                        execution_status TEXT NOT NULL,
                        delivery_status TEXT NOT NULL,
                        network_used INTEGER NOT NULL DEFAULT 0,
                        error_code TEXT NOT NULL DEFAULT '',
                        retryable INTEGER NOT NULL DEFAULT 0,
                        executed_at TEXT NOT NULL,
                        recorded_at TEXT NOT NULL,
                        receipt_hash TEXT NOT NULL,
                        FOREIGN KEY(queue_id)
                            REFERENCES marketing_publish_queue(queue_id)
                            ON DELETE CASCADE,
                        FOREIGN KEY(job_id)
                            REFERENCES marketing_publisher_jobs(job_id)
                            ON DELETE CASCADE
                    )
                    """
                )

                before_count = conn.execute(
                    "SELECT COUNT(*) FROM marketing_delivery_receipts"
                ).fetchone()[0]

                conn.execute(
                    """
                    INSERT INTO marketing_delivery_receipts_phase3l1 (
                        receipt_id,
                        queue_id,
                        job_id,
                        request_id,
                        channel,
                        adapter_id,
                        idempotency_key,
                        execution_attempt_key,
                        provider_reference,
                        execution_status,
                        delivery_status,
                        network_used,
                        error_code,
                        retryable,
                        executed_at,
                        recorded_at,
                        receipt_hash
                    )
                    SELECT
                        receipt_id,
                        queue_id,
                        job_id,
                        request_id,
                        channel,
                        adapter_id,
                        idempotency_key,
                        'LEGACY:' || receipt_id,
                        provider_reference,
                        execution_status,
                        delivery_status,
                        network_used,
                        error_code,
                        retryable,
                        executed_at,
                        recorded_at,
                        receipt_hash
                    FROM marketing_delivery_receipts
                    """
                )

                after_count = conn.execute(
                    "SELECT COUNT(*) FROM marketing_delivery_receipts_phase3l1"
                ).fetchone()[0]
                invalid_keys = conn.execute(
                    """
                    SELECT COUNT(*)
                    FROM marketing_delivery_receipts_phase3l1
                    WHERE execution_attempt_key IS NULL
                       OR TRIM(execution_attempt_key) = ''
                    """
                ).fetchone()[0]
                duplicate_keys = conn.execute(
                    """
                    SELECT COUNT(*)
                    FROM (
                        SELECT execution_attempt_key
                        FROM marketing_delivery_receipts_phase3l1
                        GROUP BY execution_attempt_key
                        HAVING COUNT(*) > 1
                    )
                    """
                ).fetchone()[0]

                if (
                    before_count != after_count
                    or invalid_keys != 0
                    or duplicate_keys != 0
                ):
                    raise RuntimeError(
                        "DELIVERY_RECEIPT_MIGRATION_VALIDATION_FAILED"
                    )

                conn.execute(
                    "DROP TABLE marketing_delivery_receipts"
                )
                conn.execute(
                    """
                    ALTER TABLE marketing_delivery_receipts_phase3l1
                    RENAME TO marketing_delivery_receipts
                    """
                )

                fk_issues = list(
                    conn.execute(
                        "PRAGMA foreign_key_check(marketing_delivery_receipts)"
                    ).fetchall()
                )
                state_table = conn.execute(
                    """
                    SELECT name
                    FROM sqlite_master
                    WHERE type = 'table'
                      AND name = 'marketing_publish_states'
                    LIMIT 1
                    """
                ).fetchone()
                if state_table is not None:
                    fk_issues.extend(
                        conn.execute(
                            "PRAGMA foreign_key_check(marketing_publish_states)"
                        ).fetchall()
                    )
                if fk_issues:
                    raise RuntimeError(
                        "DELIVERY_RECEIPT_MIGRATION_FOREIGN_KEY_FAILED"
                    )

                conn.commit()
            except Exception:
                conn.rollback()
                raise
        finally:
            conn.close()

    # =====================================================
    # Schema
    # =====================================================

    def _initialize(self):
        with closing(self._connect()) as conn, conn:

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS shared_memory_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    agent_id TEXT NOT NULL,
                    agent_name TEXT NOT NULL,

                    instruction TEXT NOT NULL DEFAULT '',
                    raw_response TEXT NOT NULL DEFAULT '',
                    summary TEXT NOT NULL DEFAULT '',

                    facts_json TEXT NOT NULL DEFAULT '[]',
                    decisions_json TEXT NOT NULL DEFAULT '[]',

                    handoff TEXT NOT NULL DEFAULT '',

                    created_at TEXT NOT NULL
                )
                """
            )

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS approval_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    event_type TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    status TEXT NOT NULL,

                    reason TEXT NOT NULL DEFAULT '',
                    note TEXT NOT NULL DEFAULT '',

                    recorded_at TEXT NOT NULL
                )
                """
            )

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS content_objects (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    content_id TEXT NOT NULL,
                    content_version INTEGER NOT NULL,

                    content_body TEXT NOT NULL,
                    content_hash TEXT NOT NULL,
                    hash_algorithm TEXT NOT NULL DEFAULT 'SHA-256',

                    created_by TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,

                    status TEXT NOT NULL DEFAULT 'DRAFT',

                    UNIQUE(
                        content_id,
                        content_version
                    )
                )
                """
            )


            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS fact_versions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    fact_id TEXT NOT NULL,
                    fact_version INTEGER NOT NULL,

                    fact_key TEXT NOT NULL,
                    fact_value TEXT NOT NULL,

                    fact_hash TEXT NOT NULL,
                    hash_algorithm TEXT NOT NULL DEFAULT 'SHA-256',

                    source_type TEXT,
                    source_ref TEXT,
                    verification_status TEXT,

                    status TEXT NOT NULL DEFAULT 'CURRENT',

                    created_by TEXT,
                    created_at TEXT NOT NULL,

                    UNIQUE(
                        fact_id,
                        fact_version
                    )
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_fact_versions_fact_id
                ON fact_versions(fact_id)
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_fact_versions_hash
                ON fact_versions(fact_hash)
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_fact_versions_status
                ON fact_versions(status)
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_content_objects_content_id
                ON content_objects(content_id)
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_content_objects_hash
                ON content_objects(content_hash)
                """
            )


            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS content_fact_bindings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    content_id TEXT NOT NULL,
                    content_version INTEGER NOT NULL,

                    fact_id TEXT NOT NULL,
                    fact_version INTEGER NOT NULL,
                    fact_hash TEXT NOT NULL,

                    bound_at TEXT NOT NULL,

                    UNIQUE(
                        content_id,
                        content_version,
                        fact_id,
                        fact_version
                    )
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_content_fact_bindings_content
                ON content_fact_bindings(
                    content_id,
                    content_version
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_content_fact_bindings_fact
                ON content_fact_bindings(
                    fact_id,
                    fact_version
                )
                """
            )

            # =================================================
            # Phase 1-L-2 Source Registry Persistence
            # =================================================

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS data_sources (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    source_id TEXT NOT NULL UNIQUE,
                    source_name TEXT NOT NULL,
                    source_type TEXT NOT NULL,

                    source_uri TEXT NOT NULL DEFAULT '',
                    trust_level TEXT NOT NULL DEFAULT 'PROVIDED',

                    verification_required INTEGER NOT NULL DEFAULT 1,
                    enabled INTEGER NOT NULL DEFAULT 1,

                    metadata_json TEXT NOT NULL DEFAULT '{}',

                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_data_sources_type
                ON data_sources(source_type)
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_data_sources_enabled
                ON data_sources(enabled)
                """
            )

            # =================================================
            # Phase 1-L-3 Raw Ingestion Records
            # =================================================

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS raw_ingestion_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    ingestion_id TEXT NOT NULL UNIQUE,

                    connector_id TEXT NOT NULL,
                    source_id TEXT NOT NULL,

                    external_record_id TEXT NOT NULL,
                    source_reference TEXT NOT NULL DEFAULT '',

                    payload_json TEXT NOT NULL,
                    payload_hash TEXT NOT NULL,
                    hash_algorithm TEXT NOT NULL DEFAULT 'SHA-256',

                    verification_status TEXT NOT NULL DEFAULT 'PROVIDED',

                    retrieved_at TEXT NOT NULL,
                    ingested_at TEXT NOT NULL,

                    UNIQUE(
                        source_id,
                        external_record_id,
                        payload_hash
                    ),

                    FOREIGN KEY(source_id)
                        REFERENCES data_sources(source_id)
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_raw_ingestion_source
                ON raw_ingestion_records(source_id)
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_raw_ingestion_connector
                ON raw_ingestion_records(connector_id)
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_raw_ingestion_external
                ON raw_ingestion_records(
                    source_id,
                    external_record_id
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_raw_ingestion_hash
                ON raw_ingestion_records(payload_hash)
                """
            )

            # =================================================
            # Phase 1-L-4 Fact Provenance Bindings
            # =================================================

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS fact_provenance_bindings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    ingestion_id TEXT NOT NULL,

                    fact_id TEXT NOT NULL,
                    fact_version INTEGER NOT NULL,

                    source_id TEXT NOT NULL,
                    payload_hash TEXT NOT NULL,
                    fact_hash TEXT NOT NULL,

                    verification_status TEXT NOT NULL,

                    verified_by TEXT NOT NULL DEFAULT '',
                    verification_note TEXT NOT NULL DEFAULT '',

                    bound_at TEXT NOT NULL,

                    UNIQUE(
                        ingestion_id,
                        fact_id,
                        fact_version
                    ),

                    FOREIGN KEY(ingestion_id)
                        REFERENCES raw_ingestion_records(ingestion_id),

                    FOREIGN KEY(source_id)
                        REFERENCES data_sources(source_id)
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_fact_provenance_fact
                ON fact_provenance_bindings(
                    fact_id,
                    fact_version
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_fact_provenance_ingestion
                ON fact_provenance_bindings(
                    ingestion_id
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_fact_provenance_source
                ON fact_provenance_bindings(
                    source_id
                )
                """
            )

            # =================================================
            # Phase 1-L-6 Atomic Ingestion Batches
            # =================================================

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS ingestion_batches (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    batch_id TEXT NOT NULL UNIQUE,

                    connector_id TEXT NOT NULL,
                    source_id TEXT NOT NULL,

                    batch_hash TEXT NOT NULL,
                    hash_algorithm TEXT NOT NULL DEFAULT 'SHA-256',

                    record_count INTEGER NOT NULL,
                    inserted_count INTEGER NOT NULL DEFAULT 0,
                    idempotent_count INTEGER NOT NULL DEFAULT 0,

                    status TEXT NOT NULL DEFAULT 'COMMITTED',

                    created_at TEXT NOT NULL,
                    committed_at TEXT NOT NULL,

                    UNIQUE(
                        connector_id,
                        source_id,
                        batch_hash
                    ),

                    FOREIGN KEY(source_id)
                        REFERENCES data_sources(source_id)
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_ingestion_batches_source
                ON ingestion_batches(source_id)
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_ingestion_batches_connector
                ON ingestion_batches(connector_id)
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_ingestion_batches_hash
                ON ingestion_batches(batch_hash)
                """
            )

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS connector_failure_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    event_id TEXT NOT NULL UNIQUE,

                    connector_id TEXT NOT NULL,
                    source_id TEXT NOT NULL,

                    failure_code TEXT NOT NULL,
                    failure_message TEXT NOT NULL DEFAULT '',
                    failure_category TEXT NOT NULL DEFAULT '',
                    failure_stage TEXT NOT NULL DEFAULT '',

                    occurred_at TEXT NOT NULL,

                    recovered INTEGER NOT NULL DEFAULT 0,
                    recovered_at TEXT,
                    recovery_note TEXT NOT NULL DEFAULT ''
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_connector_failure_events_connector
                ON connector_failure_events(
                    connector_id
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_connector_failure_events_source
                ON connector_failure_events(
                    source_id
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_connector_failure_events_recovered
                ON connector_failure_events(
                    recovered
                )
                """
            )

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS orchestrator_run_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT NOT NULL UNIQUE,
                    trigger_type TEXT NOT NULL,
                    owner_id TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL,
                    started_at TEXT NOT NULL,
                    finished_at TEXT,
                    source_count INTEGER NOT NULL DEFAULT 0,
                    successful_sources INTEGER NOT NULL DEFAULT 0,
                    failed_sources INTEGER NOT NULL DEFAULT 0,
                    skipped_sources INTEGER NOT NULL DEFAULT 0,
                    auto_verified INTEGER NOT NULL DEFAULT 0,
                    results_json TEXT NOT NULL DEFAULT '{}',
                    error TEXT NOT NULL DEFAULT ''
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_orchestrator_run_history_started
                ON orchestrator_run_history(started_at)
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_orchestrator_run_history_status
                ON orchestrator_run_history(status)
                """
            )

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS runtime_locks (
                    lock_name TEXT PRIMARY KEY,
                    owner_id TEXT NOT NULL,
                    acquired_at REAL NOT NULL,
                    heartbeat_at REAL NOT NULL,
                    expires_at REAL NOT NULL
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_runtime_locks_expires
                ON runtime_locks(expires_at)
                """
            )

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS runtime_state (
                    state_key TEXT PRIMARY KEY,
                    state_value_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )

            # =================================================
            # Phase 2-A Campaign / Task Model
            # =================================================

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS marketing_campaigns (
                    campaign_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    objective TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'DRAFT',
                    priority TEXT NOT NULL DEFAULT 'NORMAL',
                    owner_agent_id TEXT NOT NULL DEFAULT '01',
                    created_by TEXT NOT NULL DEFAULT 'CEO',
                    start_at TEXT,
                    due_at TEXT,
                    metadata_json TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_marketing_campaigns_status
                ON marketing_campaigns(status)
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_marketing_campaigns_owner
                ON marketing_campaigns(owner_agent_id)
                """
            )

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS marketing_tasks (
                    task_id TEXT PRIMARY KEY,
                    campaign_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'TODO',
                    priority TEXT NOT NULL DEFAULT 'NORMAL',
                    assigned_agent_id TEXT NOT NULL DEFAULT '',
                    depends_on_json TEXT NOT NULL DEFAULT '[]',
                    input_json TEXT NOT NULL DEFAULT '{}',
                    output_json TEXT NOT NULL DEFAULT '{}',
                    due_at TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY(campaign_id)
                        REFERENCES marketing_campaigns(campaign_id)
                        ON DELETE CASCADE
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_marketing_tasks_campaign
                ON marketing_tasks(campaign_id)
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_marketing_tasks_status
                ON marketing_tasks(status)
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_marketing_tasks_agent
                ON marketing_tasks(assigned_agent_id)
                """
            )

            # =================================================
            # Phase 2-C Campaign Brief System
            # =================================================

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS marketing_campaign_briefs (
                    brief_id TEXT PRIMARY KEY,
                    campaign_id TEXT NOT NULL,
                    version INTEGER NOT NULL,
                    status TEXT NOT NULL DEFAULT 'DRAFT',
                    title TEXT NOT NULL DEFAULT '',
                    objective TEXT NOT NULL DEFAULT '',
                    target_audience_json TEXT NOT NULL DEFAULT '{}',
                    key_message TEXT NOT NULL DEFAULT '',
                    channels_json TEXT NOT NULL DEFAULT '[]',
                    offer TEXT NOT NULL DEFAULT '',
                    call_to_action TEXT NOT NULL DEFAULT '',
                    constraints_json TEXT NOT NULL DEFAULT '{}',
                    success_metrics_json TEXT NOT NULL DEFAULT '{}',
                    verification_required INTEGER NOT NULL DEFAULT 1,
                    source_task_id TEXT,
                    created_by_agent_id TEXT NOT NULL DEFAULT '01',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    UNIQUE(campaign_id, version),
                    FOREIGN KEY(campaign_id)
                        REFERENCES marketing_campaigns(campaign_id)
                        ON DELETE CASCADE,
                    FOREIGN KEY(source_task_id)
                        REFERENCES marketing_tasks(task_id)
                        ON DELETE SET NULL
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_campaign_briefs_campaign
                ON marketing_campaign_briefs(campaign_id)
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_campaign_briefs_status
                ON marketing_campaign_briefs(status)
                """
            )

            # =================================================
            # Phase 2-D Content Production Workflow
            # =================================================

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS marketing_content_workflows (
                    content_id TEXT PRIMARY KEY,
                    campaign_id TEXT NOT NULL,
                    brief_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    content_type TEXT NOT NULL DEFAULT 'POST',
                    channel TEXT NOT NULL,
                    workflow_status TEXT NOT NULL DEFAULT 'PLANNED',
                    planner_task_id TEXT NOT NULL,
                    copy_task_id TEXT NOT NULL,
                    designer_task_id TEXT NOT NULL,
                    current_version INTEGER NOT NULL DEFAULT 0,
                    plan_json TEXT NOT NULL DEFAULT '{}',
                    designer_handoff_json TEXT NOT NULL DEFAULT '{}',
                    metadata_json TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY(campaign_id)
                        REFERENCES marketing_campaigns(campaign_id)
                        ON DELETE CASCADE,
                    FOREIGN KEY(brief_id)
                        REFERENCES marketing_campaign_briefs(brief_id)
                        ON DELETE RESTRICT,
                    FOREIGN KEY(planner_task_id)
                        REFERENCES marketing_tasks(task_id)
                        ON DELETE RESTRICT,
                    FOREIGN KEY(copy_task_id)
                        REFERENCES marketing_tasks(task_id)
                        ON DELETE RESTRICT,
                    FOREIGN KEY(designer_task_id)
                        REFERENCES marketing_tasks(task_id)
                        ON DELETE RESTRICT
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_marketing_content_workflows_campaign
                ON marketing_content_workflows(campaign_id)
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_marketing_content_workflows_status
                ON marketing_content_workflows(workflow_status)
                """
            )

            # =================================================
            # Phase 2-E Creative Brief / Asset Model
            # =================================================

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS marketing_creative_briefs (
                    creative_brief_id TEXT PRIMARY KEY,
                    content_id TEXT NOT NULL,
                    campaign_id TEXT NOT NULL,
                    version INTEGER NOT NULL,
                    status TEXT NOT NULL DEFAULT 'DRAFT',
                    source_content_version INTEGER NOT NULL,
                    visual_direction_json TEXT NOT NULL DEFAULT '{}',
                    required_assets_json TEXT NOT NULL DEFAULT '[]',
                    brand_rules_json TEXT NOT NULL DEFAULT '{}',
                    dimensions_json TEXT NOT NULL DEFAULT '{}',
                    prompt_guidance TEXT NOT NULL DEFAULT '',
                    created_by_agent_id TEXT NOT NULL DEFAULT '07',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    UNIQUE(content_id, version),
                    FOREIGN KEY(content_id)
                        REFERENCES marketing_content_workflows(content_id)
                        ON DELETE CASCADE,
                    FOREIGN KEY(campaign_id)
                        REFERENCES marketing_campaigns(campaign_id)
                        ON DELETE CASCADE
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_marketing_creative_briefs_content
                ON marketing_creative_briefs(content_id)
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_marketing_creative_briefs_status
                ON marketing_creative_briefs(status)
                """
            )

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS marketing_assets (
                    asset_id TEXT PRIMARY KEY,
                    creative_brief_id TEXT NOT NULL,
                    content_id TEXT NOT NULL,
                    campaign_id TEXT NOT NULL,
                    asset_type TEXT NOT NULL,
                    asset_role TEXT NOT NULL DEFAULT '',
                    version INTEGER NOT NULL DEFAULT 1,
                    status TEXT NOT NULL DEFAULT 'REQUESTED',
                    source_content_version INTEGER NOT NULL,
                    provider TEXT NOT NULL DEFAULT '',
                    storage_uri TEXT NOT NULL DEFAULT '',
                    public_url TEXT NOT NULL DEFAULT '',
                    checksum TEXT NOT NULL DEFAULT '',
                    mime_type TEXT NOT NULL DEFAULT '',
                    width INTEGER,
                    height INTEGER,
                    metadata_json TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY(creative_brief_id)
                        REFERENCES marketing_creative_briefs(creative_brief_id)
                        ON DELETE CASCADE,
                    FOREIGN KEY(content_id)
                        REFERENCES marketing_content_workflows(content_id)
                        ON DELETE CASCADE,
                    FOREIGN KEY(campaign_id)
                        REFERENCES marketing_campaigns(campaign_id)
                        ON DELETE CASCADE
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_marketing_assets_creative_brief
                ON marketing_assets(creative_brief_id)
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_marketing_assets_content
                ON marketing_assets(content_id)
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_marketing_assets_status
                ON marketing_assets(status)
                """
            )

            # =================================================
            # Phase 2-F Claim-Level Fact Binding
            # =================================================

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS marketing_content_claims (
                    claim_id TEXT PRIMARY KEY,
                    content_id TEXT NOT NULL,
                    campaign_id TEXT NOT NULL,
                    content_version INTEGER NOT NULL,
                    claim_text TEXT NOT NULL,
                    claim_type TEXT NOT NULL DEFAULT 'FACTUAL',
                    requires_evidence INTEGER NOT NULL DEFAULT 1,
                    status TEXT NOT NULL DEFAULT 'DRAFT',
                    created_by_agent_id TEXT NOT NULL DEFAULT '06',
                    metadata_json TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY(content_id)
                        REFERENCES marketing_content_workflows(content_id)
                        ON DELETE CASCADE,
                    FOREIGN KEY(campaign_id)
                        REFERENCES marketing_campaigns(campaign_id)
                        ON DELETE CASCADE
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_marketing_content_claims_content
                ON marketing_content_claims(
                    content_id,
                    content_version
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_marketing_content_claims_status
                ON marketing_content_claims(status)
                """
            )

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS marketing_claim_fact_bindings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    claim_id TEXT NOT NULL,
                    content_id TEXT NOT NULL,
                    content_version INTEGER NOT NULL,
                    fact_id TEXT NOT NULL,
                    fact_version INTEGER NOT NULL,
                    fact_hash TEXT NOT NULL,
                    bound_at TEXT NOT NULL,
                    UNIQUE(
                        claim_id,
                        fact_id,
                        fact_version
                    ),
                    FOREIGN KEY(claim_id)
                        REFERENCES marketing_content_claims(claim_id)
                        ON DELETE CASCADE
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_marketing_claim_fact_claim
                ON marketing_claim_fact_bindings(claim_id)
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_marketing_claim_fact_content
                ON marketing_claim_fact_bindings(
                    content_id,
                    content_version
                )
                """
            )


            # =================================================
            # Phase 2-G QA Production Workflow
            # =================================================

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS marketing_qa_reviews (
                    review_id TEXT PRIMARY KEY,
                    content_id TEXT NOT NULL,
                    campaign_id TEXT NOT NULL,
                    content_version INTEGER NOT NULL,
                    content_hash TEXT NOT NULL,
                    evidence_hash TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'PENDING',
                    reason TEXT NOT NULL DEFAULT '',
                    findings_json TEXT NOT NULL DEFAULT '[]',
                    evidence_snapshot_json TEXT NOT NULL DEFAULT '{}',
                    reviewer_agent_id TEXT NOT NULL DEFAULT '09',
                    created_at TEXT NOT NULL,
                    decided_at TEXT,
                    FOREIGN KEY(content_id)
                        REFERENCES marketing_content_workflows(content_id)
                        ON DELETE CASCADE,
                    FOREIGN KEY(campaign_id)
                        REFERENCES marketing_campaigns(campaign_id)
                        ON DELETE CASCADE
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_marketing_qa_reviews_content
                ON marketing_qa_reviews(
                    content_id,
                    content_version,
                    created_at
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_marketing_qa_reviews_status
                ON marketing_qa_reviews(status)
                """
            )

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS marketing_revision_requests (
                    revision_id TEXT PRIMARY KEY,
                    review_id TEXT NOT NULL,
                    content_id TEXT NOT NULL,
                    content_version INTEGER NOT NULL,
                    status TEXT NOT NULL DEFAULT 'OPEN',
                    reason TEXT NOT NULL DEFAULT '',
                    findings_json TEXT NOT NULL DEFAULT '[]',
                    requested_by_agent_id TEXT NOT NULL DEFAULT '09',
                    created_at TEXT NOT NULL,
                    resolved_at TEXT,
                    UNIQUE(review_id),
                    FOREIGN KEY(review_id)
                        REFERENCES marketing_qa_reviews(review_id)
                        ON DELETE CASCADE,
                    FOREIGN KEY(content_id)
                        REFERENCES marketing_content_workflows(content_id)
                        ON DELETE CASCADE
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_marketing_revision_requests_content
                ON marketing_revision_requests(
                    content_id,
                    status
                )
                """
            )

            # =================================================
            # Phase 2-H CEO Approval Workflow
            # =================================================

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS marketing_ceo_approvals (
                    approval_id TEXT PRIMARY KEY,
                    review_id TEXT NOT NULL UNIQUE,
                    content_id TEXT NOT NULL,
                    campaign_id TEXT NOT NULL,
                    content_version INTEGER NOT NULL,
                    content_hash TEXT NOT NULL,
                    evidence_hash TEXT NOT NULL,
                    qa_decision_hash TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'PENDING',
                    note TEXT NOT NULL DEFAULT '',
                    actor TEXT NOT NULL DEFAULT 'CEO',
                    created_at TEXT NOT NULL,
                    decided_at TEXT,
                    revoked_at TEXT,
                    FOREIGN KEY(review_id)
                        REFERENCES marketing_qa_reviews(review_id)
                        ON DELETE RESTRICT,
                    FOREIGN KEY(content_id)
                        REFERENCES marketing_content_workflows(content_id)
                        ON DELETE CASCADE,
                    FOREIGN KEY(campaign_id)
                        REFERENCES marketing_campaigns(campaign_id)
                        ON DELETE CASCADE
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_marketing_ceo_approvals_content
                ON marketing_ceo_approvals(
                    content_id,
                    content_version,
                    created_at
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_marketing_ceo_approvals_status
                ON marketing_ceo_approvals(status)
                """
            )

            # =================================================
            # Phase 2-I Publisher Job Model
            # =================================================

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS marketing_publisher_jobs (
                    job_id TEXT PRIMARY KEY,
                    approval_id TEXT NOT NULL,
                    content_id TEXT NOT NULL,
                    campaign_id TEXT NOT NULL,
                    content_version INTEGER NOT NULL,
                    content_hash TEXT NOT NULL,
                    evidence_hash TEXT NOT NULL,
                    channel TEXT NOT NULL,
                    target_ref TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'READY',
                    publisher_agent_id TEXT NOT NULL DEFAULT '10',
                    approval_snapshot_json TEXT NOT NULL DEFAULT '{}',
                    content_snapshot_json TEXT NOT NULL DEFAULT '{}',
                    asset_snapshot_json TEXT NOT NULL DEFAULT '[]',
                    preview_payload_json TEXT NOT NULL DEFAULT '{}',
                    preview_payload_hash TEXT NOT NULL DEFAULT '',
                    metadata_json TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    preview_ready_at TEXT,
                    cancelled_at TEXT,
                    UNIQUE(approval_id, channel, target_ref),
                    FOREIGN KEY(approval_id)
                        REFERENCES marketing_ceo_approvals(approval_id)
                        ON DELETE RESTRICT,
                    FOREIGN KEY(content_id)
                        REFERENCES marketing_content_workflows(content_id)
                        ON DELETE CASCADE,
                    FOREIGN KEY(campaign_id)
                        REFERENCES marketing_campaigns(campaign_id)
                        ON DELETE CASCADE
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_marketing_publisher_jobs_content
                ON marketing_publisher_jobs(
                    content_id,
                    content_version,
                    created_at
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_marketing_publisher_jobs_status
                ON marketing_publisher_jobs(status)
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_marketing_publisher_jobs_channel
                ON marketing_publisher_jobs(channel)
                """
            )

            # =================================================
            # Phase 2-J Scheduling / Queue
            # =================================================

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS marketing_publish_queue (
                    queue_id TEXT PRIMARY KEY,
                    job_id TEXT NOT NULL UNIQUE,
                    status TEXT NOT NULL DEFAULT 'SCHEDULED',
                    priority INTEGER NOT NULL DEFAULT 50,
                    scheduled_for TEXT NOT NULL,
                    next_attempt_at TEXT NOT NULL,
                    attempt_count INTEGER NOT NULL DEFAULT 0,
                    max_attempts INTEGER NOT NULL DEFAULT 3,
                    claim_token TEXT NOT NULL DEFAULT '',
                    claimed_by TEXT NOT NULL DEFAULT '',
                    claimed_at TEXT,
                    claim_expires_at TEXT,
                    last_error TEXT NOT NULL DEFAULT '',
                    dispatched_at TEXT,
                    cancelled_at TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    metadata_json TEXT NOT NULL DEFAULT '{}',
                    FOREIGN KEY(job_id)
                        REFERENCES marketing_publisher_jobs(job_id)
                        ON DELETE CASCADE
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_marketing_publish_queue_due
                ON marketing_publish_queue(
                    status,
                    next_attempt_at,
                    priority
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_marketing_publish_queue_claim
                ON marketing_publish_queue(
                    claim_expires_at,
                    claimed_by
                )
                """
            )

            # =================================================
            # Phase 3-I Delivery Receipt / Publish State
            # =================================================

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS marketing_delivery_receipts (
                    receipt_id TEXT PRIMARY KEY,
                    queue_id TEXT NOT NULL,
                    job_id TEXT NOT NULL,
                    request_id TEXT NOT NULL,
                    channel TEXT NOT NULL,
                    adapter_id TEXT NOT NULL,
                    idempotency_key TEXT NOT NULL,
                    execution_attempt_key TEXT NOT NULL UNIQUE,
                    provider_reference TEXT NOT NULL,
                    execution_status TEXT NOT NULL,
                    delivery_status TEXT NOT NULL,
                    network_used INTEGER NOT NULL DEFAULT 0,
                    error_code TEXT NOT NULL DEFAULT '',
                    retryable INTEGER NOT NULL DEFAULT 0,
                    executed_at TEXT NOT NULL,
                    recorded_at TEXT NOT NULL,
                    receipt_hash TEXT NOT NULL,
                    FOREIGN KEY(queue_id)
                        REFERENCES marketing_publish_queue(queue_id)
                        ON DELETE CASCADE,
                    FOREIGN KEY(job_id)
                        REFERENCES marketing_publisher_jobs(job_id)
                        ON DELETE CASCADE
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_marketing_delivery_receipts_queue
                ON marketing_delivery_receipts(
                    queue_id,
                    recorded_at
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_marketing_delivery_receipts_job
                ON marketing_delivery_receipts(
                    job_id,
                    recorded_at
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_marketing_delivery_receipts_channel
                ON marketing_delivery_receipts(
                    channel,
                    recorded_at
                )
                """
            )

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS marketing_publish_states (
                    state_id TEXT PRIMARY KEY,
                    queue_id TEXT NOT NULL UNIQUE,
                    job_id TEXT NOT NULL,
                    channel TEXT NOT NULL,
                    current_state TEXT NOT NULL DEFAULT 'PENDING',
                    last_receipt_id TEXT NOT NULL,
                    last_error_code TEXT NOT NULL DEFAULT '',
                    retryable INTEGER NOT NULL DEFAULT 0,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY(queue_id)
                        REFERENCES marketing_publish_queue(queue_id)
                        ON DELETE CASCADE,
                    FOREIGN KEY(job_id)
                        REFERENCES marketing_publisher_jobs(job_id)
                        ON DELETE CASCADE,
                    FOREIGN KEY(last_receipt_id)
                        REFERENCES marketing_delivery_receipts(receipt_id)
                        ON DELETE RESTRICT
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_marketing_publish_states_job
                ON marketing_publish_states(
                    job_id,
                    updated_at
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_marketing_publish_states_channel
                ON marketing_publish_states(
                    channel,
                    updated_at
                )
                """
            )

            # =================================================
            # Phase 3-FINAL-A LIVE Publishing Safety
            # =================================================

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS marketing_live_publish_confirms (
                    confirm_id TEXT PRIMARY KEY,
                    queue_id TEXT NOT NULL,
                    job_id TEXT NOT NULL,
                    attempt_ordinal INTEGER NOT NULL,
                    channel TEXT NOT NULL,
                    target_ref TEXT NOT NULL DEFAULT '',
                    content_hash TEXT NOT NULL,
                    asset_snapshot_hash TEXT NOT NULL,
                    approved_by TEXT NOT NULL,
                    approved_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'ACTIVE',
                    consumed_at TEXT,
                    evidence_hash TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(queue_id) REFERENCES marketing_publish_queue(queue_id) ON DELETE CASCADE,
                    FOREIGN KEY(job_id) REFERENCES marketing_publisher_jobs(job_id) ON DELETE CASCADE
                )
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_marketing_live_confirm_queue
                ON marketing_live_publish_confirms(queue_id, attempt_ordinal, status)
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS marketing_provider_activation (
                    channel TEXT PRIMARY KEY,
                    activation_state TEXT NOT NULL DEFAULT 'DISABLED',
                    canary_targets_json TEXT NOT NULL DEFAULT '[]',
                    promoted_by TEXT NOT NULL DEFAULT '',
                    promotion_note TEXT NOT NULL DEFAULT '',
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS marketing_credential_health (
                    credential_ref TEXT PRIMARY KEY,
                    channel TEXT NOT NULL,
                    status TEXT NOT NULL,
                    checked_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    safe_metadata_json TEXT NOT NULL DEFAULT '{}',
                    evidence_hash TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS marketing_publish_reconciliations (
                    reconciliation_id TEXT PRIMARY KEY,
                    queue_id TEXT NOT NULL,
                    job_id TEXT NOT NULL,
                    decision TEXT NOT NULL,
                    resolved_by TEXT NOT NULL,
                    resolution_note TEXT NOT NULL,
                    provider_reference TEXT NOT NULL DEFAULT '',
                    resolved_at TEXT NOT NULL,
                    evidence_hash TEXT NOT NULL,
                    FOREIGN KEY(queue_id) REFERENCES marketing_publish_queue(queue_id) ON DELETE CASCADE,
                    FOREIGN KEY(job_id) REFERENCES marketing_publisher_jobs(job_id) ON DELETE CASCADE
                )
                """
            )

            # =================================================
            # Phase 2-L Audit / Recovery
            # =================================================

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS marketing_workflow_audit_events (
                    audit_id TEXT PRIMARY KEY,
                    campaign_id TEXT NOT NULL DEFAULT '',
                    entity_type TEXT NOT NULL,
                    entity_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    severity TEXT NOT NULL DEFAULT 'INFO',
                    actor TEXT NOT NULL DEFAULT 'SYSTEM',
                    message TEXT NOT NULL DEFAULT '',
                    snapshot_json TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_marketing_workflow_audit_entity
                ON marketing_workflow_audit_events(
                    entity_type,
                    entity_id,
                    created_at
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_marketing_workflow_audit_campaign
                ON marketing_workflow_audit_events(
                    campaign_id,
                    created_at
                )
                """
            )

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS marketing_recovery_actions (
                    recovery_id TEXT PRIMARY KEY,
                    campaign_id TEXT NOT NULL DEFAULT '',
                    entity_type TEXT NOT NULL,
                    entity_id TEXT NOT NULL,
                    action_type TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'PENDING',
                    reason TEXT NOT NULL DEFAULT '',
                    actor TEXT NOT NULL DEFAULT 'SYSTEM',
                    before_snapshot_json TEXT NOT NULL DEFAULT '{}',
                    after_snapshot_json TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL,
                    completed_at TEXT
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_marketing_recovery_actions_entity
                ON marketing_recovery_actions(
                    entity_type,
                    entity_id,
                    created_at
                )
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_memory_agent_id
                ON shared_memory_logs(agent_id)
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_memory_created_at
                ON shared_memory_logs(created_at)
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_approval_event_type
                ON approval_events(event_type)
                """
            )

            # =================================================
            # Phase 1-F Memory Scope Migration
            # =================================================

            memory_columns = set(
                table_columns(
                    conn,
                    "shared_memory_logs",
                )
            )

            if "project_id" not in memory_columns:
                conn.execute(
                    """
                    ALTER TABLE shared_memory_logs
                    ADD COLUMN project_id TEXT
                    NOT NULL
                    DEFAULT 'MRHOMES_MARKETING'
                    """
                )

            if "session_id" not in memory_columns:
                conn.execute(
                    """
                    ALTER TABLE shared_memory_logs
                    ADD COLUMN session_id TEXT
                    NOT NULL
                    DEFAULT 'LEGACY'
                    """
                )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_memory_project_id
                ON shared_memory_logs(project_id)
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_memory_session_id
                ON shared_memory_logs(session_id)
                """
            )

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS
                idx_memory_project_session
                ON shared_memory_logs(
                    project_id,
                    session_id
                )
                """
            )

            conn.commit()

    # =====================================================
    # Shared Memory
    # =====================================================

    def add_memory_log(self, log):
        created_at = self._now()

        facts = log.get("facts", [])
        decisions = log.get("decisions", [])

        with self._connect() as conn:

            _inserted_id = execute_insert_returning_id(
                conn,
                """
                INSERT INTO shared_memory_logs (
                    agent_id,
                    agent_name,
                    instruction,
                    raw_response,
                    summary,
                    facts_json,
                    decisions_json,
                    handoff,
                    created_at,
                    project_id,
                    session_id
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(log.get("agent_id", "")),
                    str(log.get("agent_name", "")),
                    str(log.get("instruction", "")),
                    str(
                        log.get(
                            "raw_response",
                            log.get("response", "")
                        )
                    ),
                    str(log.get("summary", "")),
                    json.dumps(
                        facts,
                        ensure_ascii=False
                    ),
                    json.dumps(
                        decisions,
                        ensure_ascii=False
                    ),
                    str(log.get("handoff", "")),
                    created_at,
                    str(
                        log.get(
                            "project_id",
                            "MRHOMES_MARKETING"
                        )
                    ),
                    str(
                        log.get(
                            "session_id",
                            "LEGACY"
                        )
                    )
                ),
                identity_column="id",
            )

            conn.commit()

            return _inserted_id

    def get_memory_logs(
        self,
        limit=None,
        project_id=None,
        session_id=None,
        agent_id=None,
        agent_ids=None
    ):
        """
        Shared Memory 조회.

        project_id 지정:
            해당 Project만 조회

        session_id 지정:
            해당 Session만 조회

        둘 다 지정:
            정확한 Project + Session Scope 조회

        아무 Scope도 지정하지 않으면
            기존 호환성을 위해 전체 로그 조회
        """

        conditions = []
        params = []

        if project_id is not None:
            conditions.append(
                "project_id = ?"
            )
            params.append(
                str(project_id)
            )

        if session_id is not None:
            conditions.append(
                "session_id = ?"
            )
            params.append(
                str(session_id)
            )

        # =================================================
        # Agent Filter
        # =================================================

        if agent_id is not None:
            conditions.append(
                "agent_id = ?"
            )
            params.append(
                str(agent_id)
            )

        if agent_ids is not None:

            normalized_agent_ids = [
                str(value)
                for value in agent_ids
            ]

            if normalized_agent_ids:

                placeholders = ",".join(
                    "?"
                    for _ in normalized_agent_ids
                )

                conditions.append(
                    f"agent_id IN ({placeholders})"
                )

                params.extend(
                    normalized_agent_ids
                )

            else:
                # 빈 agent_ids는 결과 0건
                conditions.append("1 = 0")

        where_clause = ""

        if conditions:
            where_clause = (
                "WHERE "
                + " AND ".join(conditions)
            )

        if limit is None:

            sql = f"""
                SELECT *
                FROM shared_memory_logs
                {where_clause}
                ORDER BY id ASC
            """

        else:

            sql = f"""
                SELECT *
                FROM (
                    SELECT *
                    FROM shared_memory_logs
                    {where_clause}
                    ORDER BY id DESC
                    LIMIT ?
                )
                ORDER BY id ASC
            """

            params.append(
                int(limit)
            )

        with self._connect() as conn:
            rows = conn.execute(
                sql,
                tuple(params)
            ).fetchall()

        result = []

        for row in rows:

            try:
                facts = json.loads(
                    row["facts_json"] or "[]"
                )
            except Exception:
                facts = []

            try:
                decisions = json.loads(
                    row["decisions_json"] or "[]"
                )
            except Exception:
                decisions = []

            result.append({
                "db_id": row["id"],

                "project_id": row[
                    "project_id"
                ],
                "session_id": row[
                    "session_id"
                ],

                "agent_id": row[
                    "agent_id"
                ],
                "agent_name": row[
                    "agent_name"
                ],
                "instruction": row[
                    "instruction"
                ],
                "raw_response": row[
                    "raw_response"
                ],
                "summary": row[
                    "summary"
                ],
                "facts": facts,
                "decisions": decisions,
                "handoff": row[
                    "handoff"
                ],
                "created_at": row[
                    "created_at"
                ],

                # Legacy compatibility
                "response": row[
                    "raw_response"
                ]
            })

        return result


    # =====================================================
    # Approval History
    # =====================================================

    def add_approval_event(self, event):

        recorded_at = (
            event.get("recorded_at")
            or self._now()
        )

        with self._connect() as conn:

            _inserted_id = execute_insert_returning_id(
                conn,
                """
                INSERT INTO approval_events (
                    event_type,
                    actor,
                    status,
                    reason,
                    note,
                    recorded_at
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    str(event.get("event_type", "")),
                    str(event.get("actor", "")),
                    str(event.get("status", "")),
                    str(event.get("reason", "")),
                    str(event.get("note", "")),
                    str(recorded_at)
                ),
                identity_column="id",
            )

            conn.commit()

            return _inserted_id

    def get_approval_events(self):
        with self._connect() as conn:

            rows = conn.execute(
                """
                SELECT *
                FROM approval_events
                ORDER BY id ASC
                """
            ).fetchall()

        return [
            {
                "db_id": row["id"],
                "event_type": row["event_type"],
                "actor": row["actor"],
                "status": row["status"],
                "reason": row["reason"],
                "note": row["note"],
                "recorded_at": row["recorded_at"]
            }
            for row in rows
        ]

    # =====================================================
    # Content Objects
    # =====================================================

    def add_fact_version(
        self,
        fact
    ):
        required_fields = [
            "fact_id",
            "fact_version",
            "fact_key",
            "fact_value",
            "fact_hash",
            "created_at"
        ]

        for field in required_fields:
            if field not in fact:
                raise ValueError(
                    f"Missing fact version field: {field}"
                )

        with self._connect() as conn:
            _inserted_id = execute_insert_returning_id(
                conn,
                """
                INSERT INTO fact_versions (
                    fact_id,
                    fact_version,
                    fact_key,
                    fact_value,
                    fact_hash,
                    hash_algorithm,
                    source_type,
                    source_ref,
                    verification_status,
                    status,
                    created_by,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(fact["fact_id"]),
                    int(fact["fact_version"]),
                    str(fact["fact_key"]),
                    str(fact["fact_value"]),
                    str(fact["fact_hash"]),
                    str(
                        fact.get(
                            "hash_algorithm",
                            "SHA-256"
                        )
                    ),
                    str(fact.get("source_type", "")),
                    str(fact.get("source_ref", "")),
                    str(
                        fact.get(
                            "verification_status",
                            ""
                        )
                    ),
                    str(fact.get("status", "CURRENT")),
                    str(fact.get("created_by", "SYSTEM")),
                    str(fact["created_at"])
                ),
                identity_column="id",
            )

            conn.commit()

            return _inserted_id


    def get_fact_version(
        self,
        fact_id,
        version=None
    ):
        with self._connect() as conn:

            if version is None:
                row = conn.execute(
                    """
                    SELECT *
                    FROM fact_versions
                    WHERE fact_id = ?
                    ORDER BY fact_version DESC
                    LIMIT 1
                    """,
                    (
                        str(fact_id),
                    )
                ).fetchone()

            else:
                row = conn.execute(
                    """
                    SELECT *
                    FROM fact_versions
                    WHERE fact_id = ?
                      AND fact_version = ?
                    LIMIT 1
                    """,
                    (
                        str(fact_id),
                        int(version)
                    )
                ).fetchone()

        if row is None:
            return None

        return dict(row)


    def list_fact_versions(
        self,
        fact_id
    ):
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT *
                FROM fact_versions
                WHERE fact_id = ?
                ORDER BY fact_version ASC
                """,
                (
                    str(fact_id),
                )
            ).fetchall()

        return [
            dict(row)
            for row in rows
        ]


    def validate_fact_base_version(
        self,
        fact_id,
        base_version
    ):
        """
        수정 작업이 시작된 기준 Fact Version이
        현재 최신 Version과 동일한지 확인한다.
        """

        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT MAX(fact_version)
                    AS latest_version
                FROM fact_versions
                WHERE fact_id = ?
                """,
                (
                    str(fact_id),
                )
            ).fetchone()

        latest_version = (
            int(row["latest_version"])
            if (
                row is not None
                and row["latest_version"] is not None
            )
            else None
        )

        base_version = int(base_version)

        return {
            "fact_id": str(fact_id),
            "base_version": base_version,
            "latest_version": latest_version,
            "is_stale": (
                latest_version is not None
                and base_version != latest_version
            ),
            "is_current": (
                latest_version is not None
                and base_version == latest_version
            )
        }


    def add_fact_version_as_current(
        self,
        fact,
        base_version=None
    ):
        """
        새 Fact Version을 CURRENT로 저장하고
        기존 CURRENT를 SUPERSEDED로 전환한다.

        두 작업은 하나의 SQLite transaction에서 처리한다.
        """

        required_fields = [
            "fact_id",
            "fact_version",
            "fact_key",
            "fact_value",
            "fact_hash",
            "created_at"
        ]

        for field in required_fields:
            if field not in fact:
                raise ValueError(
                    f"Missing fact version field: {field}"
                )

        fact_id = str(
            fact["fact_id"]
        )

        fact_version = int(
            fact["fact_version"]
        )

        with self._connect() as conn:

            latest_row = conn.execute(
                """
                SELECT MAX(fact_version)
                    AS latest_version
                FROM fact_versions
                WHERE fact_id = ?
                """,
                (
                    fact_id,
                )
            ).fetchone()

            latest_version = (
                int(latest_row["latest_version"])
                if (
                    latest_row is not None
                    and latest_row["latest_version"]
                    is not None
                )
                else None
            )

            if (
                base_version is not None
                and latest_version is not None
                and int(base_version)
                != latest_version
            ):
                raise ValueError(
                    "STALE_FACT_BASE_VERSION: "
                    f"base={int(base_version)}, "
                    f"latest={latest_version}"
                )

            current = conn.execute(
                """
                SELECT *
                FROM fact_versions
                WHERE fact_id = ?
                  AND status = 'CURRENT'
                ORDER BY fact_version DESC
                LIMIT 1
                """,
                (
                    fact_id,
                )
            ).fetchone()

            if current is not None:

                current_version = int(
                    current["fact_version"]
                )

                if fact_version <= current_version:
                    raise ValueError(
                        "New fact_version must be greater "
                        "than current fact_version"
                    )

            # 기존 CURRENT 상태만 lifecycle 변경
            conn.execute(
                """
                UPDATE fact_versions
                SET status = 'SUPERSEDED'
                WHERE fact_id = ?
                  AND status = 'CURRENT'
                """,
                (
                    fact_id,
                )
            )

            _inserted_id = execute_insert_returning_id(
                conn,
                """
                INSERT INTO fact_versions (
                    fact_id,
                    fact_version,
                    fact_key,
                    fact_value,
                    fact_hash,
                    hash_algorithm,
                    source_type,
                    source_ref,
                    verification_status,
                    status,
                    created_by,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    fact_id,
                    fact_version,
                    str(fact["fact_key"]),
                    str(fact["fact_value"]),
                    str(fact["fact_hash"]),
                    str(
                        fact.get(
                            "hash_algorithm",
                            "SHA-256"
                        )
                    ),
                    str(
                        fact.get(
                            "source_type",
                            ""
                        )
                    ),
                    str(
                        fact.get(
                            "source_ref",
                            ""
                        )
                    ),
                    str(
                        fact.get(
                            "verification_status",
                            ""
                        )
                    ),
                    "CURRENT",
                    str(
                        fact.get(
                            "created_by",
                            "SYSTEM"
                        )
                    ),
                    str(
                        fact["created_at"]
                    )
                ),
                identity_column="id",
            )

            conn.commit()

            return _inserted_id


    def get_current_fact_version(
        self,
        fact_id
    ):
        """
        현재 CURRENT 상태인 Fact Version 반환.
        """

        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM fact_versions
                WHERE fact_id = ?
                  AND status = 'CURRENT'
                ORDER BY fact_version DESC
                LIMIT 1
                """,
                (
                    str(fact_id),
                )
            ).fetchone()

        if row is None:
            return None

        return dict(row)


    def get_current_content_object(
        self,
        content_id
    ):
        """
        현재 CURRENT 상태인 Content Version 반환.
        """

        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM content_objects
                WHERE content_id = ?
                  AND status = 'CURRENT'
                ORDER BY content_version DESC
                LIMIT 1
                """,
                (
                    str(content_id),
                )
            ).fetchone()

        if row is None:
            return None

        return {
            "db_id": row["id"],
            "content_id": row["content_id"],
            "content_version": row[
                "content_version"
            ],
            "content_body": row[
                "content_body"
            ],
            "content_hash": row[
                "content_hash"
            ],
            "hash_algorithm": row[
                "hash_algorithm"
            ],
            "created_by": row[
                "created_by"
            ],
            "created_at": row[
                "created_at"
            ],
            "status": row["status"]
        }


    def get_next_content_version(
        self,
        content_id
    ):
        """
        해당 content_id의 다음 Version 번호 반환.

        기존 Version이 없으면 1.
        """

        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT MAX(content_version)
                    AS max_version
                FROM content_objects
                WHERE content_id = ?
                """,
                (
                    str(content_id),
                )
            ).fetchone()

        if (
            row is None
            or row["max_version"] is None
        ):
            return 1

        return (
            int(row["max_version"])
            + 1
        )


    def bind_fact_to_content_version(
        self,
        content_id,
        content_version,
        fact_id,
        fact_version
    ):
        """
        특정 Content Version과
        특정 Fact Version을 immutable하게 Binding한다.

        Binding 시점의 fact_hash를 함께 저장한다.
        """

        content_id = str(content_id)
        fact_id = str(fact_id)

        content_version = int(
            content_version
        )

        fact_version = int(
            fact_version
        )

        with self._connect() as conn:

            content = conn.execute(
                """
                SELECT *
                FROM content_objects
                WHERE content_id = ?
                  AND content_version = ?
                LIMIT 1
                """,
                (
                    content_id,
                    content_version
                )
            ).fetchone()

            if content is None:
                raise ValueError(
                    "Content version not found"
                )

            fact = conn.execute(
                """
                SELECT *
                FROM fact_versions
                WHERE fact_id = ?
                  AND fact_version = ?
                LIMIT 1
                """,
                (
                    fact_id,
                    fact_version
                )
            ).fetchone()

            if fact is None:
                raise ValueError(
                    "Fact version not found"
                )

            # IDEMPOTENT_FACT_BINDING
            existing = conn.execute(
                """
                SELECT id
                FROM content_fact_bindings
                WHERE content_id = ?
                  AND content_version = ?
                  AND fact_id = ?
                  AND fact_version = ?
                LIMIT 1
                """,
                (
                    content_id,
                    content_version,
                    fact_id,
                    fact_version
                )
            ).fetchone()

            if existing is not None:
                return {
                    "idempotent": True,
                    "db_id": int(existing["id"])
                }

            _inserted_id = execute_insert_returning_id(
                conn,
                """
                INSERT INTO content_fact_bindings (
                    content_id,
                    content_version,
                    fact_id,
                    fact_version,
                    fact_hash,
                    bound_at
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    content_id,
                    content_version,
                    fact_id,
                    fact_version,
                    str(
                        fact["fact_hash"]
                    ),
                    self._now()
                ),
                identity_column="id",
            )

            conn.commit()

            return {
                "idempotent": False,
                "db_id": _inserted_id
            }


    def list_content_fact_bindings(
        self,
        content_id,
        content_version
    ):
        """
        특정 Content Version이 참조한
        전체 Fact Version Binding 조회.
        """

        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT *
                FROM content_fact_bindings
                WHERE content_id = ?
                  AND content_version = ?
                ORDER BY id ASC
                """,
                (
                    str(content_id),
                    int(content_version)
                )
            ).fetchall()

        return [
            dict(row)
            for row in rows
        ]


    def validate_content_fact_bindings(
        self,
        content_id,
        content_version
    ):
        """
        Binding 시 저장된 fact_hash와
        현재 DB의 해당 Fact Version Hash가
        동일한지 검증한다.
        """

        bindings = (
            self.list_content_fact_bindings(
                content_id,
                content_version
            )
        )

        results = []

        with self._connect() as conn:

            for binding in bindings:

                fact = conn.execute(
                    """
                    SELECT *
                    FROM fact_versions
                    WHERE fact_id = ?
                      AND fact_version = ?
                    LIMIT 1
                    """,
                    (
                        binding["fact_id"],
                        binding["fact_version"]
                    )
                ).fetchone()

                valid = (
                    fact is not None
                    and
                    str(fact["fact_hash"])
                    ==
                    str(binding["fact_hash"])
                )

                results.append({
                    "fact_id":
                        binding["fact_id"],

                    "fact_version":
                        binding["fact_version"],

                    "valid":
                        valid
                })

        return {
            "content_id":
                str(content_id),

            "content_version":
                int(content_version),

            "binding_count":
                len(bindings),

            "all_valid":
                all(
                    item["valid"]
                    for item in results
                ),

            "results":
                results
        }


    def validate_content_base_version(
        self,
        content_id,
        base_version
    ):
        """
        수정 작업이 시작된 기준 Content Version이
        현재 최신 Version과 동일한지 확인한다.
        """

        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT MAX(content_version)
                    AS latest_version
                FROM content_objects
                WHERE content_id = ?
                """,
                (
                    str(content_id),
                )
            ).fetchone()

        latest_version = (
            int(row["latest_version"])
            if (
                row is not None
                and row["latest_version"] is not None
            )
            else None
        )

        base_version = int(base_version)

        return {
            "content_id": str(content_id),
            "base_version": base_version,
            "latest_version": latest_version,
            "is_stale": (
                latest_version is not None
                and base_version != latest_version
            ),
            "is_current": (
                latest_version is not None
                and base_version == latest_version
            )
        }


    def add_content_version_as_current(
        self,
        content_object,
        base_version=None
    ):
        """
        새 Content Version을 CURRENT로 저장하고
        기존 CURRENT를 SUPERSEDED로 전환한다.

        Content Body / Hash는 변경하지 않는다.
        Lifecycle 상태 변경과 신규 INSERT는
        하나의 SQLite transaction에서 처리한다.
        """

        required_fields = [
            "content_id",
            "content_version",
            "content_body",
            "content_hash"
        ]

        for field in required_fields:
            if field not in content_object:
                raise ValueError(
                    "Missing content version field: "
                    + field
                )

        content_id = str(
            content_object["content_id"]
        )

        content_version = int(
            content_object["content_version"]
        )

        if not content_id.strip():
            raise ValueError(
                "content_id cannot be empty"
            )

        if content_version < 1:
            raise ValueError(
                "content_version must be >= 1"
            )

        with self._connect() as conn:

            latest_row = conn.execute(
                """
                SELECT MAX(content_version)
                    AS latest_version
                FROM content_objects
                WHERE content_id = ?
                """,
                (
                    content_id,
                )
            ).fetchone()

            latest_version = (
                int(latest_row["latest_version"])
                if (
                    latest_row is not None
                    and latest_row["latest_version"]
                    is not None
                )
                else None
            )

            if (
                base_version is not None
                and latest_version is not None
                and int(base_version)
                != latest_version
            ):
                raise ValueError(
                    "STALE_CONTENT_BASE_VERSION: "
                    f"base={int(base_version)}, "
                    f"latest={latest_version}"
                )

            latest = conn.execute(
                """
                SELECT *
                FROM content_objects
                WHERE content_id = ?
                ORDER BY content_version DESC
                LIMIT 1
                """,
                (
                    content_id,
                )
            ).fetchone()

            if latest is not None:

                latest_version = int(
                    latest["content_version"]
                )

                if (
                    content_version
                    <= latest_version
                ):
                    raise ValueError(
                        "New content_version must be "
                        "greater than latest "
                        "content_version"
                    )

            conn.execute(
                """
                UPDATE content_objects
                SET status = 'SUPERSEDED'
                WHERE content_id = ?
                  AND content_version < ?
                """,
                (
                    content_id,
                    content_version
                )
            )

            _inserted_id = execute_insert_returning_id(
                conn,
                """
                INSERT INTO content_objects (
                    content_id,
                    content_version,
                    content_body,
                    content_hash,
                    hash_algorithm,
                    created_by,
                    created_at,
                    status
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    content_id,
                    content_version,
                    str(
                        content_object[
                            "content_body"
                        ]
                    ),
                    str(
                        content_object[
                            "content_hash"
                        ]
                    ),
                    str(
                        content_object.get(
                            "hash_algorithm",
                            "SHA-256"
                        )
                    ),
                    str(
                        content_object.get(
                            "created_by",
                            ""
                        )
                    ),
                    str(
                        content_object.get(
                            "created_at",
                            self._now()
                        )
                    ),
                    "CURRENT"
                ),
                identity_column="id",
            )

            conn.commit()

            return _inserted_id


    def add_content_object(
        self,
        content_object,
        status="DRAFT"
    ):
        """
        Canonical Content Object 저장.

        content_id + content_version은 UNIQUE.
        기존 버전을 덮어쓰지 않는다.
        """

        with self._connect() as conn:

            _inserted_id = execute_insert_returning_id(
                conn,
                """
                INSERT INTO content_objects (
                    content_id,
                    content_version,
                    content_body,
                    content_hash,
                    hash_algorithm,
                    created_by,
                    created_at,
                    status
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(
                        content_object.get(
                            "content_id",
                            ""
                        )
                    ),
                    int(
                        content_object.get(
                            "content_version",
                            1
                        )
                    ),
                    str(
                        content_object.get(
                            "content_body",
                            ""
                        )
                    ),
                    str(
                        content_object.get(
                            "content_hash",
                            ""
                        )
                    ),
                    str(
                        content_object.get(
                            "hash_algorithm",
                            "SHA-256"
                        )
                    ),
                    str(
                        content_object.get(
                            "created_by",
                            ""
                        )
                    ),
                    str(
                        content_object.get(
                            "created_at",
                            self._now()
                        )
                    ),
                    str(status)
                ),
                identity_column="id",
            )

            conn.commit()

            return _inserted_id

    def get_content_object(
        self,
        content_id,
        version=None
    ):
        """
        version 지정 시 해당 버전.
        version 미지정 시 최신 버전 반환.
        """

        with self._connect() as conn:

            if version is None:

                row = conn.execute(
                    """
                    SELECT *
                    FROM content_objects
                    WHERE content_id = ?
                    ORDER BY content_version DESC
                    LIMIT 1
                    """,
                    (
                        str(content_id),
                    )
                ).fetchone()

            else:

                row = conn.execute(
                    """
                    SELECT *
                    FROM content_objects
                    WHERE content_id = ?
                      AND content_version = ?
                    LIMIT 1
                    """,
                    (
                        str(content_id),
                        int(version)
                    )
                ).fetchone()

        if not row:
            return None

        return {
            "db_id": row["id"],
            "content_id": row["content_id"],
            "content_version": row[
                "content_version"
            ],
            "content_body": row[
                "content_body"
            ],
            "content_hash": row[
                "content_hash"
            ],
            "hash_algorithm": row[
                "hash_algorithm"
            ],
            "created_by": row[
                "created_by"
            ],
            "created_at": row[
                "created_at"
            ],
            "status": row["status"]
        }

    def list_content_objects(
        self,
        content_id=None
    ):

        with self._connect() as conn:

            if content_id is None:

                rows = conn.execute(
                    """
                    SELECT *
                    FROM content_objects
                    ORDER BY id ASC
                    """
                ).fetchall()

            else:

                rows = conn.execute(
                    """
                    SELECT *
                    FROM content_objects
                    WHERE content_id = ?
                    ORDER BY content_version ASC
                    """,
                    (
                        str(content_id),
                    )
                ).fetchall()

        return [
            {
                "db_id": row["id"],
                "content_id": row[
                    "content_id"
                ],
                "content_version": row[
                    "content_version"
                ],
                "content_body": row[
                    "content_body"
                ],
                "content_hash": row[
                    "content_hash"
                ],
                "hash_algorithm": row[
                    "hash_algorithm"
                ],
                "created_by": row[
                    "created_by"
                ],
                "created_at": row[
                    "created_at"
                ],
                "status": row[
                    "status"
                ]
            }
            for row in rows
        ]

    def update_content_status(
        self,
        content_id,
        version,
        status
    ):

        with self._connect() as conn:

            cursor = conn.execute(
                """
                UPDATE content_objects
                SET status = ?
                WHERE content_id = ?
                  AND content_version = ?
                """,
                (
                    str(status),
                    str(content_id),
                    int(version)
                )
            )

            conn.commit()

            return cursor.rowcount


    # =====================================================
    # Phase 2-A Campaign / Task Model
    # =====================================================

    CAMPAIGN_STATUSES = {
        "DRAFT", "PLANNED", "ACTIVE", "PAUSED",
        "COMPLETED", "CANCELLED",
    }

    TASK_STATUSES = {
        "TODO", "READY", "IN_PROGRESS", "BLOCKED",
        "REVIEW", "DONE", "CANCELLED",
    }

    PRIORITIES = {
        "LOW", "NORMAL", "HIGH", "CRITICAL",
    }

    def _normalize_campaign_status(self, value):
        status = str(value or "DRAFT").strip().upper()
        if status not in self.CAMPAIGN_STATUSES:
            raise ValueError("INVALID_CAMPAIGN_STATUS")
        return status

    def _normalize_task_status(self, value):
        status = str(value or "TODO").strip().upper()
        if status not in self.TASK_STATUSES:
            raise ValueError("INVALID_TASK_STATUS")
        return status

    def _normalize_priority(self, value):
        priority = str(value or "NORMAL").strip().upper()
        if priority not in self.PRIORITIES:
            raise ValueError("INVALID_PRIORITY")
        return priority

    def _json_object(self, value, error_code):
        if value is None:
            return {}
        if not isinstance(value, dict):
            raise ValueError(error_code)
        return value

    def _json_list(self, value, error_code):
        if value is None:
            return []
        if not isinstance(value, list):
            raise ValueError(error_code)
        return value

    def create_campaign(self, campaign):
        campaign_id = str(campaign.get("campaign_id", "")).strip()
        title = str(campaign.get("title", "")).strip()
        if not campaign_id:
            raise ValueError("CAMPAIGN_ID_REQUIRED")
        if not title:
            raise ValueError("CAMPAIGN_TITLE_REQUIRED")

        status = self._normalize_campaign_status(
            campaign.get("status", "DRAFT")
        )
        priority = self._normalize_priority(
            campaign.get("priority", "NORMAL")
        )
        metadata = self._json_object(
            campaign.get("metadata"),
            "CAMPAIGN_METADATA_INVALID",
        )
        now = self._now()

        with self._connect() as conn:
            try:
                conn.execute(
                    """
                    INSERT INTO marketing_campaigns (
                        campaign_id, title, objective, status, priority,
                        owner_agent_id, created_by, start_at, due_at,
                        metadata_json, created_at, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        campaign_id,
                        title,
                        str(campaign.get("objective", "")),
                        status,
                        priority,
                        str(campaign.get("owner_agent_id", "01")).zfill(2),
                        str(campaign.get("created_by", "CEO")),
                        campaign.get("start_at"),
                        campaign.get("due_at"),
                        json.dumps(metadata, ensure_ascii=False),
                        now,
                        now,
                    ),
                )
                conn.commit()
            except sqlite3.IntegrityError as exc:
                if "UNIQUE" in str(exc).upper():
                    raise ValueError("CAMPAIGN_ID_ALREADY_EXISTS") from exc
                raise

        return self.get_campaign(campaign_id)

    def get_campaign(self, campaign_id):
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM marketing_campaigns
                WHERE campaign_id = ?
                """,
                (str(campaign_id),),
            ).fetchone()

        if row is None:
            return None

        item = dict(row)
        try:
            item["metadata"] = json.loads(
                item.pop("metadata_json", "{}")
            )
        except Exception:
            item["metadata"] = {}
        return item

    def list_campaigns(self, status=None, limit=100):
        limit = max(1, min(int(limit), 1000))
        query = "SELECT * FROM marketing_campaigns"
        params = []

        if status:
            query += " WHERE status = ?"
            params.append(self._normalize_campaign_status(status))

        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)

        with self._connect() as conn:
            rows = conn.execute(query, tuple(params)).fetchall()

        result = []
        for row in rows:
            item = dict(row)
            try:
                item["metadata"] = json.loads(
                    item.pop("metadata_json", "{}")
                )
            except Exception:
                item["metadata"] = {}
            result.append(item)
        return result

    def update_campaign_status(self, campaign_id, status):
        normalized = self._normalize_campaign_status(status)
        with self._connect() as conn:
            cursor = conn.execute(
                """
                UPDATE marketing_campaigns
                SET status = ?, updated_at = ?
                WHERE campaign_id = ?
                """,
                (normalized, self._now(), str(campaign_id)),
            )
            conn.commit()

        if cursor.rowcount == 0:
            raise ValueError("CAMPAIGN_NOT_FOUND")
        return self.get_campaign(campaign_id)

    def create_campaign_task(self, task):
        task_id = str(task.get("task_id", "")).strip()
        campaign_id = str(task.get("campaign_id", "")).strip()
        title = str(task.get("title", "")).strip()
        if not task_id:
            raise ValueError("TASK_ID_REQUIRED")
        if not campaign_id:
            raise ValueError("TASK_CAMPAIGN_ID_REQUIRED")
        if not title:
            raise ValueError("TASK_TITLE_REQUIRED")
        if self.get_campaign(campaign_id) is None:
            raise ValueError("CAMPAIGN_NOT_FOUND")

        dependencies = self._json_list(
            task.get("depends_on"),
            "TASK_DEPENDENCIES_INVALID",
        )
        dependencies = [str(value) for value in dependencies]
        if task_id in dependencies:
            raise ValueError("TASK_SELF_DEPENDENCY_BLOCKED")

        input_data = self._json_object(
            task.get("input"), "TASK_INPUT_INVALID"
        )
        output_data = self._json_object(
            task.get("output"), "TASK_OUTPUT_INVALID"
        )
        status = self._normalize_task_status(
            task.get("status", "TODO")
        )
        priority = self._normalize_priority(
            task.get("priority", "NORMAL")
        )
        now = self._now()

        with self._connect() as conn:
            for dependency_id in dependencies:
                dependency = conn.execute(
                    """
                    SELECT campaign_id
                    FROM marketing_tasks
                    WHERE task_id = ?
                    """,
                    (dependency_id,),
                ).fetchone()
                if dependency is None:
                    raise ValueError("TASK_DEPENDENCY_NOT_FOUND")
                if dependency["campaign_id"] != campaign_id:
                    raise ValueError("TASK_CROSS_CAMPAIGN_DEPENDENCY_BLOCKED")

            try:
                conn.execute(
                    """
                    INSERT INTO marketing_tasks (
                        task_id, campaign_id, title, description, status,
                        priority, assigned_agent_id, depends_on_json,
                        input_json, output_json, due_at, created_at, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        task_id,
                        campaign_id,
                        title,
                        str(task.get("description", "")),
                        status,
                        priority,
                        str(task.get("assigned_agent_id", "")),
                        json.dumps(dependencies, ensure_ascii=False),
                        json.dumps(input_data, ensure_ascii=False),
                        json.dumps(output_data, ensure_ascii=False),
                        task.get("due_at"),
                        now,
                        now,
                    ),
                )
                conn.commit()
            except sqlite3.IntegrityError as exc:
                if "UNIQUE" in str(exc).upper():
                    raise ValueError("TASK_ID_ALREADY_EXISTS") from exc
                raise

        return self.get_campaign_task(task_id)

    def get_campaign_task(self, task_id):
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM marketing_tasks
                WHERE task_id = ?
                """,
                (str(task_id),),
            ).fetchone()

        if row is None:
            return None

        item = dict(row)
        for source_key, target_key, default in (
            ("depends_on_json", "depends_on", []),
            ("input_json", "input", {}),
            ("output_json", "output", {}),
        ):
            raw = item.pop(source_key, "")
            try:
                item[target_key] = json.loads(raw)
            except Exception:
                item[target_key] = default
        return item

    def list_campaign_tasks(self, campaign_id, status=None, limit=500):
        if self.get_campaign(campaign_id) is None:
            raise ValueError("CAMPAIGN_NOT_FOUND")

        limit = max(1, min(int(limit), 1000))
        query = "SELECT * FROM marketing_tasks WHERE campaign_id = ?"
        params = [str(campaign_id)]

        if status:
            query += " AND status = ?"
            params.append(self._normalize_task_status(status))

        query += " ORDER BY created_at ASC LIMIT ?"
        params.append(limit)

        with self._connect() as conn:
            rows = conn.execute(query, tuple(params)).fetchall()

        return [
            self.get_campaign_task(row["task_id"])
            for row in rows
        ]

    def update_campaign_task_status(self, task_id, status, output=None):
        normalized = self._normalize_task_status(status)
        output_data = None
        if output is not None:
            output_data = self._json_object(output, "TASK_OUTPUT_INVALID")

        with self._connect() as conn:
            if output_data is None:
                cursor = conn.execute(
                    """
                    UPDATE marketing_tasks
                    SET status = ?, updated_at = ?
                    WHERE task_id = ?
                    """,
                    (normalized, self._now(), str(task_id)),
                )
            else:
                cursor = conn.execute(
                    """
                    UPDATE marketing_tasks
                    SET status = ?, output_json = ?, updated_at = ?
                    WHERE task_id = ?
                    """,
                    (
                        normalized,
                        json.dumps(output_data, ensure_ascii=False),
                        self._now(),
                        str(task_id),
                    ),
                )
            conn.commit()

        if cursor.rowcount == 0:
            raise ValueError("TASK_NOT_FOUND")
        return self.get_campaign_task(task_id)

    # =====================================================
    # Runtime State
    # =====================================================

    def set_state(self, key, value):

        payload = json.dumps(
            value,
            ensure_ascii=False
        )

        now = self._now()

        with self._connect() as conn:

            conn.execute(
                """
                INSERT INTO runtime_state (
                    state_key,
                    state_value_json,
                    updated_at
                )
                VALUES (?, ?, ?)

                ON CONFLICT(state_key)
                DO UPDATE SET
                    state_value_json = excluded.state_value_json,
                    updated_at = excluded.updated_at
                """,
                (
                    str(key),
                    payload,
                    now
                )
            )

            conn.commit()

    # =====================================================
    # Phase 2-C Campaign Brief System
    # =====================================================

    CAMPAIGN_BRIEF_STATUSES = {
        "DRAFT", "READY", "SUPERSEDED", "CANCELLED",
    }

    def _normalize_campaign_brief_status(self, value):
        status = str(value or "DRAFT").strip().upper()
        if status not in self.CAMPAIGN_BRIEF_STATUSES:
            raise ValueError("INVALID_CAMPAIGN_BRIEF_STATUS")
        return status

    def _decode_campaign_brief_row(self, row):
        if row is None:
            return None

        item = dict(row)
        for source_key, target_key, default in (
            ("target_audience_json", "target_audience", {}),
            ("channels_json", "channels", []),
            ("constraints_json", "constraints", {}),
            ("success_metrics_json", "success_metrics", {}),
        ):
            raw = item.pop(source_key, "")
            try:
                item[target_key] = json.loads(raw)
            except Exception:
                item[target_key] = default

        item["verification_required"] = bool(
            item.get("verification_required", 1)
        )
        return item

    def create_campaign_brief(self, brief):
        campaign_id = str(
            brief.get("campaign_id", "")
        ).strip()
        if not campaign_id:
            raise ValueError("BRIEF_CAMPAIGN_ID_REQUIRED")
        if self.get_campaign(campaign_id) is None:
            raise ValueError("CAMPAIGN_NOT_FOUND")

        brief_id = str(
            brief.get("brief_id", "")
        ).strip()
        if not brief_id:
            raise ValueError("BRIEF_ID_REQUIRED")

        target_audience = self._json_object(
            brief.get("target_audience"),
            "BRIEF_TARGET_AUDIENCE_INVALID",
        )
        channels = self._json_list(
            brief.get("channels"),
            "BRIEF_CHANNELS_INVALID",
        )
        constraints = self._json_object(
            brief.get("constraints"),
            "BRIEF_CONSTRAINTS_INVALID",
        )
        success_metrics = self._json_object(
            brief.get("success_metrics"),
            "BRIEF_SUCCESS_METRICS_INVALID",
        )

        source_task_id = brief.get("source_task_id")
        if source_task_id is not None:
            source_task_id = str(source_task_id).strip() or None

        with self._connect() as conn:
            if source_task_id:
                task = conn.execute(
                    """
                    SELECT campaign_id
                    FROM marketing_tasks
                    WHERE task_id = ?
                    """,
                    (source_task_id,),
                ).fetchone()
                if task is None:
                    raise ValueError("BRIEF_SOURCE_TASK_NOT_FOUND")
                if task["campaign_id"] != campaign_id:
                    raise ValueError(
                        "BRIEF_SOURCE_TASK_CAMPAIGN_MISMATCH"
                    )

            requested_version = brief.get("version")
            if requested_version is None:
                row = conn.execute(
                    """
                    SELECT COALESCE(MAX(version), 0) AS max_version
                    FROM marketing_campaign_briefs
                    WHERE campaign_id = ?
                    """,
                    (campaign_id,),
                ).fetchone()
                version = int(row["max_version"] or 0) + 1
            else:
                try:
                    version = int(requested_version)
                except Exception as exc:
                    raise ValueError("BRIEF_VERSION_INVALID") from exc
                if version < 1:
                    raise ValueError("BRIEF_VERSION_INVALID")

            status = self._normalize_campaign_brief_status(
                brief.get("status", "DRAFT")
            )
            now = self._now()

            try:
                conn.execute(
                    """
                    INSERT INTO marketing_campaign_briefs (
                        brief_id, campaign_id, version, status,
                        title, objective, target_audience_json,
                        key_message, channels_json, offer,
                        call_to_action, constraints_json,
                        success_metrics_json, verification_required,
                        source_task_id, created_by_agent_id,
                        created_at, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        brief_id,
                        campaign_id,
                        version,
                        status,
                        str(brief.get("title", "")),
                        str(brief.get("objective", "")),
                        json.dumps(
                            target_audience,
                            ensure_ascii=False,
                        ),
                        str(brief.get("key_message", "")),
                        json.dumps(
                            [str(value) for value in channels],
                            ensure_ascii=False,
                        ),
                        str(brief.get("offer", "")),
                        str(brief.get("call_to_action", "")),
                        json.dumps(
                            constraints,
                            ensure_ascii=False,
                        ),
                        json.dumps(
                            success_metrics,
                            ensure_ascii=False,
                        ),
                        1 if brief.get(
                            "verification_required",
                            True,
                        ) else 0,
                        source_task_id,
                        str(
                            brief.get(
                                "created_by_agent_id",
                                "01",
                            )
                        ).zfill(2),
                        now,
                        now,
                    ),
                )
                conn.commit()
            except sqlite3.IntegrityError as exc:
                message = str(exc).upper()
                if "BRIEF_ID" in message or "UNIQUE" in message:
                    raise ValueError(
                        "CAMPAIGN_BRIEF_ALREADY_EXISTS"
                    ) from exc
                raise

        return self.get_campaign_brief(brief_id)

    def get_campaign_brief(self, brief_id):
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM marketing_campaign_briefs
                WHERE brief_id = ?
                """,
                (str(brief_id),),
            ).fetchone()
        return self._decode_campaign_brief_row(row)

    def list_campaign_briefs(
        self,
        campaign_id,
        status=None,
        limit=100,
    ):
        if self.get_campaign(campaign_id) is None:
            raise ValueError("CAMPAIGN_NOT_FOUND")

        limit = max(1, min(int(limit), 1000))
        query = (
            "SELECT * FROM marketing_campaign_briefs "
            "WHERE campaign_id = ?"
        )
        params = [str(campaign_id)]

        if status:
            query += " AND status = ?"
            params.append(
                self._normalize_campaign_brief_status(status)
            )

        query += " ORDER BY version DESC LIMIT ?"
        params.append(limit)

        with self._connect() as conn:
            rows = conn.execute(
                query,
                tuple(params),
            ).fetchall()

        return [
            self._decode_campaign_brief_row(row)
            for row in rows
        ]

    def get_latest_campaign_brief(
        self,
        campaign_id,
        status=None,
    ):
        rows = self.list_campaign_briefs(
            campaign_id,
            status=status,
            limit=1,
        )
        return rows[0] if rows else None

    def update_campaign_brief_status(
        self,
        brief_id,
        status,
    ):
        normalized = self._normalize_campaign_brief_status(
            status
        )
        with self._connect() as conn:
            cursor = conn.execute(
                """
                UPDATE marketing_campaign_briefs
                SET status = ?, updated_at = ?
                WHERE brief_id = ?
                """,
                (
                    normalized,
                    self._now(),
                    str(brief_id),
                ),
            )
            conn.commit()

        if cursor.rowcount == 0:
            raise ValueError("CAMPAIGN_BRIEF_NOT_FOUND")
        return self.get_campaign_brief(brief_id)


    # =====================================================
    # Phase 2-D Content Production Workflow
    # =====================================================

    CONTENT_WORKFLOW_STATUSES = {
        "PLANNED", "PRODUCING", "DRAFT",
        "REVIEW_READY", "BLOCKED", "CANCELLED",
    }

    def _normalize_content_workflow_status(self, value):
        status = str(value or "PLANNED").strip().upper()
        if status not in self.CONTENT_WORKFLOW_STATUSES:
            raise ValueError("INVALID_CONTENT_WORKFLOW_STATUS")
        return status

    def _content_workflow_row(self, row):
        if row is None:
            return None
        item = dict(row)
        for source_key, target_key in (
            ("plan_json", "plan"),
            ("designer_handoff_json", "designer_handoff"),
            ("metadata_json", "metadata"),
        ):
            raw = item.pop(source_key, "{}")
            try:
                item[target_key] = json.loads(raw)
            except Exception:
                item[target_key] = {}
        item["current_version"] = int(
            item.get("current_version", 0) or 0
        )
        return item

    def create_content_workflow(self, item):
        content_id = str(item.get("content_id", "")).strip()
        campaign_id = str(item.get("campaign_id", "")).strip()
        brief_id = str(item.get("brief_id", "")).strip()
        title = str(item.get("title", "")).strip()
        channel = str(item.get("channel", "")).strip().upper()

        if not content_id:
            raise ValueError("CONTENT_WORKFLOW_ID_REQUIRED")
        if not campaign_id:
            raise ValueError("CONTENT_WORKFLOW_CAMPAIGN_REQUIRED")
        if not brief_id:
            raise ValueError("CONTENT_WORKFLOW_BRIEF_REQUIRED")
        if not title:
            raise ValueError("CONTENT_WORKFLOW_TITLE_REQUIRED")
        if not channel:
            raise ValueError("CONTENT_WORKFLOW_CHANNEL_REQUIRED")

        workflow_status = self._normalize_content_workflow_status(
            item.get("workflow_status", "PLANNED")
        )
        if workflow_status != "PLANNED":
            raise ValueError("CONTENT_WORKFLOW_MUST_START_PLANNED")

        plan = self._json_object(
            item.get("plan"),
            "CONTENT_PLAN_INVALID",
        )
        metadata = self._json_object(
            item.get("metadata"),
            "CONTENT_METADATA_INVALID",
        )
        designer_handoff = self._json_object(
            item.get("designer_handoff"),
            "CONTENT_DESIGNER_HANDOFF_INVALID",
        )

        planner_task_id = str(
            item.get("planner_task_id", "")
        ).strip()
        copy_task_id = str(
            item.get("copy_task_id", "")
        ).strip()
        designer_task_id = str(
            item.get("designer_task_id", "")
        ).strip()

        if not all(
            [planner_task_id, copy_task_id, designer_task_id]
        ):
            raise ValueError("CONTENT_WORKFLOW_TASK_IDS_REQUIRED")

        now = self._now()

        with self._connect() as conn:
            campaign = conn.execute(
                """
                SELECT campaign_id
                FROM marketing_campaigns
                WHERE campaign_id = ?
                """,
                (campaign_id,),
            ).fetchone()
            if campaign is None:
                raise ValueError("CAMPAIGN_NOT_FOUND")

            brief = conn.execute(
                """
                SELECT campaign_id, status
                FROM marketing_campaign_briefs
                WHERE brief_id = ?
                """,
                (brief_id,),
            ).fetchone()
            if brief is None:
                raise ValueError("CAMPAIGN_BRIEF_NOT_FOUND")
            if brief["campaign_id"] != campaign_id:
                raise ValueError(
                    "CONTENT_BRIEF_CAMPAIGN_MISMATCH"
                )
            if brief["status"] != "READY":
                raise ValueError(
                    "CONTENT_REQUIRES_READY_BRIEF"
                )

            for task_id in (
                planner_task_id,
                copy_task_id,
                designer_task_id,
            ):
                task = conn.execute(
                    """
                    SELECT campaign_id
                    FROM marketing_tasks
                    WHERE task_id = ?
                    """,
                    (task_id,),
                ).fetchone()
                if task is None:
                    raise ValueError(
                        "CONTENT_WORKFLOW_TASK_NOT_FOUND"
                    )
                if task["campaign_id"] != campaign_id:
                    raise ValueError(
                        "CONTENT_WORKFLOW_TASK_CAMPAIGN_MISMATCH"
                    )

            try:
                conn.execute(
                    """
                    INSERT INTO marketing_content_workflows (
                        content_id, campaign_id, brief_id, title,
                        content_type, channel, workflow_status,
                        planner_task_id, copy_task_id,
                        designer_task_id, current_version,
                        plan_json, designer_handoff_json,
                        metadata_json, created_at, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        content_id,
                        campaign_id,
                        brief_id,
                        title,
                        str(
                            item.get("content_type", "POST")
                        ).strip().upper() or "POST",
                        channel,
                        "PLANNED",
                        planner_task_id,
                        copy_task_id,
                        designer_task_id,
                        0,
                        json.dumps(plan, ensure_ascii=False),
                        json.dumps(
                            designer_handoff,
                            ensure_ascii=False,
                        ),
                        json.dumps(
                            metadata,
                            ensure_ascii=False,
                        ),
                        now,
                        now,
                    ),
                )
                conn.commit()
            except sqlite3.IntegrityError as exc:
                if "UNIQUE" in str(exc).upper():
                    raise ValueError(
                        "CONTENT_WORKFLOW_ID_ALREADY_EXISTS"
                    ) from exc
                raise

        return self.get_content_workflow(content_id)

    def get_content_workflow(self, content_id):
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM marketing_content_workflows
                WHERE content_id = ?
                LIMIT 1
                """,
                (str(content_id),),
            ).fetchone()
        return self._content_workflow_row(row)

    def list_content_workflows(
        self,
        campaign_id=None,
        workflow_status=None,
        limit=100,
    ):
        clauses = []
        params = []

        if campaign_id is not None:
            clauses.append("campaign_id = ?")
            params.append(str(campaign_id))

        if workflow_status is not None:
            normalized = self._normalize_content_workflow_status(
                workflow_status
            )
            clauses.append("workflow_status = ?")
            params.append(normalized)

        where_sql = (
            " WHERE " + " AND ".join(clauses)
            if clauses
            else ""
        )

        with self._connect() as conn:
            rows = conn.execute(
                f"""
                SELECT *
                FROM marketing_content_workflows
                {where_sql}
                ORDER BY created_at ASC, content_id ASC
                LIMIT ?
                """,
                (*params, max(1, min(int(limit), 1000))),
            ).fetchall()

        return [
            self._content_workflow_row(row)
            for row in rows
        ]

    def update_content_workflow(
        self,
        content_id,
        *,
        workflow_status=None,
        current_version=None,
        plan=None,
        designer_handoff=None,
        metadata=None,
    ):
        current = self.get_content_workflow(content_id)
        if current is None:
            raise ValueError("CONTENT_WORKFLOW_NOT_FOUND")

        updates = []
        params = []

        if workflow_status is not None:
            updates.append("workflow_status = ?")
            params.append(
                self._normalize_content_workflow_status(
                    workflow_status
                )
            )

        if current_version is not None:
            version = int(current_version)
            if version < 0:
                raise ValueError(
                    "CONTENT_WORKFLOW_VERSION_INVALID"
                )
            updates.append("current_version = ?")
            params.append(version)

        if plan is not None:
            value = self._json_object(
                plan,
                "CONTENT_PLAN_INVALID",
            )
            updates.append("plan_json = ?")
            params.append(
                json.dumps(value, ensure_ascii=False)
            )

        if designer_handoff is not None:
            value = self._json_object(
                designer_handoff,
                "CONTENT_DESIGNER_HANDOFF_INVALID",
            )
            updates.append("designer_handoff_json = ?")
            params.append(
                json.dumps(value, ensure_ascii=False)
            )

        if metadata is not None:
            value = self._json_object(
                metadata,
                "CONTENT_METADATA_INVALID",
            )
            updates.append("metadata_json = ?")
            params.append(
                json.dumps(value, ensure_ascii=False)
            )

        if not updates:
            return current

        updates.append("updated_at = ?")
        params.append(self._now())
        params.append(str(content_id))

        with self._connect() as conn:
            conn.execute(
                f"""
                UPDATE marketing_content_workflows
                SET {", ".join(updates)}
                WHERE content_id = ?
                """,
                tuple(params),
            )
            conn.commit()

        return self.get_content_workflow(content_id)

    # =====================================================
    # Phase 2-E Creative Brief / Asset Model
    # =====================================================

    @staticmethod
    def _normalize_creative_brief_status(value):
        status = str(value or "DRAFT").strip().upper()
        allowed = {
            "DRAFT",
            "READY",
            "SUPERSEDED",
            "CANCELLED",
        }
        if status not in allowed:
            raise ValueError("CREATIVE_BRIEF_STATUS_INVALID")
        return status

    @staticmethod
    def _normalize_asset_status(value):
        status = str(value or "REQUESTED").strip().upper()
        allowed = {
            "REQUESTED",
            "GENERATING",
            "GENERATED",
            "UPLOADED",
            "READY",
            "REJECTED",
            "FAILED",
            "ARCHIVED",
        }
        if status not in allowed:
            raise ValueError("ASSET_STATUS_INVALID")
        return status

    @staticmethod
    def _normalize_asset_type(value):
        asset_type = str(value or "").strip().upper()
        allowed = {
            "IMAGE",
            "VIDEO",
            "THUMBNAIL",
            "DOCUMENT",
            "OTHER",
        }
        if asset_type not in allowed:
            raise ValueError("ASSET_TYPE_INVALID")
        return asset_type

    def _creative_brief_row(self, row):
        if row is None:
            return None
        item = dict(row)
        for source_key, target_key, fallback in (
            ("visual_direction_json", "visual_direction", {}),
            ("required_assets_json", "required_assets", []),
            ("brand_rules_json", "brand_rules", {}),
            ("dimensions_json", "dimensions", {}),
        ):
            raw = item.pop(source_key, None)
            try:
                item[target_key] = json.loads(raw) if raw else fallback
            except Exception:
                item[target_key] = fallback
        item["version"] = int(item.get("version", 0) or 0)
        item["source_content_version"] = int(
            item.get("source_content_version", 0) or 0
        )
        return item

    def _asset_row(self, row):
        if row is None:
            return None
        item = dict(row)
        raw = item.pop("metadata_json", "{}")
        try:
            item["metadata"] = json.loads(raw)
        except Exception:
            item["metadata"] = {}
        for key in (
            "version",
            "source_content_version",
        ):
            item[key] = int(item.get(key, 0) or 0)
        return item

    def create_creative_brief(self, item):
        creative_brief_id = str(
            item.get("creative_brief_id", "")
        ).strip()
        content_id = str(item.get("content_id", "")).strip()

        if not creative_brief_id:
            raise ValueError("CREATIVE_BRIEF_ID_REQUIRED")
        if not content_id:
            raise ValueError("CREATIVE_BRIEF_CONTENT_ID_REQUIRED")

        workflow = self.get_content_workflow(content_id)
        if workflow is None:
            raise ValueError("CONTENT_WORKFLOW_NOT_FOUND")
        if workflow.get("workflow_status") != "REVIEW_READY":
            raise ValueError(
                "CREATIVE_BRIEF_REQUIRES_REVIEW_READY_CONTENT"
            )

        current_version = int(
            workflow.get("current_version", 0) or 0
        )
        if current_version < 1:
            raise ValueError("CREATIVE_BRIEF_CONTENT_VERSION_REQUIRED")

        source_version = int(
            item.get("source_content_version", current_version)
        )
        if source_version != current_version:
            raise ValueError("CREATIVE_BRIEF_STALE_CONTENT_VERSION")

        if self.get_content_object(
            content_id,
            source_version,
        ) is None:
            raise ValueError("CONTENT_VERSION_NOT_FOUND")

        requested_status = self._normalize_creative_brief_status(
            item.get("status", "DRAFT")
        )
        if requested_status != "DRAFT":
            raise ValueError("CREATIVE_BRIEF_MUST_START_DRAFT")

        visual_direction = self._json_object(
            item.get("visual_direction"),
            "CREATIVE_VISUAL_DIRECTION_INVALID",
        )
        required_assets = self._json_list(
            item.get("required_assets"),
            "CREATIVE_REQUIRED_ASSETS_INVALID",
        )
        brand_rules = self._json_object(
            item.get("brand_rules"),
            "CREATIVE_BRAND_RULES_INVALID",
        )
        dimensions = self._json_object(
            item.get("dimensions"),
            "CREATIVE_DIMENSIONS_INVALID",
        )

        now = self._now()

        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT COALESCE(MAX(version), 0) AS max_version
                FROM marketing_creative_briefs
                WHERE content_id = ?
                """,
                (content_id,),
            ).fetchone()
            version = int(row["max_version"] or 0) + 1

            try:
                conn.execute(
                    """
                    INSERT INTO marketing_creative_briefs (
                        creative_brief_id,
                        content_id,
                        campaign_id,
                        version,
                        status,
                        source_content_version,
                        visual_direction_json,
                        required_assets_json,
                        brand_rules_json,
                        dimensions_json,
                        prompt_guidance,
                        created_by_agent_id,
                        created_at,
                        updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        creative_brief_id,
                        content_id,
                        workflow["campaign_id"],
                        version,
                        "DRAFT",
                        source_version,
                        json.dumps(
                            visual_direction,
                            ensure_ascii=False,
                        ),
                        json.dumps(
                            required_assets,
                            ensure_ascii=False,
                        ),
                        json.dumps(
                            brand_rules,
                            ensure_ascii=False,
                        ),
                        json.dumps(
                            dimensions,
                            ensure_ascii=False,
                        ),
                        str(item.get("prompt_guidance", "")),
                        str(
                            item.get(
                                "created_by_agent_id",
                                "07",
                            )
                        ),
                        now,
                        now,
                    ),
                )
                conn.commit()
            except sqlite3.IntegrityError as exc:
                if "UNIQUE" in str(exc).upper():
                    raise ValueError(
                        "CREATIVE_BRIEF_ID_ALREADY_EXISTS"
                    ) from exc
                raise

        return self.get_creative_brief(creative_brief_id)

    def get_creative_brief(self, creative_brief_id):
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM marketing_creative_briefs
                WHERE creative_brief_id = ?
                LIMIT 1
                """,
                (str(creative_brief_id),),
            ).fetchone()
        return self._creative_brief_row(row)

    def list_creative_briefs(
        self,
        content_id=None,
        status=None,
        limit=100,
    ):
        clauses = []
        params = []

        if content_id is not None:
            clauses.append("content_id = ?")
            params.append(str(content_id))

        if status is not None:
            clauses.append("status = ?")
            params.append(
                self._normalize_creative_brief_status(status)
            )

        where_sql = (
            " WHERE " + " AND ".join(clauses)
            if clauses
            else ""
        )

        with self._connect() as conn:
            rows = conn.execute(
                f"""
                SELECT *
                FROM marketing_creative_briefs
                {where_sql}
                ORDER BY version ASC, created_at ASC
                LIMIT ?
                """,
                (*params, max(1, min(int(limit), 1000))),
            ).fetchall()

        return [
            self._creative_brief_row(row)
            for row in rows
        ]

    def mark_creative_brief_ready(self, creative_brief_id):
        brief = self.get_creative_brief(creative_brief_id)
        if brief is None:
            raise ValueError("CREATIVE_BRIEF_NOT_FOUND")
        if brief.get("status") == "CANCELLED":
            raise ValueError("CREATIVE_BRIEF_CANCELLED")

        workflow = self.get_content_workflow(
            brief["content_id"]
        )
        if workflow is None:
            raise ValueError("CONTENT_WORKFLOW_NOT_FOUND")
        if workflow.get("workflow_status") != "REVIEW_READY":
            raise ValueError(
                "CREATIVE_BRIEF_REQUIRES_REVIEW_READY_CONTENT"
            )
        if int(workflow.get("current_version", 0) or 0) != int(
            brief["source_content_version"]
        ):
            raise ValueError("CREATIVE_BRIEF_STALE_CONTENT_VERSION")

        if not brief.get("visual_direction"):
            raise ValueError(
                "CREATIVE_VISUAL_DIRECTION_REQUIRED"
            )
        if not brief.get("required_assets"):
            raise ValueError(
                "CREATIVE_REQUIRED_ASSETS_REQUIRED"
            )

        now = self._now()

        with self._connect() as conn:
            conn.execute(
                """
                UPDATE marketing_creative_briefs
                SET status = 'SUPERSEDED',
                    updated_at = ?
                WHERE content_id = ?
                  AND status = 'READY'
                  AND creative_brief_id <> ?
                """,
                (
                    now,
                    brief["content_id"],
                    brief["creative_brief_id"],
                ),
            )
            conn.execute(
                """
                UPDATE marketing_creative_briefs
                SET status = 'READY',
                    updated_at = ?
                WHERE creative_brief_id = ?
                """,
                (now, brief["creative_brief_id"]),
            )
            conn.commit()

        return self.get_creative_brief(creative_brief_id)

    def create_marketing_asset(self, item):
        asset_id = str(item.get("asset_id", "")).strip()
        creative_brief_id = str(
            item.get("creative_brief_id", "")
        ).strip()

        if not asset_id:
            raise ValueError("ASSET_ID_REQUIRED")
        if not creative_brief_id:
            raise ValueError("ASSET_CREATIVE_BRIEF_REQUIRED")

        brief = self.get_creative_brief(creative_brief_id)
        if brief is None:
            raise ValueError("CREATIVE_BRIEF_NOT_FOUND")
        if brief.get("status") != "READY":
            raise ValueError("ASSET_REQUIRES_READY_CREATIVE_BRIEF")

        requested_status = self._normalize_asset_status(
            item.get("status", "REQUESTED")
        )
        if requested_status != "REQUESTED":
            raise ValueError("ASSET_MUST_START_REQUESTED")

        asset_type = self._normalize_asset_type(
            item.get("asset_type")
        )
        metadata = self._json_object(
            item.get("metadata"),
            "ASSET_METADATA_INVALID",
        )

        width = item.get("width")
        height = item.get("height")
        if width is not None:
            width = int(width)
            if width <= 0:
                raise ValueError("ASSET_WIDTH_INVALID")
        if height is not None:
            height = int(height)
            if height <= 0:
                raise ValueError("ASSET_HEIGHT_INVALID")

        now = self._now()

        with self._connect() as conn:
            try:
                conn.execute(
                    """
                    INSERT INTO marketing_assets (
                        asset_id,
                        creative_brief_id,
                        content_id,
                        campaign_id,
                        asset_type,
                        asset_role,
                        version,
                        status,
                        source_content_version,
                        provider,
                        storage_uri,
                        public_url,
                        checksum,
                        mime_type,
                        width,
                        height,
                        metadata_json,
                        created_at,
                        updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, 'REQUESTED', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        asset_id,
                        creative_brief_id,
                        brief["content_id"],
                        brief["campaign_id"],
                        asset_type,
                        str(item.get("asset_role", "")).strip().upper(),
                        max(1, int(item.get("version", 1))),
                        int(brief["source_content_version"]),
                        str(item.get("provider", "")).strip(),
                        str(item.get("storage_uri", "")).strip(),
                        str(item.get("public_url", "")).strip(),
                        str(item.get("checksum", "")).strip(),
                        str(item.get("mime_type", "")).strip(),
                        width,
                        height,
                        json.dumps(metadata, ensure_ascii=False),
                        now,
                        now,
                    ),
                )
                conn.commit()
            except sqlite3.IntegrityError as exc:
                if "UNIQUE" in str(exc).upper():
                    raise ValueError("ASSET_ID_ALREADY_EXISTS") from exc
                raise

        return self.get_marketing_asset(asset_id)

    def get_marketing_asset(self, asset_id):
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM marketing_assets
                WHERE asset_id = ?
                LIMIT 1
                """,
                (str(asset_id),),
            ).fetchone()
        return self._asset_row(row)

    def list_marketing_assets(
        self,
        creative_brief_id=None,
        content_id=None,
        status=None,
        limit=100,
    ):
        clauses = []
        params = []

        if creative_brief_id is not None:
            clauses.append("creative_brief_id = ?")
            params.append(str(creative_brief_id))
        if content_id is not None:
            clauses.append("content_id = ?")
            params.append(str(content_id))
        if status is not None:
            clauses.append("status = ?")
            params.append(
                self._normalize_asset_status(status)
            )

        where_sql = (
            " WHERE " + " AND ".join(clauses)
            if clauses
            else ""
        )

        with self._connect() as conn:
            rows = conn.execute(
                f"""
                SELECT *
                FROM marketing_assets
                {where_sql}
                ORDER BY created_at ASC, asset_id ASC
                LIMIT ?
                """,
                (*params, max(1, min(int(limit), 1000))),
            ).fetchall()

        return [
            self._asset_row(row)
            for row in rows
        ]

    def update_marketing_asset_status(
        self,
        asset_id,
        status,
        *,
        provider=None,
        storage_uri=None,
        public_url=None,
        checksum=None,
        mime_type=None,
        metadata=None,
    ):
        asset = self.get_marketing_asset(asset_id)
        if asset is None:
            raise ValueError("ASSET_NOT_FOUND")

        next_status = self._normalize_asset_status(status)
        current_status = asset["status"]

        transitions = {
            "REQUESTED": {"GENERATING", "FAILED", "REJECTED"},
            "GENERATING": {"GENERATED", "FAILED", "REJECTED"},
            "GENERATED": {"UPLOADED", "READY", "FAILED", "REJECTED"},
            "UPLOADED": {"READY", "FAILED", "REJECTED"},
            "READY": {"ARCHIVED", "REJECTED"},
            "REJECTED": {"ARCHIVED"},
            "FAILED": {"REQUESTED", "ARCHIVED"},
            "ARCHIVED": set(),
        }

        if (
            next_status != current_status
            and next_status not in transitions.get(
                current_status,
                set(),
            )
        ):
            raise ValueError("ASSET_STATUS_TRANSITION_BLOCKED")

        updates = ["status = ?", "updated_at = ?"]
        params = [next_status, self._now()]

        for column, value in (
            ("provider", provider),
            ("storage_uri", storage_uri),
            ("public_url", public_url),
            ("checksum", checksum),
            ("mime_type", mime_type),
        ):
            if value is not None:
                updates.append(f"{column} = ?")
                params.append(str(value).strip())

        if metadata is not None:
            parsed = self._json_object(
                metadata,
                "ASSET_METADATA_INVALID",
            )
            updates.append("metadata_json = ?")
            params.append(
                json.dumps(parsed, ensure_ascii=False)
            )

        params.append(str(asset_id))

        with self._connect() as conn:
            conn.execute(
                f"""
                UPDATE marketing_assets
                SET {", ".join(updates)}
                WHERE asset_id = ?
                """,
                tuple(params),
            )
            conn.commit()

        return self.get_marketing_asset(asset_id)

    # =====================================================
    # Phase 2-F Claim-Level Fact Binding
    # =====================================================

    @staticmethod
    def _normalize_content_claim_type(value):
        claim_type = str(
            value or "FACTUAL"
        ).strip().upper()

        if claim_type not in {
            "FACTUAL",
            "NON_FACTUAL",
        }:
            raise ValueError(
                "CONTENT_CLAIM_TYPE_INVALID"
            )

        return claim_type

    @staticmethod
    def _normalize_content_claim_status(value):
        status = str(
            value or "DRAFT"
        ).strip().upper()

        if status not in {
            "DRAFT",
            "BOUND",
            "READY",
            "REJECTED",
        }:
            raise ValueError(
                "CONTENT_CLAIM_STATUS_INVALID"
            )

        return status

    @staticmethod
    def _content_claim_row(row):
        if row is None:
            return None

        item = dict(row)

        try:
            item["metadata"] = json.loads(
                item.pop(
                    "metadata_json",
                    "{}",
                )
            )
        except Exception:
            item["metadata"] = {}

        item["requires_evidence"] = bool(
            item.get(
                "requires_evidence",
                0,
            )
        )

        return item

    def create_content_claim(self, item):
        claim_id = str(
            item.get("claim_id", "")
        ).strip()

        content_id = str(
            item.get("content_id", "")
        ).strip()

        claim_text = str(
            item.get("claim_text", "")
        ).strip()

        if not claim_id:
            raise ValueError(
                "CONTENT_CLAIM_ID_REQUIRED"
            )

        if not content_id:
            raise ValueError(
                "CONTENT_CLAIM_CONTENT_ID_REQUIRED"
            )

        if not claim_text:
            raise ValueError(
                "CONTENT_CLAIM_TEXT_REQUIRED"
            )

        workflow = self.get_content_workflow(
            content_id
        )

        if workflow is None:
            raise ValueError(
                "CONTENT_WORKFLOW_NOT_FOUND"
            )

        current_version = int(
            workflow.get(
                "current_version",
                0,
            )
            or 0
        )

        content_version = int(
            item.get(
                "content_version",
                current_version,
            )
            or 0
        )

        if (
            content_version < 1
            or
            content_version != current_version
        ):
            raise ValueError(
                "CONTENT_CLAIM_STALE_CONTENT_VERSION"
            )

        if self.get_content_object(
            content_id,
            content_version,
        ) is None:
            raise ValueError(
                "CONTENT_VERSION_NOT_FOUND"
            )

        claim_type = (
            self._normalize_content_claim_type(
                item.get(
                    "claim_type",
                    "FACTUAL",
                )
            )
        )

        requires_evidence = bool(
            item.get(
                "requires_evidence",
                claim_type == "FACTUAL",
            )
        )

        if (
            claim_type == "FACTUAL"
            and not requires_evidence
        ):
            raise ValueError(
                "FACTUAL_CLAIM_REQUIRES_EVIDENCE"
            )

        requested_status = (
            self._normalize_content_claim_status(
                item.get(
                    "status",
                    "DRAFT",
                )
            )
        )

        if requested_status != "DRAFT":
            raise ValueError(
                "CONTENT_CLAIM_MUST_START_DRAFT"
            )

        metadata = item.get(
            "metadata",
            {},
        )

        if not isinstance(
            metadata,
            dict,
        ):
            raise ValueError(
                "CONTENT_CLAIM_METADATA_INVALID"
            )

        now = self._now()

        with self._connect() as conn:
            try:
                conn.execute(
                    """
                    INSERT INTO marketing_content_claims (
                        claim_id,
                        content_id,
                        campaign_id,
                        content_version,
                        claim_text,
                        claim_type,
                        requires_evidence,
                        status,
                        created_by_agent_id,
                        metadata_json,
                        created_at,
                        updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        claim_id,
                        content_id,
                        workflow["campaign_id"],
                        content_version,
                        claim_text,
                        claim_type,
                        1
                        if requires_evidence
                        else 0,
                        "DRAFT",
                        str(
                            item.get(
                                "created_by_agent_id",
                                "06",
                            )
                        ),
                        json.dumps(
                            metadata,
                            ensure_ascii=False,
                        ),
                        now,
                        now,
                    ),
                )
                conn.commit()

            except sqlite3.IntegrityError as exc:
                if "UNIQUE" in str(
                    exc
                ).upper():
                    raise ValueError(
                        "CONTENT_CLAIM_ID_ALREADY_EXISTS"
                    ) from exc
                raise

        return self.get_content_claim(
            claim_id
        )

    def get_content_claim(self, claim_id):
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM marketing_content_claims
                WHERE claim_id = ?
                LIMIT 1
                """,
                (
                    str(claim_id),
                ),
            ).fetchone()

        return self._content_claim_row(
            row
        )

    def list_content_claims(
        self,
        content_id,
        content_version=None,
    ):
        content_id = str(
            content_id
        )

        with self._connect() as conn:
            if content_version is None:
                rows = conn.execute(
                    """
                    SELECT *
                    FROM marketing_content_claims
                    WHERE content_id = ?
                    ORDER BY created_at ASC, claim_id ASC
                    """,
                    (
                        content_id,
                    ),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT *
                    FROM marketing_content_claims
                    WHERE content_id = ?
                      AND content_version = ?
                    ORDER BY created_at ASC, claim_id ASC
                    """,
                    (
                        content_id,
                        int(
                            content_version
                        ),
                    ),
                ).fetchall()

        return [
            self._content_claim_row(
                row
            )
            for row in rows
        ]

    def update_content_claim_status(
        self,
        claim_id,
        status,
    ):
        claim = self.get_content_claim(
            claim_id
        )

        if claim is None:
            raise ValueError(
                "CONTENT_CLAIM_NOT_FOUND"
            )

        status = (
            self._normalize_content_claim_status(
                status
            )
        )

        transitions = {
            "DRAFT": {
                "BOUND",
                "READY",
                "REJECTED",
            },
            "BOUND": {
                "READY",
                "REJECTED",
            },
            "READY": {
                "REJECTED",
            },
            "REJECTED": set(),
        }

        if (
            status != claim["status"]
            and
            status not in transitions.get(
                claim["status"],
                set(),
            )
        ):
            raise ValueError(
                "CONTENT_CLAIM_STATUS_TRANSITION_BLOCKED"
            )

        with self._connect() as conn:
            conn.execute(
                """
                UPDATE marketing_content_claims
                SET status = ?,
                    updated_at = ?
                WHERE claim_id = ?
                """,
                (
                    status,
                    self._now(),
                    str(
                        claim_id
                    ),
                ),
            )
            conn.commit()

        return self.get_content_claim(
            claim_id
        )

    def bind_fact_to_content_claim(
        self,
        claim_id,
        fact_id,
        fact_version,
    ):
        claim = self.get_content_claim(
            claim_id
        )

        if claim is None:
            raise ValueError(
                "CONTENT_CLAIM_NOT_FOUND"
            )

        if claim.get(
            "status"
        ) == "REJECTED":
            raise ValueError(
                "CONTENT_CLAIM_REJECTED"
            )

        fact_id = str(
            fact_id
        ).strip()

        fact_version = int(
            fact_version
        )

        fact = self.get_fact_version(
            fact_id,
            fact_version,
        )

        if fact is None:
            raise ValueError(
                "CONTENT_CLAIM_FACT_NOT_FOUND"
            )

        verification_status = str(
            fact.get(
                "verification_status",
                "",
            )
        ).strip().upper()

        if verification_status not in {
            "PROVIDED",
            "VERIFIED",
        }:
            raise ValueError(
                "CONTENT_CLAIM_FACT_NOT_TRUSTED"
            )

        provenance = self.list_fact_provenance(
            fact_id,
            fact_version,
        )

        acceptable_provenance = [
            item
            for item in provenance
            if (
                str(
                    item.get(
                        "fact_hash",
                        "",
                    )
                )
                == str(
                    fact.get(
                        "fact_hash",
                        "",
                    )
                )
                and str(
                    item.get(
                        "verification_status",
                        "",
                    )
                ).strip().upper()
                in {
                    "PROVIDED",
                    "VERIFIED",
                }
            )
        ]

        if not acceptable_provenance:
            raise ValueError(
                "CONTENT_CLAIM_FACT_PROVENANCE_REQUIRED"
            )

        content_id = str(
            claim["content_id"]
        )

        content_version = int(
            claim["content_version"]
        )

        with self._connect() as conn:
            existing = conn.execute(
                """
                SELECT *
                FROM marketing_claim_fact_bindings
                WHERE claim_id = ?
                  AND fact_id = ?
                  AND fact_version = ?
                LIMIT 1
                """,
                (
                    str(
                        claim_id
                    ),
                    fact_id,
                    fact_version,
                ),
            ).fetchone()

            if existing is not None:
                return {
                    "idempotent": True,
                    "db_id": int(
                        existing["id"]
                    ),
                }

            conn.execute(
                """
                INSERT OR IGNORE INTO
                content_fact_bindings (
                    content_id,
                    content_version,
                    fact_id,
                    fact_version,
                    fact_hash,
                    bound_at
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    content_id,
                    content_version,
                    fact_id,
                    fact_version,
                    str(
                        fact["fact_hash"]
                    ),
                    self._now(),
                ),
            )

            _inserted_id = execute_insert_returning_id(
                conn,
                """
                INSERT INTO marketing_claim_fact_bindings (
                    claim_id,
                    content_id,
                    content_version,
                    fact_id,
                    fact_version,
                    fact_hash,
                    bound_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(
                        claim_id
                    ),
                    content_id,
                    content_version,
                    fact_id,
                    fact_version,
                    str(
                        fact["fact_hash"]
                    ),
                    self._now(),
                ),
                identity_column="id",
            )

            if claim.get(
                "status"
            ) == "DRAFT":
                conn.execute(
                    """
                    UPDATE marketing_content_claims
                    SET status = 'BOUND',
                        updated_at = ?
                    WHERE claim_id = ?
                    """,
                    (
                        self._now(),
                        str(
                            claim_id
                        ),
                    ),
                )

            conn.commit()

            return {
                "idempotent": False,
                "db_id":
                    _inserted_id,
            }

    def list_content_claim_fact_bindings(
        self,
        claim_id,
    ):
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT *
                FROM marketing_claim_fact_bindings
                WHERE claim_id = ?
                ORDER BY id ASC
                """,
                (
                    str(
                        claim_id
                    ),
                ),
            ).fetchall()

        return [
            dict(row)
            for row in rows
        ]


    def get_persistence_metrics(self):
        """
        Observability용 SQLite / Memory read-only metrics.
        """

        table_names = {
            "memory_logs": "shared_memory_logs",
            "approval_events": "approval_events",
            "fact_versions": "fact_versions",
            "content_objects": "content_objects",
            "content_fact_bindings": "content_fact_bindings",
            "campaigns": "marketing_campaigns",
            "campaign_tasks": "marketing_tasks",
            "campaign_briefs": "marketing_campaign_briefs",
            "content_workflows": "marketing_content_workflows",
            "creative_briefs": "marketing_creative_briefs",
            "marketing_assets": "marketing_assets",
            "content_claims": "marketing_content_claims",
            "claim_fact_bindings": "marketing_claim_fact_bindings",
            "qa_reviews": "marketing_qa_reviews",
            "revision_requests": "marketing_revision_requests",
            "ceo_approvals": "marketing_ceo_approvals",
            "publisher_jobs": "marketing_publisher_jobs",
            "publish_queue": "marketing_publish_queue",
            "workflow_audit_events": "marketing_workflow_audit_events",
            "recovery_actions": "marketing_recovery_actions",
            "runtime_state": "runtime_state"
        }

        result = {
            "counts": {},
            "database_size_bytes": 0,
            "latest_memory_log_at": None,
            "latest_approval_event_at": None
        }

        with self._connect() as conn:

            for key, table in table_names.items():

                row = conn.execute(
                    f"""
                    SELECT COUNT(*) AS count_value
                    FROM {table}
                    """
                ).fetchone()

                result[
                    "counts"
                ][key] = (
                    int(
                        row["count_value"]
                    )
                    if row is not None
                    else 0
                )

            row = conn.execute(
                """
                SELECT MAX(created_at)
                    AS latest_at
                FROM shared_memory_logs
                """
            ).fetchone()

            if row is not None:
                result[
                    "latest_memory_log_at"
                ] = row["latest_at"]

            row = conn.execute(
                """
                SELECT MAX(recorded_at)
                    AS latest_at
                FROM approval_events
                """
            ).fetchone()

            if row is not None:
                result[
                    "latest_approval_event_at"
                ] = row["latest_at"]

        try:
            result[
                "database_size_bytes"
            ] = int(
                self.db_path.stat().st_size
            )
        except Exception:
            result[
                "database_size_bytes"
            ] = 0

        return result


    # =====================================================
    # Phase 1-L-2 Source Registry Persistence
    # =====================================================

    def register_data_source(self, source):
        """
        Canonical Source Registry persistence.

        동일 source_id + 동일 canonical definition:
            idempotent success

        동일 source_id + 다른 definition:
            SOURCE_REGISTRY_CONFLICT

        enabled 상태는 별도 메서드로 변경한다.
        """

        required = [
            "source_id",
            "source_name",
            "source_type",
            "trust_level",
            "verification_required",
            "enabled"
        ]

        for field in required:
            if field not in source:
                raise ValueError(
                    f"SOURCE_FIELD_REQUIRED:{field}"
                )

        source_id = str(
            source["source_id"]
        ).strip()

        source_name = str(
            source["source_name"]
        ).strip()

        source_type = str(
            source["source_type"]
        ).strip()

        source_uri = str(
            source.get(
                "source_uri",
                ""
            )
        ).strip()

        trust_level = str(
            source["trust_level"]
        ).strip()

        verification_required = (
            1
            if bool(
                source["verification_required"]
            )
            else 0
        )

        enabled = (
            1
            if bool(source["enabled"])
            else 0
        )

        metadata_json = json.dumps(
            source.get(
                "metadata",
                {}
            ),
            ensure_ascii=False,
            sort_keys=True
        )

        now = self._now()

        with self._connect() as conn:

            existing = conn.execute(
                """
                SELECT *
                FROM data_sources
                WHERE source_id = ?
                LIMIT 1
                """,
                (
                    source_id,
                )
            ).fetchone()

            if existing is not None:

                same_definition = (
                    str(existing["source_name"])
                    == source_name

                    and str(existing["source_type"])
                    == source_type

                    and str(existing["source_uri"])
                    == source_uri

                    and str(existing["trust_level"])
                    == trust_level

                    and int(
                        existing[
                            "verification_required"
                        ]
                    )
                    == verification_required

                    and str(
                        existing["metadata_json"]
                    )
                    == metadata_json
                )

                if not same_definition:
                    raise ValueError(
                        "SOURCE_REGISTRY_CONFLICT"
                    )

                return {
                    "ok": True,
                    "idempotent": True,
                    "source_id": source_id,
                    "db_id": int(
                        existing["id"]
                    ),
                    "enabled": bool(
                        existing["enabled"]
                    )
                }

            _inserted_id = execute_insert_returning_id(
                conn,
                """
                INSERT INTO data_sources (
                    source_id,
                    source_name,
                    source_type,
                    source_uri,
                    trust_level,
                    verification_required,
                    enabled,
                    metadata_json,
                    created_at,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    source_id,
                    source_name,
                    source_type,
                    source_uri,
                    trust_level,
                    verification_required,
                    enabled,
                    metadata_json,
                    now,
                    now
                ),
                identity_column="id",
            )

            conn.commit()

            return {
                "ok": True,
                "idempotent": False,
                "source_id": source_id,
                "db_id": _inserted_id,
                "enabled": bool(enabled)
            }


    def get_data_source(self, source_id):

        with self._connect() as conn:

            row = conn.execute(
                """
                SELECT *
                FROM data_sources
                WHERE source_id = ?
                LIMIT 1
                """,
                (
                    str(source_id),
                )
            ).fetchone()

        if row is None:
            return None

        result = dict(row)

        result[
            "verification_required"
        ] = bool(
            result[
                "verification_required"
            ]
        )

        result[
            "enabled"
        ] = bool(
            result["enabled"]
        )

        try:
            result["metadata"] = json.loads(
                result.pop(
                    "metadata_json"
                )
            )
        except Exception:
            result["metadata"] = {}
            result.pop(
                "metadata_json",
                None
            )

        return result


    def list_data_sources(
        self,
        enabled_only=False
    ):

        with self._connect() as conn:

            if enabled_only:
                rows = conn.execute(
                    """
                    SELECT *
                    FROM data_sources
                    WHERE enabled = 1
                    ORDER BY source_id ASC
                    """
                ).fetchall()

            else:
                rows = conn.execute(
                    """
                    SELECT *
                    FROM data_sources
                    ORDER BY source_id ASC
                    """
                ).fetchall()

        results = []

        for row in rows:

            item = dict(row)

            item[
                "verification_required"
            ] = bool(
                item[
                    "verification_required"
                ]
            )

            item["enabled"] = bool(
                item["enabled"]
            )

            try:
                item["metadata"] = (
                    json.loads(
                        item.pop(
                            "metadata_json"
                        )
                    )
                )
            except Exception:
                item["metadata"] = {}
                item.pop(
                    "metadata_json",
                    None
                )

            results.append(item)

        return results


    def set_data_source_enabled(
        self,
        source_id,
        enabled
    ):

        source_id = str(
            source_id
        ).strip()

        enabled_value = (
            1
            if bool(enabled)
            else 0
        )

        with self._connect() as conn:

            existing = conn.execute(
                """
                SELECT *
                FROM data_sources
                WHERE source_id = ?
                LIMIT 1
                """,
                (
                    source_id,
                )
            ).fetchone()

            if existing is None:
                raise ValueError(
                    "SOURCE_NOT_FOUND"
                )

            current_enabled = int(
                existing["enabled"]
            )

            if (
                current_enabled
                == enabled_value
            ):
                return {
                    "ok": True,
                    "idempotent": True,
                    "source_id":
                        source_id,
                    "enabled":
                        bool(
                            current_enabled
                        )
                }

            conn.execute(
                """
                UPDATE data_sources
                SET enabled = ?,
                    updated_at = ?
                WHERE source_id = ?
                """,
                (
                    enabled_value,
                    self._now(),
                    source_id
                )
            )

            conn.commit()

        return {
            "ok": True,
            "idempotent": False,
            "source_id": source_id,
            "enabled": bool(
                enabled_value
            )
        }


    # =====================================================
    # Phase 1-L-3 Raw Ingestion Persistence
    # =====================================================

    def add_raw_ingestion_record(
        self,
        ingestion
    ):
        required = [
            "ingestion_id",
            "connector_id",
            "source_id",
            "external_record_id",
            "payload",
            "payload_hash",
            "verification_status",
            "retrieved_at",
            "ingested_at"
        ]

        for field in required:
            if field not in ingestion:
                raise ValueError(
                    f"RAW_INGESTION_FIELD_REQUIRED:{field}"
                )

        if (
            str(
                ingestion[
                    "verification_status"
                ]
            )
            != "PROVIDED"
        ):
            raise ValueError(
                "RAW_INGESTION_VERIFICATION_ESCALATION_BLOCKED"
            )

        source_id = str(
            ingestion["source_id"]
        )

        payload_json = json.dumps(
            ingestion["payload"],
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":")
        )

        with self._connect() as conn:

            source = conn.execute(
                """
                SELECT *
                FROM data_sources
                WHERE source_id = ?
                LIMIT 1
                """,
                (
                    source_id,
                )
            ).fetchone()

            if source is None:
                raise ValueError(
                    "RAW_INGESTION_SOURCE_NOT_FOUND"
                )

            if not bool(
                source["enabled"]
            ):
                raise ValueError(
                    "RAW_INGESTION_SOURCE_DISABLED"
                )

            existing = conn.execute(
                """
                SELECT *
                FROM raw_ingestion_records
                WHERE source_id = ?
                  AND external_record_id = ?
                  AND payload_hash = ?
                LIMIT 1
                """,
                (
                    source_id,
                    str(
                        ingestion[
                            "external_record_id"
                        ]
                    ),
                    str(
                        ingestion[
                            "payload_hash"
                        ]
                    )
                )
            ).fetchone()

            if existing is not None:
                return {
                    "ok": True,
                    "idempotent": True,
                    "ingestion_id":
                        existing[
                            "ingestion_id"
                        ],
                    "db_id":
                        int(
                            existing["id"]
                        )
                }

            _inserted_id = execute_insert_returning_id(
                conn,
                """
                INSERT INTO raw_ingestion_records (
                    ingestion_id,
                    connector_id,
                    source_id,
                    external_record_id,
                    source_reference,
                    payload_json,
                    payload_hash,
                    hash_algorithm,
                    verification_status,
                    retrieved_at,
                    ingested_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(
                        ingestion[
                            "ingestion_id"
                        ]
                    ),
                    str(
                        ingestion[
                            "connector_id"
                        ]
                    ),
                    source_id,
                    str(
                        ingestion[
                            "external_record_id"
                        ]
                    ),
                    str(
                        ingestion.get(
                            "source_reference",
                            ""
                        )
                    ),
                    payload_json,
                    str(
                        ingestion[
                            "payload_hash"
                        ]
                    ),
                    str(
                        ingestion.get(
                            "hash_algorithm",
                            "SHA-256"
                        )
                    ),
                    "PROVIDED",
                    str(
                        ingestion[
                            "retrieved_at"
                        ]
                    ),
                    str(
                        ingestion[
                            "ingested_at"
                        ]
                    )
                ),
                identity_column="id",
            )

            conn.commit()

            return {
                "ok": True,
                "idempotent": False,
                "ingestion_id":
                    str(
                        ingestion[
                            "ingestion_id"
                        ]
                    ),
                "db_id":
                    _inserted_id
            }


    def get_raw_ingestion_record(
        self,
        ingestion_id
    ):

        with self._connect() as conn:

            row = conn.execute(
                """
                SELECT *
                FROM raw_ingestion_records
                WHERE ingestion_id = ?
                LIMIT 1
                """,
                (
                    str(ingestion_id),
                )
            ).fetchone()

        if row is None:
            return None

        item = dict(row)

        try:
            item["payload"] = json.loads(
                item.pop(
                    "payload_json"
                )
            )
        except Exception:
            item["payload"] = {}
            item.pop(
                "payload_json",
                None
            )

        return item


    def list_raw_ingestion_records(
        self,
        source_id=None,
        limit=100
    ):

        limit = max(
            1,
            min(
                int(limit),
                1000
            )
        )

        with self._connect() as conn:

            if source_id:

                rows = conn.execute(
                    """
                    SELECT *
                    FROM raw_ingestion_records
                    WHERE source_id = ?
                    ORDER BY id DESC
                    LIMIT ?
                    """,
                    (
                        str(source_id),
                        limit
                    )
                ).fetchall()

            else:

                rows = conn.execute(
                    """
                    SELECT *
                    FROM raw_ingestion_records
                    ORDER BY id DESC
                    LIMIT ?
                    """,
                    (
                        limit,
                    )
                ).fetchall()

        result = []

        for row in rows:

            item = dict(row)

            try:
                item[
                    "payload"
                ] = json.loads(
                    item.pop(
                        "payload_json"
                    )
                )
            except Exception:
                item["payload"] = {}
                item.pop(
                    "payload_json",
                    None
                )

            result.append(item)

        return result


    # =====================================================
    # Phase 1-L-4 Fact Provenance Persistence
    # =====================================================

    def bind_raw_ingestion_to_fact(
        self,
        ingestion_id,
        fact_id,
        fact_version,
        verification_status,
        verified_by="",
        verification_note=""
    ):
        ingestion_id = str(
            ingestion_id
        ).strip()

        fact_id = str(
            fact_id
        ).strip()

        fact_version = int(
            fact_version
        )

        verification_status = str(
            verification_status
        ).strip().upper()

        allowed_statuses = {
            "PROVIDED",
            "UNVERIFIED",
            "VERIFIED",
            "REJECTED"
        }

        if (
            verification_status
            not in allowed_statuses
        ):
            raise ValueError(
                "INVALID_PROVENANCE_VERIFICATION_STATUS"
            )

        with self._connect() as conn:

            raw = conn.execute(
                """
                SELECT *
                FROM raw_ingestion_records
                WHERE ingestion_id = ?
                LIMIT 1
                """,
                (
                    ingestion_id,
                )
            ).fetchone()

            if raw is None:
                raise ValueError(
                    "PROVENANCE_RAW_NOT_FOUND"
                )

            fact = conn.execute(
                """
                SELECT *
                FROM fact_versions
                WHERE fact_id = ?
                  AND fact_version = ?
                LIMIT 1
                """,
                (
                    fact_id,
                    fact_version
                )
            ).fetchone()

            if fact is None:
                raise ValueError(
                    "PROVENANCE_FACT_NOT_FOUND"
                )

            # VERIFIED binding은 Fact 자체도 VERIFIED여야 한다.
            if (
                verification_status
                == "VERIFIED"
                and str(
                    fact[
                        "verification_status"
                    ]
                ).upper()
                != "VERIFIED"
            ):
                raise ValueError(
                    "PROVENANCE_FACT_NOT_VERIFIED"
                )

            # Raw source와 Fact source_ref가 연결 가능한지 검사
            source_id = str(
                raw["source_id"]
            )

            fact_source_ref = str(
                fact["source_ref"] or ""
            )

            if (
                fact_source_ref
                and fact_source_ref
                not in {
                    source_id,
                    ingestion_id
                }
            ):
                raise ValueError(
                    "PROVENANCE_SOURCE_MISMATCH"
                )

            existing = conn.execute(
                """
                SELECT *
                FROM fact_provenance_bindings
                WHERE ingestion_id = ?
                  AND fact_id = ?
                  AND fact_version = ?
                LIMIT 1
                """,
                (
                    ingestion_id,
                    fact_id,
                    fact_version
                )
            ).fetchone()

            if existing is not None:

                same = (
                    str(
                        existing[
                            "verification_status"
                        ]
                    )
                    == verification_status

                    and str(
                        existing[
                            "verified_by"
                        ]
                    )
                    == str(
                        verified_by
                    )

                    and str(
                        existing[
                            "verification_note"
                        ]
                    )
                    == str(
                        verification_note
                    )
                )

                if same:
                    return {
                        "ok": True,
                        "idempotent": True,
                        "db_id": int(
                            existing["id"]
                        )
                    }

                raise ValueError(
                    "PROVENANCE_BINDING_CONFLICT"
                )

            _inserted_id = execute_insert_returning_id(
                conn,
                """
                INSERT INTO fact_provenance_bindings (
                    ingestion_id,
                    fact_id,
                    fact_version,
                    source_id,
                    payload_hash,
                    fact_hash,
                    verification_status,
                    verified_by,
                    verification_note,
                    bound_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    ingestion_id,
                    fact_id,
                    fact_version,
                    source_id,
                    str(
                        raw[
                            "payload_hash"
                        ]
                    ),
                    str(
                        fact[
                            "fact_hash"
                        ]
                    ),
                    verification_status,
                    str(
                        verified_by
                    ),
                    str(
                        verification_note
                    ),
                    self._now()
                ),
                identity_column="id",
            )

            conn.commit()

            return {
                "ok": True,
                "idempotent": False,
                "db_id":
                    _inserted_id
            }


    def list_fact_provenance(
        self,
        fact_id,
        fact_version=None
    ):

        with self._connect() as conn:

            if fact_version is None:

                rows = conn.execute(
                    """
                    SELECT *
                    FROM fact_provenance_bindings
                    WHERE fact_id = ?
                    ORDER BY id ASC
                    """,
                    (
                        str(
                            fact_id
                        ),
                    )
                ).fetchall()

            else:

                rows = conn.execute(
                    """
                    SELECT *
                    FROM fact_provenance_bindings
                    WHERE fact_id = ?
                      AND fact_version = ?
                    ORDER BY id ASC
                    """,
                    (
                        str(
                            fact_id
                        ),
                        int(
                            fact_version
                        )
                    )
                ).fetchall()

        return [
            dict(row)
            for row in rows
        ]


    def list_ingestion_provenance(
        self,
        ingestion_id
    ):

        with self._connect() as conn:

            rows = conn.execute(
                """
                SELECT *
                FROM fact_provenance_bindings
                WHERE ingestion_id = ?
                ORDER BY id ASC
                """,
                (
                    str(
                        ingestion_id
                    ),
                )
            ).fetchall()

        return [
            dict(row)
            for row in rows
        ]


    # =====================================================
    # Phase 1-L-6 Atomic Batch Persistence
    # =====================================================

    def add_raw_ingestion_batch_atomic(
        self,
        batch
    ):
        required = [
            "batch_id",
            "connector_id",
            "source_id",
            "batch_hash",
            "record_count",
            "raw_objects",
            "created_at"
        ]

        for field in required:
            if field not in batch:
                raise ValueError(
                    f"INGESTION_BATCH_FIELD_REQUIRED:{field}"
                )

        source_id = str(
            batch["source_id"]
        )

        connector_id = str(
            batch["connector_id"]
        )

        raw_objects = list(
            batch["raw_objects"]
        )

        if (
            int(
                batch["record_count"]
            )
            != len(raw_objects)
        ):
            raise ValueError(
                "INGESTION_BATCH_RECORD_COUNT_MISMATCH"
            )

        with self._connect() as conn:

            # Transaction lock를 먼저 획득해
            # concurrent duplicate ingestion도 직렬화한다.
            begin_write_transaction(conn)

            try:

                source = conn.execute(
                    """
                    SELECT *
                    FROM data_sources
                    WHERE source_id = ?
                    LIMIT 1
                    """,
                    (
                        source_id,
                    )
                ).fetchone()

                if source is None:
                    raise ValueError(
                        "INGESTION_BATCH_SOURCE_NOT_FOUND"
                    )

                if not bool(
                    source["enabled"]
                ):
                    raise ValueError(
                        "INGESTION_BATCH_SOURCE_DISABLED"
                    )

                existing_batch = conn.execute(
                    """
                    SELECT *
                    FROM ingestion_batches
                    WHERE connector_id = ?
                      AND source_id = ?
                      AND batch_hash = ?
                    LIMIT 1
                    """,
                    (
                        connector_id,
                        source_id,
                        str(
                            batch[
                                "batch_hash"
                            ]
                        )
                    )
                ).fetchone()

                if existing_batch is not None:

                    conn.rollback()

                    return {
                        "ok": True,
                        "idempotent": True,
                        "batch_id":
                            existing_batch[
                                "batch_id"
                            ],
                        "record_count":
                            int(
                                existing_batch[
                                    "record_count"
                                ]
                            ),
                        "inserted_count":
                            0,
                        "idempotent_count":
                            int(
                                existing_batch[
                                    "record_count"
                                ]
                            )
                    }

                # -----------------------------------------
                # PREVALIDATION
                # 모든 Record를 먼저 검사한다.
                # 하나라도 실패하면 INSERT 시작 전 rollback.
                # -----------------------------------------

                prepared = []

                seen_keys = set()

                for index, raw in enumerate(
                    raw_objects
                ):

                    if not isinstance(
                        raw,
                        dict
                    ):
                        raise ValueError(
                            "INVALID_RAW_INGESTION_OBJECT"
                        )

                    raw_source_id = str(
                        raw.get(
                            "source_id",
                            ""
                        )
                    )

                    if raw_source_id != source_id:
                        raise ValueError(
                            "INGESTION_BATCH_SOURCE_MISMATCH"
                        )

                    if (
                        str(
                            raw.get(
                                "verification_status",
                                ""
                            )
                        )
                        != "PROVIDED"
                    ):
                        raise ValueError(
                            "INGESTION_BATCH_VERIFICATION_ESCALATION_BLOCKED"
                        )

                    external_record_id = str(
                        raw.get(
                            "external_record_id",
                            ""
                        )
                    ).strip()

                    payload_hash = str(
                        raw.get(
                            "payload_hash",
                            ""
                        )
                    ).strip()

                    ingestion_id = str(
                        raw.get(
                            "ingestion_id",
                            ""
                        )
                    ).strip()

                    if not external_record_id:
                        raise ValueError(
                            "EXTERNAL_RECORD_ID_REQUIRED"
                        )

                    if not payload_hash:
                        raise ValueError(
                            "RAW_PAYLOAD_HASH_REQUIRED"
                        )

                    if not ingestion_id:
                        raise ValueError(
                            "RAW_INGESTION_ID_REQUIRED"
                        )

                    if not isinstance(
                        raw.get("payload"),
                        dict
                    ):
                        raise ValueError(
                            "CONNECTOR_PAYLOAD_MUST_BE_OBJECT"
                        )

                    batch_key = (
                        source_id,
                        external_record_id,
                        payload_hash
                    )

                    if batch_key in seen_keys:
                        raise ValueError(
                            "INGESTION_BATCH_INTERNAL_DUPLICATE"
                        )

                    seen_keys.add(
                        batch_key
                    )

                    payload_json = json.dumps(
                        raw["payload"],
                        ensure_ascii=False,
                        sort_keys=True,
                        separators=(",", ":")
                    )

                    duplicate = conn.execute(
                        """
                        SELECT *
                        FROM raw_ingestion_records
                        WHERE source_id = ?
                          AND external_record_id = ?
                          AND payload_hash = ?
                        LIMIT 1
                        """,
                        (
                            source_id,
                            external_record_id,
                            payload_hash
                        )
                    ).fetchone()

                    prepared.append(
                        {
                            "index":
                                index,

                            "raw":
                                raw,

                            "payload_json":
                                payload_json,

                            "duplicate":
                                duplicate
                        }
                    )

                inserted_count = 0
                idempotent_count = 0
                results = []

                # -----------------------------------------
                # INSERT PHASE
                # 하나의 transaction 내부.
                # -----------------------------------------

                for item in prepared:

                    raw = item["raw"]

                    duplicate = item[
                        "duplicate"
                    ]

                    if duplicate is not None:

                        idempotent_count += 1

                        results.append(
                            {
                                "external_record_id":
                                    raw[
                                        "external_record_id"
                                    ],

                                "ingestion_id":
                                    duplicate[
                                        "ingestion_id"
                                    ],

                                "idempotent":
                                    True
                            }
                        )

                        continue

                    conn.execute(
                        """
                        INSERT INTO raw_ingestion_records (
                            ingestion_id,
                            connector_id,
                            source_id,
                            external_record_id,
                            source_reference,
                            payload_json,
                            payload_hash,
                            hash_algorithm,
                            verification_status,
                            retrieved_at,
                            ingested_at
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            str(
                                raw[
                                    "ingestion_id"
                                ]
                            ),
                            str(
                                raw[
                                    "connector_id"
                                ]
                            ),
                            source_id,
                            str(
                                raw[
                                    "external_record_id"
                                ]
                            ),
                            str(
                                raw.get(
                                    "source_reference",
                                    ""
                                )
                            ),
                            item[
                                "payload_json"
                            ],
                            str(
                                raw[
                                    "payload_hash"
                                ]
                            ),
                            str(
                                raw.get(
                                    "hash_algorithm",
                                    "SHA-256"
                                )
                            ),
                            "PROVIDED",
                            str(
                                raw[
                                    "retrieved_at"
                                ]
                            ),
                            str(
                                raw[
                                    "ingested_at"
                                ]
                            )
                        )
                    )

                    inserted_count += 1

                    results.append(
                        {
                            "external_record_id":
                                raw[
                                    "external_record_id"
                                ],

                            "ingestion_id":
                                raw[
                                    "ingestion_id"
                                ],

                            "idempotent":
                                False
                        }
                    )

                committed_at = self._now()

                conn.execute(
                    """
                    INSERT INTO ingestion_batches (
                        batch_id,
                        connector_id,
                        source_id,
                        batch_hash,
                        hash_algorithm,
                        record_count,
                        inserted_count,
                        idempotent_count,
                        status,
                        created_at,
                        committed_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        str(
                            batch[
                                "batch_id"
                            ]
                        ),
                        connector_id,
                        source_id,
                        str(
                            batch[
                                "batch_hash"
                            ]
                        ),
                        str(
                            batch.get(
                                "hash_algorithm",
                                "SHA-256"
                            )
                        ),
                        len(
                            raw_objects
                        ),
                        inserted_count,
                        idempotent_count,
                        "COMMITTED",
                        str(
                            batch[
                                "created_at"
                            ]
                        ),
                        committed_at
                    )
                )

                conn.commit()

                return {
                    "ok": True,
                    "idempotent": False,
                    "batch_id":
                        str(
                            batch[
                                "batch_id"
                            ]
                        ),
                    "record_count":
                        len(
                            raw_objects
                        ),
                    "inserted_count":
                        inserted_count,
                    "idempotent_count":
                        idempotent_count,
                    "records":
                        results
                }

            except Exception:

                conn.rollback()
                raise


    def get_ingestion_batch(
        self,
        batch_id
    ):

        with self._connect() as conn:

            row = conn.execute(
                """
                SELECT *
                FROM ingestion_batches
                WHERE batch_id = ?
                LIMIT 1
                """,
                (
                    str(batch_id),
                )
            ).fetchone()

        return (
            dict(row)
            if row is not None
            else None
        )


    def list_ingestion_batches(
        self,
        source_id=None,
        limit=100
    ):

        limit = max(
            1,
            min(
                int(limit),
                1000
            )
        )

        with self._connect() as conn:

            if source_id:

                rows = conn.execute(
                    """
                    SELECT *
                    FROM ingestion_batches
                    WHERE source_id = ?
                    ORDER BY id DESC
                    LIMIT ?
                    """,
                    (
                        str(source_id),
                        limit
                    )
                ).fetchall()

            else:

                rows = conn.execute(
                    """
                    SELECT *
                    FROM ingestion_batches
                    ORDER BY id DESC
                    LIMIT ?
                    """,
                    (
                        limit,
                    )
                ).fetchall()

        return [
            dict(row)
            for row in rows
        ]


    # =====================================================
    # Phase 1-O-7
    # Connector Persistent Failure History
    # =====================================================

    def add_connector_failure_event(
        self,
        event
    ):
        occurred_at = str(
            event.get(
                "occurred_at",
                self._now()
            )
        )

        with self._connect() as conn:

            _inserted_id = execute_insert_returning_id(
                conn,
                """
                INSERT INTO connector_failure_events (
                    event_id,
                    connector_id,
                    source_id,
                    failure_code,
                    failure_message,
                    failure_category,
                    failure_stage,
                    occurred_at,
                    recovered,
                    recovered_at,
                    recovery_note
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, NULL, '')
                """,
                (
                    str(
                        event["event_id"]
                    ),
                    str(
                        event["connector_id"]
                    ),
                    str(
                        event["source_id"]
                    ),
                    str(
                        event.get(
                            "failure_code",
                            "CONNECTOR_EXECUTION_FAILED"
                        )
                    ),
                    str(
                        event.get(
                            "failure_message",
                            ""
                        )
                    ),
                    str(
                        event.get(
                            "failure_category",
                            ""
                        )
                    ),
                    str(
                        event.get(
                            "failure_stage",
                            ""
                        )
                    ),
                    occurred_at
                ),
                identity_column="id",
            )

            conn.commit()

            return _inserted_id


    def recover_connector_failure_events(
        self,
        connector_id,
        source_id="",
        recovery_note=""
    ):
        recovered_at = self._now()

        with self._connect() as conn:

            if source_id:

                cursor = conn.execute(
                    """
                    UPDATE connector_failure_events
                    SET
                        recovered = 1,
                        recovered_at = ?,
                        recovery_note = ?
                    WHERE connector_id = ?
                      AND source_id = ?
                      AND recovered = 0
                    """,
                    (
                        recovered_at,
                        str(
                            recovery_note or ""
                        ),
                        str(
                            connector_id
                        ),
                        str(
                            source_id
                        )
                    )
                )

            else:

                cursor = conn.execute(
                    """
                    UPDATE connector_failure_events
                    SET
                        recovered = 1,
                        recovered_at = ?,
                        recovery_note = ?
                    WHERE connector_id = ?
                      AND recovered = 0
                    """,
                    (
                        recovered_at,
                        str(
                            recovery_note or ""
                        ),
                        str(
                            connector_id
                        )
                    )
                )

            conn.commit()

            return cursor.rowcount


    def list_connector_failure_events(
        self,
        connector_id="",
        source_id="",
        recovered=None,
        limit=100
    ):
        limit = max(
            1,
            min(
                int(limit),
                1000
            )
        )

        clauses = []
        params = []

        if connector_id:
            clauses.append(
                "connector_id = ?"
            )
            params.append(
                str(
                    connector_id
                )
            )

        if source_id:
            clauses.append(
                "source_id = ?"
            )
            params.append(
                str(
                    source_id
                )
            )

        if recovered is not None:
            clauses.append(
                "recovered = ?"
            )
            params.append(
                1
                if bool(
                    recovered
                )
                else 0
            )

        where_sql = ""

        if clauses:
            where_sql = (
                " WHERE "
                + " AND ".join(
                    clauses
                )
            )

        sql = (
            """
            SELECT *
            FROM connector_failure_events
            """
            + where_sql
            +
            """
            ORDER BY id DESC
            LIMIT ?
            """
        )

        params.append(
            limit
        )

        with self._connect() as conn:

            rows = conn.execute(
                sql,
                tuple(
                    params
                )
            ).fetchall()

        result = []

        for row in rows:

            item = dict(
                row
            )

            item[
                "recovered"
            ] = bool(
                item[
                    "recovered"
                ]
            )

            result.append(
                item
            )

        return result


    # =====================================================
    # Phase 1-O-9
    # Persistent Runtime Corruption Guard
    # =====================================================

    def validate_runtime_state_integrity(self):
        """
        Validate raw runtime_state JSON without using get_state().

        This is intentionally separate from get_state(), because
        get_state() safely returns a default when JSON decoding fails.
        Restart safety must be able to distinguish:
        - missing state
        - corrupt persisted state
        """

        issues = []
        checked_count = 0

        with self._connect() as conn:

            rows = conn.execute(
                """
                SELECT
                    state_key,
                    state_value_json
                FROM runtime_state
                ORDER BY state_key
                """
            ).fetchall()

        for row in rows:

            checked_count += 1

            key = str(
                row["state_key"]
                or ""
            ).strip()

            raw_value = row[
                "state_value_json"
            ]

            if not key:
                issues.append(
                    "RUNTIME_STATE_EMPTY_KEY"
                )
                continue

            if raw_value is None:
                issues.append(
                    "RUNTIME_STATE_NULL_JSON:"
                    + key
                )
                continue

            try:
                json.loads(
                    raw_value
                )

            except Exception:
                issues.append(
                    "RUNTIME_STATE_CORRUPT_JSON:"
                    + key
                )

        return {
            "ok":
                len(issues) == 0,

            "checked_count":
                checked_count,

            "issues":
                issues,
        }


    def validate_connector_failure_history_integrity(
        self
    ):
        """
        Validate durable connector failure-history invariants.
        """

        issues = []

        with self._connect() as conn:

            rows = conn.execute(
                """
                SELECT
                    event_id,
                    connector_id,
                    source_id,
                    failure_code,
                    recovered,
                    recovered_at
                FROM connector_failure_events
                """
            ).fetchall()

        for row in rows:

            event_id = str(
                row["event_id"]
                or ""
            ).strip()

            connector_id = str(
                row["connector_id"]
                or ""
            ).strip()

            source_id = str(
                row["source_id"]
                or ""
            ).strip()

            failure_code = str(
                row["failure_code"]
                or ""
            ).strip()

            recovered = row[
                "recovered"
            ]

            if not event_id:
                issues.append(
                    "CONNECTOR_FAILURE_EVENT_ID_MISSING"
                )

            if not connector_id:
                issues.append(
                    "CONNECTOR_FAILURE_CONNECTOR_ID_MISSING:"
                    + event_id
                )

            if not source_id:
                issues.append(
                    "CONNECTOR_FAILURE_SOURCE_ID_MISSING:"
                    + event_id
                )

            if not failure_code:
                issues.append(
                    "CONNECTOR_FAILURE_CODE_MISSING:"
                    + event_id
                )

            if recovered not in (
                0,
                1
            ):
                issues.append(
                    "CONNECTOR_FAILURE_RECOVERY_FLAG_INVALID:"
                    + event_id
                )

            if (
                recovered == 1
                and
                not row["recovered_at"]
            ):
                issues.append(
                    "CONNECTOR_FAILURE_RECOVERY_TIME_MISSING:"
                    + event_id
                )

        return {
            "ok":
                len(issues) == 0,

            "checked_count":
                len(rows),

            "issues":
                issues,
        }


    # =====================================================
    # Phase 1-P-3
    # Cross-Process Runtime Lease Lock
    # =====================================================

    def acquire_runtime_lock(
        self,
        lock_name,
        owner_id,
        ttl_seconds=300,
    ):
        import time

        lock_name = str(
            lock_name or ""
        ).strip()

        owner_id = str(
            owner_id or ""
        ).strip()

        if not lock_name:
            raise ValueError(
                "RUNTIME_LOCK_NAME_REQUIRED"
            )

        if not owner_id:
            raise ValueError(
                "RUNTIME_LOCK_OWNER_REQUIRED"
            )

        ttl_seconds = float(
            ttl_seconds
        )

        if ttl_seconds <= 0:
            raise ValueError(
                "RUNTIME_LOCK_TTL_INVALID"
            )

        now = time.time()
        expires_at = (
            now + ttl_seconds
        )

        with self._connect() as conn:

            begin_write_transaction(conn)

            row = conn.execute(
                """
                SELECT
                    owner_id,
                    expires_at
                FROM runtime_locks
                WHERE lock_name = ?
                """,
                (
                    lock_name,
                )
            ).fetchone()

            if row:

                current_owner = str(
                    row["owner_id"]
                )

                current_expires = float(
                    row["expires_at"]
                )

                # Existing valid lease owned by another process.
                if (
                    current_expires > now
                    and
                    current_owner != owner_id
                ):
                    conn.rollback()

                    return {
                        "ok": False,
                        "acquired": False,
                        "lock_name":
                            lock_name,
                        "owner_id":
                            current_owner,
                        "expires_at":
                            current_expires,
                        "reason":
                            "RUNTIME_LOCK_HELD",
                    }

            conn.execute(
                """
                INSERT INTO runtime_locks (
                    lock_name,
                    owner_id,
                    acquired_at,
                    heartbeat_at,
                    expires_at
                )
                VALUES (?, ?, ?, ?, ?)

                ON CONFLICT(lock_name)
                DO UPDATE SET
                    owner_id =
                        excluded.owner_id,
                    acquired_at =
                        excluded.acquired_at,
                    heartbeat_at =
                        excluded.heartbeat_at,
                    expires_at =
                        excluded.expires_at
                """,
                (
                    lock_name,
                    owner_id,
                    now,
                    now,
                    expires_at,
                )
            )

            conn.commit()

        return {
            "ok": True,
            "acquired": True,
            "lock_name":
                lock_name,
            "owner_id":
                owner_id,
            "expires_at":
                expires_at,
        }


    def renew_runtime_lock(
        self,
        lock_name,
        owner_id,
        ttl_seconds=300,
    ):
        import time

        now = time.time()

        expires_at = (
            now
            + float(
                ttl_seconds
            )
        )

        with self._connect() as conn:

            cursor = conn.execute(
                """
                UPDATE runtime_locks
                SET
                    heartbeat_at = ?,
                    expires_at = ?
                WHERE
                    lock_name = ?
                    AND owner_id = ?
                    AND expires_at > ?
                """,
                (
                    now,
                    expires_at,
                    str(lock_name),
                    str(owner_id),
                    now,
                )
            )

            conn.commit()

            renewed = (
                cursor.rowcount == 1
            )

        return {
            "ok":
                renewed,
            "renewed":
                renewed,
            "expires_at":
                expires_at
                if renewed
                else None,
        }


    def release_runtime_lock(
        self,
        lock_name,
        owner_id,
    ):

        with self._connect() as conn:

            cursor = conn.execute(
                """
                DELETE FROM runtime_locks
                WHERE
                    lock_name = ?
                    AND owner_id = ?
                """,
                (
                    str(lock_name),
                    str(owner_id),
                )
            )

            conn.commit()

        released = (
            cursor.rowcount == 1
        )

        return {
            "ok": True,
            "released":
                released,
        }


    def get_runtime_lock(
        self,
        lock_name,
    ):

        with self._connect() as conn:

            row = conn.execute(
                """
                SELECT
                    lock_name,
                    owner_id,
                    acquired_at,
                    heartbeat_at,
                    expires_at
                FROM runtime_locks
                WHERE lock_name = ?
                """,
                (
                    str(lock_name),
                )
            ).fetchone()

        if not row:
            return None

        return dict(
            row
        )


    # =====================================================
    # Phase 1-P-7
    # Persistent Orchestrator Run History
    # =====================================================

    def start_orchestrator_run(
        self,
        run_id,
        trigger_type,
        owner_id="",
    ):
        run_id = str(
            run_id or ""
        ).strip()

        if not run_id:
            raise ValueError(
                "ORCHESTRATOR_RUN_ID_REQUIRED"
            )

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO orchestrator_run_history (
                    run_id,
                    trigger_type,
                    owner_id,
                    status,
                    started_at,
                    results_json
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    str(trigger_type or "MANUAL"),
                    str(owner_id or ""),
                    "RUNNING",
                    self._now(),
                    "{}",
                )
            )

            conn.commit()

        return run_id


    def finish_orchestrator_run(
        self,
        run_id,
        status,
        source_count=0,
        successful_sources=0,
        failed_sources=0,
        skipped_sources=0,
        auto_verified=False,
        results=None,
        error="",
    ):
        payload = (
            results
            if isinstance(
                results,
                dict
            )
            else {}
        )

        with self._connect() as conn:
            cursor = conn.execute(
                """
                UPDATE orchestrator_run_history
                SET
                    status = ?,
                    finished_at = ?,
                    source_count = ?,
                    successful_sources = ?,
                    failed_sources = ?,
                    skipped_sources = ?,
                    auto_verified = ?,
                    results_json = ?,
                    error = ?
                WHERE run_id = ?
                """,
                (
                    str(status),
                    self._now(),
                    int(source_count),
                    int(successful_sources),
                    int(failed_sources),
                    int(skipped_sources),
                    1 if auto_verified else 0,
                    json.dumps(
                        payload,
                        ensure_ascii=False,
                        default=str,
                    ),
                    str(error or ""),
                    str(run_id),
                )
            )

            conn.commit()

        return (
            cursor.rowcount == 1
        )


    def list_orchestrator_runs(
        self,
        limit=100,
        status="",
    ):
        limit = max(
            1,
            min(
                int(limit),
                1000,
            )
        )

        params = []
        where = ""

        if str(status or "").strip():
            where = "WHERE status = ?"
            params.append(
                str(status).strip()
            )

        params.append(
            limit
        )

        with self._connect() as conn:
            rows = conn.execute(
                f"""
                SELECT *
                FROM orchestrator_run_history
                {where}
                ORDER BY id DESC
                LIMIT ?
                """,
                tuple(params)
            ).fetchall()

        result = []

        for row in rows:
            item = dict(
                row
            )

            try:
                item[
                    "results"
                ] = json.loads(
                    item.get(
                        "results_json",
                        "{}"
                    )
                )
            except Exception:
                item[
                    "results"
                ] = {}

            item[
                "auto_verified"
            ] = bool(
                item.get(
                    "auto_verified"
                )
            )

            result.append(
                item
            )

        return result


    def get_state(self, key, default=None):

        with self._connect() as conn:

            row = conn.execute(
                """
                SELECT state_value_json
                FROM runtime_state
                WHERE state_key = ?
                """,
                (str(key),)
            ).fetchone()

        if not row:
            return default

        try:
            return json.loads(
                row["state_value_json"]
            )
        except Exception:
            return default

    # =====================================================
    # Maintenance
    # =====================================================

    def clear_memory_domain(self):
        """
        Shared Memory와 Approval History만 초기화한다.
        runtime_state는 유지한다.
        """

        with self._connect() as conn:

            conn.execute(
                "DELETE FROM shared_memory_logs"
            )

            conn.execute(
                "DELETE FROM approval_events"
            )

            conn.commit()

        return True

    def clear_memory_logs(self):
        with self._connect() as conn:
            conn.execute(
                "DELETE FROM shared_memory_logs"
            )
            conn.commit()

        return True

    def clear_approval_events(self):
        with self._connect() as conn:
            conn.execute(
                "DELETE FROM approval_events"
            )
            conn.commit()

        return True


    def clear_all(self):

        with self._connect() as conn:

            conn.execute(
                "DELETE FROM shared_memory_logs"
            )

            conn.execute(
                "DELETE FROM approval_events"
            )

            conn.execute(
                "DELETE FROM runtime_state"
            )

            conn.commit()

        return True


memory_store = MemoryStore()


if __name__ == "__main__":
    print("DB_PATH =", DB_PATH)
    print("MEMORY_STORE_READY")
