import os
import subprocess
import sys

from dotenv import load_dotenv

load_dotenv(".env")


RESULTS = {}


def record(name, passed):
    passed = bool(passed)
    RESULTS[name] = passed

    print(
        f"{name} =",
        passed
    )


# -------------------------------------------------
# 1. Phase 1-R-9 integrated data flow
# -------------------------------------------------

r9 = subprocess.run(
    [
        sys.executable,
        "phase1r9_production_data_e2e.py",
    ],
    capture_output=True,
    text=True,
)

print(
    r9.stdout
)

if r9.stderr:
    print(
        r9.stderr
    )

record(
    "R_FINAL_PRODUCTION_DATA_E2E_PASS",
    (
        r9.returncode == 0
        and
        "PHASE1R9_PRODUCTION_DATA_E2E_PASS = True"
        in r9.stdout
    )
)


# -------------------------------------------------
# 2. REST production policy
# -------------------------------------------------

os.environ[
    "REST_API_PRODUCTION_ENABLED"
] = "false"

from connectors.rest_api_connector import (
    get_rest_api_config,
)

from connectors.rest_production_policy import (
    validate_rest_production_source,
)

rest_policy = (
    validate_rest_production_source(
        get_rest_api_config()
    )
)

record(
    "R_FINAL_REST_PRODUCTION_DISABLE_PASS",
    (
        rest_policy.get(
            "production_enabled"
        ) is False
    )
)


# -------------------------------------------------
# 3. Scheduling policy
# -------------------------------------------------

os.environ[
    "PRODUCTION_GOOGLE_SHEETS_ENABLED"
] = "true"

os.environ[
    "PRODUCTION_REST_API_ENABLED"
] = "false"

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
    "R_FINAL_SCHEDULING_POLICY_PASS",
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


# -------------------------------------------------
# 4. Google access policy
# -------------------------------------------------

from connectors.google_sheets_connector import (
    get_google_sheets_config,
)

from connectors.source_access_policy import (
    validate_google_sheets_access,
)

google_access = (
    validate_google_sheets_access(
        get_google_sheets_config()
    )
)

record(
    "R_FINAL_GOOGLE_READ_ONLY_PASS",
    (
        google_access.get("ok") is True
        and
        google_access.get(
            "access_mode"
        ) == "READ_ONLY"
    )
)


# -------------------------------------------------
# 5. Source registry
# -------------------------------------------------

from memory_store import memory_store

with memory_store._connect() as conn:

    google = conn.execute(
        """
        SELECT
            enabled,
            trust_level,
            verification_required
        FROM data_sources
        WHERE source_id =
            'SOURCE_GOOGLE_SHEETS'
        """
    ).fetchone()

    rest = conn.execute(
        """
        SELECT
            enabled
        FROM data_sources
        WHERE source_id =
            'SOURCE_REST_API'
        """
    ).fetchone()


record(
    "R_FINAL_SOURCE_REGISTRY_PASS",
    (
        google is not None
        and
        google["enabled"] == 1
        and
        google["trust_level"]
            == "PROVIDED"
        and
        google[
            "verification_required"
        ] == 1
        and
        (
            rest is None
            or
            rest["enabled"] == 0
        )
    )
)


# -------------------------------------------------
# 6. Runtime guard
# -------------------------------------------------

from connectors.source_runtime_guard import (
    get_source_runtime_state,
)

guard = (
    get_source_runtime_state(
        "SOURCE_GOOGLE_SHEETS"
    )
)

record(
    "R_FINAL_RUNTIME_GUARD_PASS",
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


# -------------------------------------------------
# 7. No unrecovered production failure
# -------------------------------------------------

failure_rows = (
    memory_store
    .list_connector_failure_events(
        limit=1000
    )
)

unrecovered = [
    row
    for row in failure_rows
    if (
        row.get(
            "source_id"
        )
        == "SOURCE_GOOGLE_SHEETS"
        and
        not row.get(
            "recovered"
        )
    )
]

record(
    "R_FINAL_NO_UNRECOVERED_FAILURE_PASS",
    len(unrecovered) == 0
)


# -------------------------------------------------
# 8. Monitoring
# -------------------------------------------------

from connectors.production_monitoring import (
    build_production_connector_monitoring,
)

monitor = (
    build_production_connector_monitoring()
)

record(
    "R_FINAL_MONITORING_PASS",
    (
        monitor.get(
            "ok"
        ) is True
        and
        monitor.get(
            "status"
        ) == "NORMAL"
        and
        monitor.get(
            "unrecovered_failures"
        ) == 0
    )
)


# -------------------------------------------------
# 9. Persistent orchestrator history
# -------------------------------------------------

history = (
    memory_store
    .list_orchestrator_runs(
        limit=100
    )
)

successful_runs = [
    row
    for row in history
    if row.get(
        "status"
    ) == "SUCCESS"
]

record(
    "R_FINAL_RUN_HISTORY_PASS",
    len(successful_runs) > 0
)


# -------------------------------------------------
# 10. Dashboard
# -------------------------------------------------

import json
import urllib.request

try:

    with urllib.request.urlopen(
        "http://127.0.0.1:5000/api/dashboard",
        timeout=10,
    ) as response:

        dashboard_payload = (
            json.load(
                response
            )
        )

    dashboard = (
        dashboard_payload.get(
            "dashboard",
            {}
        )
    )

    dashboard_monitor = (
        dashboard.get(
            "production_connector_monitoring",
            {}
        )
    )

    dashboard_pass = (
        dashboard_payload.get(
            "ok"
        ) is True
        and
        dashboard_monitor.get(
            "status"
        )
        in {
            "NORMAL",
            "WARNING",
            "CRITICAL",
        }
        and
        "SOURCE_GOOGLE_SHEETS"
        in dashboard_monitor.get(
            "production_sources",
            {}
        )
    )

except Exception as exc:

    print(
        "DASHBOARD_ERROR =",
        repr(exc)
    )

    dashboard_pass = False


record(
    "R_FINAL_DASHBOARD_PASS",
    dashboard_pass
)


# -------------------------------------------------
# Final
# -------------------------------------------------

print()

final_pass = all(
    RESULTS.values()
)

print(
    "PHASE1R_FINAL_REAL_PRODUCTION_CONNECTOR_PASS =",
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
