"""
Phase 1-R-8
Production Connector Monitoring / Alert
"""

from memory_store import memory_store

from connectors.source_health import (
    register_source_health,
)

from connectors.source_runtime_guard import (
    get_source_runtime_state,
)


PRODUCTION_SOURCE_IDS = [
    "SOURCE_GOOGLE_SHEETS",
]



def _build_credential_monitoring_alerts(store):
    import json

    from publishing_dashboard_service import PublishingDashboardService

    try:
        with store._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM marketing_credential_health "
                "ORDER BY channel, credential_ref"
            ).fetchall()
    except Exception:
        return []

    projector = object.__new__(PublishingDashboardService)
    alerts = []

    for row in rows:
        item = dict(row)

        try:
            safe_metadata = json.loads(
                item.get("safe_metadata_json", "{}")
                or "{}"
            )
        except Exception:
            safe_metadata = {}

        projected = projector._credential_health_projection(
            item,
            safe_metadata,
        )
        workflow = projector._credential_rotation_workflow_link(
            projected
        )

        severity = str(
            projected.get("severity")
            or "NONE"
        ).strip().upper()

        if severity not in {"WARNING", "CRITICAL"}:
            continue

        provider = str(
            projected.get("channel")
            or ""
        ).strip().upper()

        alerts.append({
            "source": "CREDENTIAL_HEALTH",
            "provider": provider,
            "credential_ref": str(
                projected.get("credential_ref")
                or ""
            ),
            "severity": severity,
            "code": str(
                projected.get("safe_reason_code")
                or ""
            ),
            "alert_state": str(
                projected.get("alert_state")
                or ""
            ),
            "health_state": str(
                projected.get("health_state")
                or "UNKNOWN"
            ),
            "freshness": str(
                projected.get("freshness")
                or "UNKNOWN"
            ),
            "action_required": str(
                projected.get("action_required")
                or "INVESTIGATION_REQUIRED"
            ),
            "safe_reason_code": str(
                projected.get("safe_reason_code")
                or ""
            ),
            "rotation_workflow_state": str(
                workflow.get("rotation_workflow_state")
                or "INVESTIGATION_REQUIRED"
            ),
            "rotation_allowed": bool(
                workflow.get("rotation_allowed")
            ),
            "rotation_priority": str(
                workflow.get("rotation_priority")
                or "NONE"
            ),
            "checked_at": projected.get("checked_at"),
            "expires_at": projected.get("expires_at"),
        })

    return alerts


def build_production_connector_monitoring():
    sources = {}
    alerts = []

    # -------------------------------------------------
    # Source Health / Circuit
    # -------------------------------------------------

    for source_id in PRODUCTION_SOURCE_IDS:

        health = (
            register_source_health(
                source_id
            )
        )

        runtime = (
            get_source_runtime_state(
                source_id
            )
        )

        source_state = {
            "source_id":
                source_id,

            "health_status":
                health.get(
                    "status",
                    "UNKNOWN",
                ),

            "consecutive_failures":
                health.get(
                    "consecutive_failures",
                    0,
                ),

            "circuit_state":
                runtime.get(
                    "circuit_state",
                    "UNKNOWN",
                ),

            "last_error":
                (
                    runtime.get(
                        "last_error"
                    )
                    or
                    health.get(
                        "last_error"
                    )
                    or
                    ""
                ),
        }

        sources[
            source_id
        ] = source_state

        if (
            source_state[
                "circuit_state"
            ]
            == "OPEN"
        ):
            alerts.append(
                {
                    "severity":
                        "WARNING",

                    "code":
                        "PRODUCTION_SOURCE_CIRCUIT_OPEN",

                    "source_id":
                        source_id,
                }
            )


    # -------------------------------------------------
    # Persistent Connector Failure
    # -------------------------------------------------

    failure_rows = (
        memory_store
        .list_connector_failure_events(
            limit=1000
        )
    )

    production_failure_rows = [
        row
        for row in failure_rows
        if row.get(
            "source_id"
        )
        in PRODUCTION_SOURCE_IDS
    ]

    unrecovered = [
        row
        for row
        in production_failure_rows
        if not row.get(
            "recovered"
        )
    ]

    if unrecovered:
        alerts.append(
            {
                "severity":
                    "CRITICAL",

                "code":
                    "PRODUCTION_SOURCE_UNRECOVERED_FAILURE",

                "count":
                    len(
                        unrecovered
                    ),
            }
        )


    # -------------------------------------------------
    # Latest Orchestrator Run
    # -------------------------------------------------

    runs = (
        memory_store
        .list_orchestrator_runs(
            limit=100
        )
    )

    production_runs = [
        row
        for row in runs
        if row.get(
            "trigger_type"
        )
        in {
            "SCHEDULER",
            "PHASE1P_FINAL",
            "PHASE1R_FINAL",
            "PRODUCTION",
        }
    ]

    latest_run = (
        production_runs[0]
        if production_runs
        else None
    )

    if (
        latest_run
        and
        latest_run.get(
            "status"
        )
        in {
            "FAILED",
            "PARTIAL",
        }
    ):
        alerts.append(
            {
                "severity":
                    "WARNING",

                "code":
                    "PRODUCTION_LATEST_RUN_"
                    + str(
                        latest_run.get(
                            "status"
                        )
                    ),
            }
        )


    # -------------------------------------------------
    # Runtime Operational Mode
    # -------------------------------------------------

    try:
        from gemini_bridge import (
            get_operational_mode,
        )

        operational_mode = (
            get_operational_mode()
        )

    except Exception:
        operational_mode = (
            "UNKNOWN"
        )

    if (
        operational_mode
        == "SAFE_READ_ONLY"
    ):
        alerts.append(
            {
                "severity":
                    "CRITICAL",

                "code":
                    "PRODUCTION_RUNTIME_SAFE_READ_ONLY",
            }
        )


    credential_alerts = (
        _build_credential_monitoring_alerts(
            memory_store
        )
    )

    alerts.extend(
        credential_alerts
    )


    # -------------------------------------------------
    # Overall Severity
    # -------------------------------------------------

    if any(
        item.get(
            "severity"
        )
        == "CRITICAL"
        for item
        in alerts
    ):
        status = "CRITICAL"

    elif any(
        item.get(
            "severity"
        )
        == "WARNING"
        for item
        in alerts
    ):
        status = "WARNING"

    else:
        status = "NORMAL"


    return {
        "ok": True,

        "status":
            status,

        "operational_mode":
            operational_mode,

        "production_sources":
            sources,

        "unrecovered_failures":
            len(
                unrecovered
            ),

        "latest_run":
            latest_run,

        "credential_alerts":
            credential_alerts,

        "alerts":
            alerts,
    }
