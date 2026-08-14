import os

from dotenv import load_dotenv

load_dotenv(".env")


# -------------------------------------------------
# Production E2E test policy
# -------------------------------------------------

os.environ[
    "PRODUCTION_GOOGLE_SHEETS_ENABLED"
] = "true"

os.environ[
    "PRODUCTION_REST_API_ENABLED"
] = "false"

os.environ[
    "SOURCE_MINIMUM_INTERVAL_SECONDS"
] = "0"


RESULTS = {}


def record(name, passed):
    passed = bool(passed)

    RESULTS[name] = passed

    print(
        f"{name} =",
        passed
    )


# =====================================================
# 1. Production scheduling policy
# =====================================================

from connectors.production_scheduling_policy import (
    validate_production_schedule_policy,
)

schedule = (
    validate_production_schedule_policy()
)

policy = schedule.get(
    "policy",
    {}
)

record(
    "R9_SCHEDULING_POLICY_PASS",
    (
        schedule.get("ok") is True
        and
        policy.get(
            "google_sheets_enabled"
        ) is True
        and
        policy.get(
            "rest_api_enabled"
        ) is False
    )
)


# =====================================================
# 2. Google access policy
# =====================================================

from connectors.google_sheets_connector import (
    get_google_sheets_config,
    build_google_sheet_connector_result,
)

from connectors.source_access_policy import (
    validate_google_sheets_access,
)

google_config = (
    get_google_sheets_config()
)

access = (
    validate_google_sheets_access(
        google_config
    )
)

record(
    "R9_GOOGLE_ACCESS_PASS",
    (
        access.get("ok") is True
        and
        access.get(
            "access_mode"
        ) == "READ_ONLY"
    )
)


# =====================================================
# 3. Real Google fetch
# =====================================================

connector_result = (
    build_google_sheet_connector_result(
        connector_id=
            "CONNECTOR_GOOGLE_SHEETS",
        source_id=
            "SOURCE_GOOGLE_SHEETS",
        config=
            google_config,
    )
)

records = (
    connector_result.get(
        "records",
        []
    )
)

record(
    "R9_REAL_GOOGLE_FETCH_PASS",
    len(records) > 0
)


# =====================================================
# 4. Production schema validation
# =====================================================

from connectors.production_data_validation import (
    validate_production_listing_batch,
)

validation = (
    validate_production_listing_batch(
        records
    )
)

record(
    "R9_DATA_VALIDATION_PASS",
    (
        validation.get("ok") is True
        and
        validation.get(
            "record_count"
        ) > 0
        and
        validation.get(
            "invalid_count"
        ) == 0
    )
)


# =====================================================
# 5. No automatic VERIFIED
# =====================================================

record(
    "R9_NO_AUTO_VERIFY_PASS",
    (
        connector_result.get(
            "auto_verified",
            False
        )
        is False
        and
        all(
            row.get(
                "verification_status"
            )
            == "PROVIDED"
            for row in records
        )
    )
)


# =====================================================
# 6. Runtime guard reset
# =====================================================

from connectors.source_runtime_guard import (
    reset_source_runtime_state,
    get_source_runtime_state,
)

SOURCE_ID = (
    "SOURCE_GOOGLE_SHEETS"
)

reset_source_runtime_state(
    SOURCE_ID
)


# =====================================================
# 7. Production scheduler one-shot
# =====================================================

from connectors.multi_source_scheduler import (
    run_multi_source_scheduled_once,
)

run_result = (
    run_multi_source_scheduled_once()
)

run_results = (
    run_result.get(
        "results",
        {}
    )
)

record(
    "R9_PRODUCTION_INGESTION_PASS",
    (
        run_result.get(
            "failed_sources"
        ) == 0
        and
        "google_sheets"
        in run_results
        and
        "rest_api"
        not in run_results
        and
        run_results[
            "google_sheets"
        ].get(
            "ok"
        ) is True
    )
)


# =====================================================
# 8. Persistent run history
# =====================================================

from memory_store import memory_store

