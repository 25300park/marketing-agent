from memory_store import memory_store

from connectors.source_orchestrator import (
    run_multi_source_once,
)

from connectors.source_health import (
    get_source_health,
)

from connectors.google_sheets_scheduler import (
    get_google_sheets_scheduler_state,
)

from gemini_bridge import (
    get_connector_health_metrics,
    validate_persistent_runtime_consistency,
    recover_system_after_restart,
    get_operational_mode,
    is_capability_allowed,
)


# -------------------------------------------------
# 1. Persistent integrity
# -------------------------------------------------

runtime_integrity = (
    memory_store
    .validate_runtime_state_integrity()
)

failure_history_integrity = (
    memory_store
    .validate_connector_failure_history_integrity()
)

assert runtime_integrity["ok"] is True
assert failure_history_integrity["ok"] is True

print(
    "PERSISTENCE_INTEGRITY_PASS =",
    True
)


# -------------------------------------------------
# 2. Restart consistency
# -------------------------------------------------

consistency = (
    validate_persistent_runtime_consistency()
)

assert consistency["ok"] is True

recovery = (
    recover_system_after_restart()
)

assert recovery["ok"] is True
assert get_operational_mode() == "NORMAL"

print(
    "RESTART_CONSISTENCY_PASS =",
    True
)


# -------------------------------------------------
# 3. Read persisted baseline
# -------------------------------------------------

google_before = get_source_health(
    "SOURCE_GOOGLE_SHEETS"
)

rest_before = get_source_health(
    "SOURCE_REST_API"
)

connector_before = (
    get_connector_health_metrics()
)

scheduler_before = (
    get_google_sheets_scheduler_state()
)


# -------------------------------------------------
# 4. Multi-source execution after recovery
# -------------------------------------------------

result = run_multi_source_once()

assert result["ok"] is True
assert result["successful_sources"] == 2
assert result["failed_sources"] == 0
assert result["auto_verified"] is False

print(
    "POST_RESTART_MULTI_SOURCE_PASS =",
    True
)


# -------------------------------------------------
# 5. Persistent counters increment
# -------------------------------------------------

google_after = get_source_health(
    "SOURCE_GOOGLE_SHEETS"
)

rest_after = get_source_health(
    "SOURCE_REST_API"
)

connector_after = (
    get_connector_health_metrics()
)

scheduler_after = (
    get_google_sheets_scheduler_state()
)


assert (
    google_after["success_count"]
    ==
    google_before["success_count"] + 1
)

assert (
    rest_after["success_count"]
    ==
    rest_before["success_count"] + 1
)

assert (
    connector_after["total_executions"]
    >=
    connector_before["total_executions"] + 2
)

assert (
    scheduler_after["execution_count"]
    ==
    scheduler_before["execution_count"] + 1
)

print(
    "PERSISTENT_COUNTER_INCREMENT_PASS =",
    True
)


# -------------------------------------------------
# 6. Failure history persistence
# -------------------------------------------------

failure_rows = (
    memory_store
    .list_connector_failure_events(
        limit=1000
    )
)

assert isinstance(
    failure_rows,
    list
)

print(
    "FAILURE_HISTORY_PERSISTENCE_PASS =",
    True
)


# -------------------------------------------------
# 7. Safe capability state
# -------------------------------------------------

assert (
    get_operational_mode()
    == "NORMAL"
)

assert (
    is_capability_allowed(
        "publisher_execute"
    )
    is True
)

print(
    "OPERATIONAL_CAPABILITY_PASS =",
    True
)


print()
print(
    "PHASE1O_FINAL_RESTART_RECOVERY_E2E_PASS =",
    True
)
