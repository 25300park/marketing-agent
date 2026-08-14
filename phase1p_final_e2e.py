import os

from dotenv import load_dotenv

load_dotenv(".env")

# Final test must not start a permanent background scheduler.
os.environ[
    "MULTI_SOURCE_SCHEDULER_ENABLED"
] = "false"

os.environ[
    "SOURCE_MINIMUM_INTERVAL_SECONDS"
] = "0"

from memory_store import memory_store

from connectors.source_runtime_guard import (
    reset_source_runtime_state,
    get_source_runtime_state,
)

from connectors.source_orchestrator import (
    run_multi_source_once,
)

from connectors.multi_source_scheduler import (
    run_multi_source_scheduled_once,
    get_multi_source_scheduler_state,
    RUNTIME_LOCK_NAME,
    LEADER_LOCK_NAME,
)

from connectors.runtime_lifecycle import (
    startup_runtime,
    shutdown_runtime,
    get_runtime_lifecycle_state,
)

from gemini_bridge import (
    validate_persistent_runtime_consistency,
    get_operational_mode,
)


# -------------------------------------------------
# 1. Persistent runtime integrity
# -------------------------------------------------

runtime_integrity = (
    memory_store
    .validate_runtime_state_integrity()
)

failure_integrity = (
    memory_store
    .validate_connector_failure_history_integrity()
)

consistency = (
    validate_persistent_runtime_consistency()
)

assert runtime_integrity["ok"] is True
assert failure_integrity["ok"] is True
assert consistency["ok"] is True

print(
    "PRODUCTION_PERSISTENCE_INTEGRITY_PASS =",
    True
)


# -------------------------------------------------
# 2. Production lifecycle startup
# -------------------------------------------------

startup = (
    startup_runtime()
)

assert startup["ok"] is True
assert get_operational_mode() == "NORMAL"

lifecycle = (
    get_runtime_lifecycle_state()
)

assert lifecycle.get(
    "status"
) == "RUNNING"

print(
    "PRODUCTION_STARTUP_PASS =",
    True
)


# -------------------------------------------------
# 3. Reset real source guards
# -------------------------------------------------

reset_source_runtime_state(
    "SOURCE_GOOGLE_SHEETS"
)

reset_source_runtime_state(
    "SOURCE_REST_API"
)


# -------------------------------------------------
# 4. Canonical multi-source production run
# -------------------------------------------------

from connectors.production_scheduling_policy import (
    get_production_schedule_policy,
)

production_policy = (
    get_production_schedule_policy()
)

run_google = production_policy.get(
    "google_sheets_enabled",
    False,
)

run_rest = production_policy.get(
    "rest_api_enabled",
    False,
)

expected_source_count = (
    int(bool(run_google))
    +
    int(bool(run_rest))
)

assert expected_source_count > 0

result = (
    run_multi_source_once(
        run_google=
            run_google,
        run_rest=
            run_rest,
        trigger_type=
            "PHASE1P_FINAL",
        owner_id=
            "PHASE1P_FINAL_TEST",
    )
)

assert result.get(
    "source_count"
) == expected_source_count

assert result.get(
    "failed_sources"
) == 0

assert result.get(
    "successful_sources"
) == expected_source_count

assert result.get(
    "auto_verified"
) is False

assert bool(
    result.get(
        "run_id"
    )
)

print(
    "PRODUCTION_MULTI_SOURCE_RUN_PASS =",
    True
)


# -------------------------------------------------
# 5. Run-history persistence
# -------------------------------------------------

run_id = result[
    "run_id"
]

runs = (
    memory_store
    .list_orchestrator_runs(
        limit=100
    )
)

stored = next(
    (
        row
        for row
        in runs
        if row.get(
            "run_id"
        ) == run_id
    ),
    None,
)

assert stored is not None

assert stored.get(
    "status"
) == "SUCCESS"

assert stored.get(
    "successful_sources"
) == expected_source_count

assert stored.get(
    "failed_sources"
) == 0

assert stored.get(
    "auto_verified"
) is False

print(
    "PRODUCTION_RUN_HISTORY_PASS =",
    True
)


# -------------------------------------------------
# 6. Source runtime guards healthy
# -------------------------------------------------

google_guard = (
    get_source_runtime_state(
        "SOURCE_GOOGLE_SHEETS"
    )
)

rest_guard = (
    get_source_runtime_state(
        "SOURCE_REST_API"
    )
)

assert google_guard.get(
    "circuit_state"
) == "CLOSED"

assert rest_guard.get(
    "circuit_state"
) == "CLOSED"

assert google_guard.get(
    "consecutive_failures"
) == 0

assert rest_guard.get(
    "consecutive_failures"
) == 0

print(
    "PRODUCTION_SOURCE_GUARD_PASS =",
    True
)


# -------------------------------------------------
# 7. Scheduler one-shot + cross-process lease cleanup
# -------------------------------------------------

reset_source_runtime_state(
    "SOURCE_GOOGLE_SHEETS"
)

reset_source_runtime_state(
    "SOURCE_REST_API"
)

scheduled = (
    run_multi_source_scheduled_once()
)

assert scheduled.get(
    "failed_sources"
) == 0

scheduler_state = (
    get_multi_source_scheduler_state()
)

ingestion_lock = (
    memory_store
    .get_runtime_lock(
        RUNTIME_LOCK_NAME
    )
)

assert ingestion_lock is None

print(
    "PRODUCTION_EXECUTION_LOCK_RELEASE_PASS =",
    True
)


# -------------------------------------------------
# 8. Scheduler policy remains OFF
# -------------------------------------------------

assert scheduler_state.get(
    "enabled"
) is False

assert scheduler_state.get(
    "thread_alive"
) is False

print(
    "PRODUCTION_SCHEDULER_POLICY_PASS =",
    True
)


# -------------------------------------------------
# 9. Graceful shutdown / leader cleanup
# -------------------------------------------------

shutdown = (
    shutdown_runtime()
)

assert shutdown.get(
    "ok"
) is True

final_lifecycle = (
    get_runtime_lifecycle_state()
)

leader_lock = (
    memory_store
    .get_runtime_lock(
        LEADER_LOCK_NAME
    )
)

assert final_lifecycle.get(
    "status"
) == "STOPPED"

assert leader_lock is None

assert (
    memory_store
    .get_runtime_lock(
        RUNTIME_LOCK_NAME
    )
    is None
)

print(
    "PRODUCTION_GRACEFUL_SHUTDOWN_PASS =",
    True
)


# -------------------------------------------------
# Final
# -------------------------------------------------

print()

print(
    "PHASE1P_FINAL_PRODUCTION_RUNTIME_E2E_PASS =",
    True
)