run_id = (
    run_result.get(
        "run_id"
    )
)

history = (
    memory_store
    .list_orchestrator_runs(
        limit=100
    )
)

stored_run = next(
    (
        row
        for row in history
        if row.get(
            "run_id"
        ) == run_id
    ),
    None,
)

record(
    "R9_RUN_HISTORY_PASS",
    (
        bool(run_id)
        and
        stored_run is not None
        and
        stored_run.get(
            "status"
        ) == "SUCCESS"
        and
        stored_run.get(
            "failed_sources"
        ) == 0
    )
)


# =====================================================
# 9. Raw ingestion + provenance
# =====================================================

with memory_store._connect() as conn:

    raw_count = conn.execute(
        """
        SELECT COUNT(*)
        FROM raw_ingestion_records
        WHERE source_id = ?
        """,
        (
            SOURCE_ID,
        ),
    ).fetchone()[0]

    provenance_count = conn.execute(
        """
        SELECT COUNT(*)
        FROM fact_provenance_bindings
        WHERE source_id = ?
        """,
        (
            SOURCE_ID,
        ),
    ).fetchone()[0]


record(
    "R9_RAW_INGESTION_PASS",
    raw_count > 0
)

record(
    "R9_PROVENANCE_PASS",
    provenance_count > 0
)


# =====================================================
# 10. Source registry
# =====================================================

with memory_store._connect() as conn:

    source = conn.execute(
        """
        SELECT *
        FROM data_sources
        WHERE source_id = ?
        """,
        (
            SOURCE_ID,
        ),
    ).fetchone()


source = (
    dict(source)
    if source
    else {}
)

record(
    "R9_SOURCE_REGISTRY_PASS",
    (
        source.get(
            "enabled"
        ) == 1
        and
        source.get(
            "trust_level"
        ) == "PROVIDED"
        and
        source.get(
            "verification_required"
        ) == 1
    )
)


# =====================================================
# 11. Runtime circuit state
# =====================================================

guard = (
    get_source_runtime_state(
        SOURCE_ID
    )
)

record(
    "R9_RUNTIME_GUARD_PASS",
    (
        guard.get(
            "circuit_state"
        ) == "CLOSED"
        and
        guard.get(
            "consecutive_failures"
        ) == 0
    )
)


# =====================================================
# 12. Persistent connector failures
# =====================================================

failure_rows = (
    memory_store
    .list_connector_failure_events(
        limit=1000
    )
)

unrecovered_google = [
    row
    for row in failure_rows
    if (
        row.get(
            "source_id"
        ) == SOURCE_ID
        and
        not row.get(
            "recovered"
        )
    )
]

record(
    "R9_NO_UNRECOVERED_FAILURE_PASS",
    len(
        unrecovered_google
    ) == 0
)


# =====================================================
# 13. Production monitoring
# =====================================================

from connectors.production_monitoring import (
    build_production_connector_monitoring,
)

monitoring = (
    build_production_connector_monitoring()
)

record(
    "R9_PRODUCTION_MONITORING_PASS",
    (
        monitoring.get(
            "ok"
        ) is True
        and
        SOURCE_ID
        in monitoring.get(
            "production_sources",
            {}
        )
        and
        monitoring.get(
            "unrecovered_failures"
        ) == 0
    )
)


# =====================================================
# Final
# =====================================================

print()
print(
    "R9_RAW_COUNT =",
    raw_count
)

print(
    "R9_PROVENANCE_COUNT =",
    provenance_count
)

print(
    "R9_RUN_ID =",
    run_id
)

print(
    "R9_MONITOR_STATUS =",
    monitoring.get(
        "status"
    )
)

print()

final_pass = all(
    RESULTS.values()
)

print(
    "PHASE1R9_PRODUCTION_DATA_E2E_PASS =",
    final_pass
)

if not final_pass:

    print(
        "FAILED_CHECKS =",
        [
            key
            for key, passed
            in RESULTS.items()
            if not passed
        ]
    )

    raise SystemExit(1)
