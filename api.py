# -*- coding: utf-8 -*-
import os
import sys
import json

os.environ['PYTHONUTF8'] = '1'
os.environ['PYTHONIOENCODING'] = 'utf-8'

from flask import Flask, request, Response, render_template
from gemini_bridge import (
    GeminiAgentBridge,
    get_memory_logs,
    clear_memory_logs,
    build_observability_snapshot,
    get_connector_health_metrics
)

from memory_store import memory_store


app = Flask(
    __name__,
    template_folder='.',
    static_folder='.',
)

from security_hardening import (
    apply_security_headers,
)

@app.after_request
def apply_production_security_headers(response):
    return apply_security_headers(response)
bridge = GeminiAgentBridge()

def json_utf8_response(data_dict, status_code=200):
    """ASCII 변환 과정을 거치지 않는 UTF-8 전용 JSON Response"""
    json_str = json.dumps(data_dict, ensure_ascii=False)
    return Response(json_str, status=status_code, mimetype='application/json; charset=utf-8')


# =========================================================
# Phase 1-L-8
# Connector Read-only API Helpers
# =========================================================

def parse_connector_limit(
    value,
    default=100,
    maximum=1000
):
    try:
        limit = int(
            value
            if value is not None
            else default
        )
    except (TypeError, ValueError):
        raise ValueError(
            "INVALID_LIMIT"
        )

    if limit < 1:
        raise ValueError(
            "INVALID_LIMIT"
        )

    return min(
        limit,
        maximum
    )


def parse_boolean_query(
    value,
    default=False
):
    if value is None:
        return bool(default)

    normalized = str(
        value
    ).strip().lower()

    if normalized in {
        "1",
        "true",
        "yes",
        "on"
    }:
        return True

    if normalized in {
        "0",
        "false",
        "no",
        "off"
    }:
        return False

    raise ValueError(
        "INVALID_BOOLEAN_QUERY"
    )


def build_dashboard_snapshot():
    """
    Dashboard UI가 한 번에 읽는 통합 운영 Snapshot.
    """

    observability = (
        build_observability_snapshot()
    )

    provider = (
        bridge.get_provider_metrics()
    )

    try:
        from connectors.google_sheets_scheduler import (
            get_google_sheets_scheduler_state,
        )

        google_sheets = (
            get_google_sheets_scheduler_state()
        )

    except Exception as exc:
        google_sheets = {
            "enabled": False,
            "running": False,
            "thread_alive": False,
            "last_ok": False,
            "last_error": str(exc),
            "execution_count": 0,
            "last_retry_count": 0,
            "interval_seconds": None,
        }

    try:
        from connectors.source_health import (
            register_source_health,
            list_source_health,
        )

        register_source_health(
            "SOURCE_GOOGLE_SHEETS"
        )

        register_source_health(
            "SOURCE_REST_API"
        )

        source_health = (
            list_source_health()
        )

    except Exception as exc:
        source_health = [
            {
                "source_id":
                    "SOURCE_HEALTH_ERROR",
                "status":
                    "DEGRADED",
                "enabled":
                    False,
                "success_count":
                    0,
                "failure_count":
                    1,
                "consecutive_failures":
                    1,
                "last_error":
                    str(exc),
            }
        ]

    # -------------------------------------------------
    # Phase 1-O-8
    # Persistent Connector Failure History
    # -------------------------------------------------

    try:
        from memory_store import memory_store

        connector_failure_rows = (
            memory_store
            .list_connector_failure_events(
                limit=1000
            )
        )

        unrecovered_rows = [
            row
            for row
            in connector_failure_rows
            if not row.get(
                "recovered"
            )
        ]

        recovered_rows = [
            row
            for row
            in connector_failure_rows
            if row.get(
                "recovered"
            )
        ]

        connector_failure_history = {
            "total":
                len(
                    connector_failure_rows
                ),

            "unrecovered":
                len(
                    unrecovered_rows
                ),

            "recovered":
                len(
                    recovered_rows
                ),

            "latest_failure":
                (
                    connector_failure_rows[0]
                    if connector_failure_rows
                    else None
                ),
        }

    except Exception as exc:
        connector_failure_history = {
            "total": 0,
            "unrecovered": 0,
            "recovered": 0,
            "latest_failure": None,
            "error": str(exc),
        }


    # -------------------------------------------------
    # Phase 1-P-9
    # Production Runtime Dashboard
    # -------------------------------------------------

    try:
        from connectors.runtime_lifecycle import (
            get_runtime_lifecycle_state,
        )

        production_runtime = (
            get_runtime_lifecycle_state()
            or {}
        )

    except Exception as exc:
        production_runtime = {
            "status": "ERROR",
            "error": str(exc),
        }


    try:
        from connectors.multi_source_scheduler import (
            get_multi_source_scheduler_state,
            LEADER_LOCK_NAME,
        )

        multi_source_scheduler = (
            get_multi_source_scheduler_state()
        )

        leader_lock = (
            memory_store.get_runtime_lock(
                LEADER_LOCK_NAME
            )
        )

        multi_source_scheduler[
            "cluster_leader_owner"
        ] = (
            leader_lock.get(
                "owner_id"
            )
            if leader_lock
            else ""
        )

        multi_source_scheduler[
            "cluster_leader_present"
        ] = bool(
            leader_lock
        )

    except Exception as exc:
        multi_source_scheduler = {
            "enabled": False,
            "thread_alive": False,
            "is_leader": False,
            "cluster_leader_present": False,
            "cluster_leader_owner": "",
            "error": str(exc),
        }


    try:
        from connectors.source_runtime_guard import (
            get_source_runtime_state,
        )

        source_runtime_guards = {
            "SOURCE_GOOGLE_SHEETS":
                get_source_runtime_state(
                    "SOURCE_GOOGLE_SHEETS"
                ),

            "SOURCE_REST_API":
                get_source_runtime_state(
                    "SOURCE_REST_API"
                ),
        }

    except Exception as exc:
        source_runtime_guards = {
            "error": str(exc)
        }


    try:
        orchestrator_rows = (
            memory_store
            .list_orchestrator_runs(
                limit=1000
            )
        )

        latest_run = (
            orchestrator_rows[0]
            if orchestrator_rows
            else None
        )

        orchestrator_history = {
            "total_runs":
                len(
                    orchestrator_rows
                ),

            "latest_run":
                latest_run,
        }

    except Exception as exc:
        orchestrator_history = {
            "total_runs": 0,
            "latest_run": None,
            "error": str(exc),
        }


    # -------------------------------------------------
    # Production Alert Readiness
    # -------------------------------------------------

    production_alert_items = []

    operational_mode = (
        observability.get(
            "health",
            {}
        ).get(
            "operational_mode",
            ""
        )
    )

    lifecycle_status = str(
        production_runtime.get(
            "status",
            "UNKNOWN"
        )
    )

    if lifecycle_status.startswith(
        "BLOCKED"
    ):
        production_alert_items.append(
            {
                "severity": "CRITICAL",
                "code":
                    "RUNTIME_LIFECYCLE_BLOCKED",
            }
        )

    if (
        operational_mode
        == "SAFE_READ_ONLY"
    ):
        production_alert_items.append(
            {
                "severity": "CRITICAL",
                "code":
                    "SYSTEM_SAFE_READ_ONLY",
            }
        )

    scheduler_enabled = bool(
        multi_source_scheduler.get(
            "enabled"
        )
    )

    if (
        scheduler_enabled
        and
        not multi_source_scheduler.get(
            "cluster_leader_present"
        )
    ):
        production_alert_items.append(
            {
                "severity": "CRITICAL",
                "code":
                    "SCHEDULER_LEADER_MISSING",
            }
        )

    if (
        connector_failure_history.get(
            "unrecovered",
            0
        )
        > 0
    ):
        production_alert_items.append(
            {
                "severity": "CRITICAL",
                "code":
                    "UNRECOVERED_CONNECTOR_FAILURE",
            }
        )

    if (
        scheduler_enabled
        and
        not multi_source_scheduler.get(
            "thread_alive"
        )
    ):
        production_alert_items.append(
            {
                "severity": "WARNING",
                "code":
                    "SCHEDULER_THREAD_STOPPED",
            }
        )

    for source_id, guard in (
        source_runtime_guards.items()
        if isinstance(
            source_runtime_guards,
            dict
        )
        else []
    ):
        if (
            isinstance(
                guard,
                dict
            )
            and
            guard.get(
                "circuit_state"
            )
            == "OPEN"
        ):
            production_alert_items.append(
                {
                    "severity": "WARNING",
                    "code":
                        "SOURCE_CIRCUIT_OPEN",
                    "source_id":
                        source_id,
                }
            )

    latest_run = (
        orchestrator_history.get(
            "latest_run"
        )
        or {}
    )

    if latest_run.get(
        "status"
    ) in {
        "FAILED",
        "PARTIAL",
    }:
        production_alert_items.append(
            {
                "severity": "WARNING",
                "code":
                    "LATEST_ORCHESTRATOR_RUN_"
                    + latest_run.get(
                        "status"
                    ),
            }
        )


    if any(
        item.get(
            "severity"
        )
        == "CRITICAL"
        for item
        in production_alert_items
    ):
        production_alert_status = (
            "CRITICAL"
        )

    elif any(
        item.get(
            "severity"
        )
        == "WARNING"
        for item
        in production_alert_items
    ):
        production_alert_status = (
            "WARNING"
        )

    else:
        production_alert_status = (
            "NORMAL"
        )


    production_alerts = {
        "status":
            production_alert_status,

        "count":
            len(
                production_alert_items
            ),

        "items":
            production_alert_items,
    }


    # -------------------------------------------------
    # Phase 1-R-8
    # Production Connector Monitoring
    # -------------------------------------------------

    try:
        from connectors.production_monitoring import (
            build_production_connector_monitoring,
        )

        production_connector_monitoring = (
            build_production_connector_monitoring()
        )

    except Exception as exc:
        production_connector_monitoring = {
            "ok": False,
            "status": "CRITICAL",
            "error": str(exc),
            "production_sources": {},
            "unrecovered_failures": 0,
            "latest_run": None,
            "alerts": [
                {
                    "severity": "CRITICAL",
                    "code":
                        "PRODUCTION_MONITORING_ERROR",
                }
            ],
        }


    return {
        "ok": True,

        "dashboard": {
            "generated_at":
                observability.get(
                    "last_updated"
                ),

            "health":
                observability.get(
                    "health",
                    {}
                ),

            "approval":
                observability.get(
                    "approval",
                    {}
                ),

            "memory":
                observability.get(
                    "memory",
                    {}
                ),

            "persistence":
                observability.get(
                    "persistence",
                    {}
                ),

            "connectors":
                observability.get(
                    "connectors",
                    {}
                ),

            "google_sheets":
                google_sheets,

            "source_health":
                source_health,

            "failure_recovery":
                observability.get(
                    "failure_recovery",
                    {}
                ),

            "connector_failure_history":
                connector_failure_history,

            "production_runtime":
                production_runtime,

            "multi_source_scheduler":
                multi_source_scheduler,

            "source_runtime_guards":
                source_runtime_guards,

            "orchestrator_history":
                orchestrator_history,

            "production_alerts":
                production_alerts,

            "production_connector_monitoring":
                production_connector_monitoring,

            "approval_audit":
                observability.get(
                    "approval_audit",
                    {}
                ),

            "provider":
                provider,

            "capabilities":
                observability.get(
                    "capabilities",
                    {}
                )
        }
    }




# =====================================================
# Phase 1-Q-7
# Health Check / Readiness Endpoints
# =====================================================

@app.route(
    "/health/live",
    methods=["GET"],
)
def health_live():
    return {
        "ok": True,
        "status": "ALIVE",
    }, 200


@app.route(
    "/health/ready",
    methods=["GET"],
)
def health_ready():

    checks = {}

    ready = True

    # ---------------------------------------------
    # Database
    # ---------------------------------------------
    try:
        from database_safety import (
            sqlite_integrity_check,
        )

        from memory_store import (
            DB_PATH,
        )

        db_check = (
            sqlite_integrity_check(
                DB_PATH
            )
        )

        checks[
            "database"
        ] = {
            "ok":
                bool(
                    db_check.get(
                        "ok"
                    )
                ),
        }

        if not db_check.get(
            "ok"
        ):
            ready = False

    except Exception as exc:
        checks[
            "database"
        ] = {
            "ok": False,
            "error":
                str(exc),
        }

        ready = False


    # ---------------------------------------------
    # Persistent Runtime Consistency
    # ---------------------------------------------
    try:
        from gemini_bridge import (
            validate_persistent_runtime_consistency,
            get_operational_mode,
        )

        runtime_check = (
            validate_persistent_runtime_consistency()
        )

        operational_mode = (
            get_operational_mode()
        )

        checks[
            "runtime"
        ] = {
            "ok":
                bool(
                    runtime_check.get(
                        "ok"
                    )
                ),

            "operational_mode":
                operational_mode,
        }

        if not runtime_check.get(
            "ok"
        ):
            ready = False

        if (
            operational_mode
            == "SAFE_READ_ONLY"
        ):
            ready = False

    except Exception as exc:
        checks[
            "runtime"
        ] = {
            "ok": False,
            "error":
                str(exc),
        }

        ready = False


    # ---------------------------------------------
    # Production Lifecycle
    # ---------------------------------------------
    try:
        from connectors.runtime_lifecycle import (
            get_runtime_lifecycle_state,
        )

        lifecycle = (
            get_runtime_lifecycle_state()
            or {}
        )

        lifecycle_status = str(
            lifecycle.get(
                "status",
                "UNKNOWN",
            )
        )

        lifecycle_ok = (
            lifecycle_status
            in {
                "RUNNING",
                "STOPPED",
            }
        )

        checks[
            "lifecycle"
        ] = {
            "ok":
                lifecycle_ok,

            "status":
                lifecycle_status,
        }

        if not lifecycle_ok:
            ready = False

    except Exception as exc:
        checks[
            "lifecycle"
        ] = {
            "ok": False,
            "error":
                str(exc),
        }

        ready = False


    # ---------------------------------------------
    # Final response
    # ---------------------------------------------
    payload = {
        "ok":
            ready,

        "status":
            (
                "READY"
                if ready
                else "NOT_READY"
            ),

        "checks":
            checks,
    }

    return (
        payload,
        200 if ready else 503,
    )


@app.route('/')
def index():
    return render_template('workspace.html')

@app.route('/api/chat', methods=['POST'])
def chat():
    data = request.json or {}
    agent_id = str(data.get('agent_id', '01')).zfill(2)
    message = str(data.get('message', '')).strip()

    if not message:
        return json_utf8_response({'reply': '지시사항이 입력되지 않았습니다.', 'status': 'error'}, 400)

    try:
        reply_text = bridge.chat_with_agent(agent_id, message)
        return json_utf8_response({
            'reply': reply_text, 
            'status': 'success',
            'memory_logs': get_memory_logs()
        })
    except Exception as e:
        print(f"Server API Error: {e}")
        return json_utf8_response({'reply': f'[서버 내부 오류]: {str(e)}', 'status': 'error'}, 500)

@app.route(
    '/api/provider/metrics',
    methods=['GET']
)
def provider_metrics():
    try:
        return json_utf8_response(
            {
                "ok": True,
                "provider": (
                    bridge.get_provider_metrics()
                )
            }
        )

    except Exception as e:
        return json_utf8_response(
            {
                "ok": False,
                "error": (
                    "PROVIDER_METRICS_FAILED"
                ),
                "message": str(e)
            },
            500
        )


@app.route(
    '/api/dashboard',
    methods=['GET']
)
def dashboard():
    try:
        return json_utf8_response(
            build_dashboard_snapshot()
        )

    except Exception as e:
        print(
            "[DASHBOARD_API_ERROR] "
            + str(e)
        )

        return json_utf8_response(
            {
                "ok": False,
                "error": (
                    "DASHBOARD_SNAPSHOT_FAILED"
                ),
                "message": str(e)
            },
            500
        )


@app.route(
    '/api/observability',
    methods=['GET']
)
def observability():
    try:
        snapshot = (
            build_observability_snapshot()
        )

        return json_utf8_response(
            snapshot
        )

    except Exception as e:
        print(
            "[OBSERVABILITY_API_ERROR] "
            + str(e)
        )

        return json_utf8_response(
            {
                "ok": False,
                "error": (
                    "OBSERVABILITY_SNAPSHOT_FAILED"
                ),
                "message": str(e)
            },
            500
        )



# =========================================================
# Phase 1-L-8
# Connector Read-only API Foundation
# =========================================================

@app.route(
    '/api/connectors/health',
    methods=['GET']
)
def connector_health_api():

    try:

        return json_utf8_response(
            {
                "ok": True,
                "read_only": True,
                "connector_health":
                    get_connector_health_metrics()
            }
        )

    except Exception as e:

        return json_utf8_response(
            {
                "ok": False,
                "error":
                    "CONNECTOR_HEALTH_READ_FAILED",
                "message":
                    str(e)
            },
            500
        )


@app.route(
    '/api/connectors/sources',
    methods=['GET']
)
def connector_sources_api():

    try:

        enabled_only = (
            parse_boolean_query(
                request.args.get(
                    "enabled_only"
                ),
                default=False
            )
        )

        sources = (
            memory_store
            .list_data_sources(
                enabled_only=
                    enabled_only
            )
        )

        return json_utf8_response(
            {
                "ok": True,
                "read_only": True,
                "enabled_only":
                    enabled_only,
                "count":
                    len(sources),
                "sources":
                    sources
            }
        )

    except ValueError as e:

        return json_utf8_response(
            {
                "ok": False,
                "error":
                    str(e)
            },
            400
        )

    except Exception as e:

        return json_utf8_response(
            {
                "ok": False,
                "error":
                    "CONNECTOR_SOURCE_READ_FAILED",
                "message":
                    str(e)
            },
            500
        )


@app.route(
    '/api/connectors/ingestions',
    methods=['GET']
)
def connector_ingestions_api():

    try:

        source_id = str(
            request.args.get(
                "source_id",
                ""
            )
        ).strip()

        limit = parse_connector_limit(
            request.args.get(
                "limit"
            )
        )

        rows = (
            memory_store
            .list_raw_ingestion_records(
                source_id=(
                    source_id
                    if source_id
                    else None
                ),
                limit=limit
            )
        )

        return json_utf8_response(
            {
                "ok": True,
                "read_only": True,
                "source_id":
                    source_id,
                "limit":
                    limit,
                "count":
                    len(rows),
                "ingestions":
                    rows
            }
        )

    except ValueError as e:

        return json_utf8_response(
            {
                "ok": False,
                "error":
                    str(e)
            },
            400
        )

    except Exception as e:

        return json_utf8_response(
            {
                "ok": False,
                "error":
                    "CONNECTOR_INGESTION_READ_FAILED",
                "message":
                    str(e)
            },
            500
        )


@app.route(
    '/api/connectors/batches',
    methods=['GET']
)
def connector_batches_api():

    try:

        source_id = str(
            request.args.get(
                "source_id",
                ""
            )
        ).strip()

        limit = parse_connector_limit(
            request.args.get(
                "limit"
            )
        )

        rows = (
            memory_store
            .list_ingestion_batches(
                source_id=(
                    source_id
                    if source_id
                    else None
                ),
                limit=limit
            )
        )

        return json_utf8_response(
            {
                "ok": True,
                "read_only": True,
                "source_id":
                    source_id,
                "limit":
                    limit,
                "count":
                    len(rows),
                "batches":
                    rows
            }
        )

    except ValueError as e:

        return json_utf8_response(
            {
                "ok": False,
                "error":
                    str(e)
            },
            400
        )

    except Exception as e:

        return json_utf8_response(
            {
                "ok": False,
                "error":
                    "CONNECTOR_BATCH_READ_FAILED",
                "message":
                    str(e)
            },
            500
        )


@app.route(
    '/api/connectors/provenance',
    methods=['GET']
)
def connector_provenance_api():

    try:

        ingestion_id = str(
            request.args.get(
                "ingestion_id",
                ""
            )
        ).strip()

        fact_id = str(
            request.args.get(
                "fact_id",
                ""
            )
        ).strip()

        fact_version_raw = (
            request.args.get(
                "fact_version"
            )
        )

        # 둘 중 하나의 조회 축은 반드시 필요
        if (
            not ingestion_id
            and
            not fact_id
        ):
            return json_utf8_response(
                {
                    "ok": False,
                    "error":
                        "PROVENANCE_QUERY_REQUIRED",
                    "required_one_of": [
                        "ingestion_id",
                        "fact_id"
                    ]
                },
                400
            )

        # ambiguous query 차단
        if (
            ingestion_id
            and fact_id
        ):
            return json_utf8_response(
                {
                    "ok": False,
                    "error":
                        "PROVENANCE_QUERY_AMBIGUOUS"
                },
                400
            )

        if ingestion_id:

            rows = (
                memory_store
                .list_ingestion_provenance(
                    ingestion_id
                )
            )

            query = {
                "type":
                    "ingestion",
                "ingestion_id":
                    ingestion_id
            }

        else:

            fact_version = None

            if (
                fact_version_raw
                is not None
                and
                str(
                    fact_version_raw
                ).strip()
                != ""
            ):
                try:
                    fact_version = int(
                        fact_version_raw
                    )
                except ValueError:
                    raise ValueError(
                        "INVALID_FACT_VERSION"
                    )

                if fact_version < 1:
                    raise ValueError(
                        "INVALID_FACT_VERSION"
                    )

            rows = (
                memory_store
                .list_fact_provenance(
                    fact_id,
                    fact_version
                )
            )

            query = {
                "type":
                    "fact",
                "fact_id":
                    fact_id,
                "fact_version":
                    fact_version
            }

        return json_utf8_response(
            {
                "ok": True,
                "read_only": True,
                "query":
                    query,
                "count":
                    len(rows),
                "provenance":
                    rows
            }
        )

    except ValueError as e:

        return json_utf8_response(
            {
                "ok": False,
                "error":
                    str(e)
            },
            400
        )

    except Exception as e:

        return json_utf8_response(
            {
                "ok": False,
                "error":
                    "CONNECTOR_PROVENANCE_READ_FAILED",
                "message":
                    str(e)
            },
            500
        )


# =========================================================
# Phase 2-A Campaign / Task API
# =========================================================

@app.route('/api/campaigns', methods=['POST'])
def create_campaign_api():
    try:
        payload = request.json or {}
        campaign = memory_store.create_campaign(payload)
        return json_utf8_response(
            {"ok": True, "campaign": campaign}, 201
        )
    except ValueError as exc:
        return json_utf8_response(
            {"ok": False, "error": str(exc)}, 400
        )


@app.route('/api/campaigns', methods=['GET'])
def list_campaigns_api():
    try:
        limit = parse_connector_limit(
            request.args.get("limit"), default=100, maximum=1000
        )
        campaigns = memory_store.list_campaigns(
            status=request.args.get("status"), limit=limit
        )
        return json_utf8_response({
            "ok": True,
            "count": len(campaigns),
            "campaigns": campaigns,
        })
    except ValueError as exc:
        return json_utf8_response(
            {"ok": False, "error": str(exc)}, 400
        )


@app.route('/api/campaigns/<campaign_id>', methods=['GET'])
def get_campaign_api(campaign_id):
    campaign = memory_store.get_campaign(campaign_id)
    if campaign is None:
        return json_utf8_response(
            {"ok": False, "error": "CAMPAIGN_NOT_FOUND"}, 404
        )
    return json_utf8_response({"ok": True, "campaign": campaign})


@app.route('/api/campaigns/<campaign_id>/status', methods=['PATCH'])
def update_campaign_status_api(campaign_id):
    try:
        payload = request.json or {}
        campaign = memory_store.update_campaign_status(
            campaign_id, payload.get("status")
        )
        return json_utf8_response({"ok": True, "campaign": campaign})
    except ValueError as exc:
        code = str(exc)
        return json_utf8_response(
            {"ok": False, "error": code},
            404 if code == "CAMPAIGN_NOT_FOUND" else 400,
        )


@app.route('/api/campaigns/<campaign_id>/tasks', methods=['POST'])
def create_campaign_task_api(campaign_id):
    try:
        payload = dict(request.json or {})
        payload["campaign_id"] = campaign_id
        task = memory_store.create_campaign_task(payload)
        return json_utf8_response({"ok": True, "task": task}, 201)
    except ValueError as exc:
        code = str(exc)
        return json_utf8_response(
            {"ok": False, "error": code},
            404 if code == "CAMPAIGN_NOT_FOUND" else 400,
        )


@app.route('/api/campaigns/<campaign_id>/tasks', methods=['GET'])
def list_campaign_tasks_api(campaign_id):
    try:
        limit = parse_connector_limit(
            request.args.get("limit"), default=500, maximum=1000
        )
        tasks = memory_store.list_campaign_tasks(
            campaign_id,
            status=request.args.get("status"),
            limit=limit,
        )
        return json_utf8_response({
            "ok": True,
            "count": len(tasks),
            "tasks": tasks,
        })
    except ValueError as exc:
        code = str(exc)
        return json_utf8_response(
            {"ok": False, "error": code},
            404 if code == "CAMPAIGN_NOT_FOUND" else 400,
        )


@app.route('/api/tasks/<task_id>/status', methods=['PATCH'])
def update_campaign_task_status_api(task_id):
    try:
        payload = request.json or {}
        task = memory_store.update_campaign_task_status(
            task_id,
            payload.get("status"),
            output=payload.get("output"),
        )
        return json_utf8_response({"ok": True, "task": task})
    except ValueError as exc:
        code = str(exc)
        return json_utf8_response(
            {"ok": False, "error": code},
            404 if code == "TASK_NOT_FOUND" else 400,
        )



# =========================================================
# Phase 2-C Campaign Brief System API
# =========================================================

def _campaign_brief_service():
    from campaign_brief_service import CampaignBriefService
    return CampaignBriefService(memory_store)


@app.route(
    '/api/campaigns/<campaign_id>/briefs',
    methods=['POST'],
)
def create_campaign_brief_api(campaign_id):
    try:
        brief = _campaign_brief_service().create_brief(
            campaign_id,
            request.json or {},
        )
        return json_utf8_response(
            {"ok": True, "brief": brief},
            201,
        )
    except ValueError as exc:
        code = str(exc)
        return json_utf8_response(
            {"ok": False, "error": code},
            404 if code == "CAMPAIGN_NOT_FOUND" else 400,
        )


@app.route(
    '/api/campaigns/<campaign_id>/briefs',
    methods=['GET'],
)
def list_campaign_briefs_api(campaign_id):
    try:
        limit = parse_connector_limit(
            request.args.get("limit"),
            default=100,
            maximum=1000,
        )
        briefs = memory_store.list_campaign_briefs(
            campaign_id,
            status=request.args.get("status"),
            limit=limit,
        )
        return json_utf8_response({
            "ok": True,
            "count": len(briefs),
            "briefs": briefs,
        })
    except ValueError as exc:
        code = str(exc)
        return json_utf8_response(
            {"ok": False, "error": code},
            404 if code == "CAMPAIGN_NOT_FOUND" else 400,
        )


@app.route(
    '/api/campaigns/<campaign_id>/briefs/latest',
    methods=['GET'],
)
def latest_campaign_brief_api(campaign_id):
    try:
        brief = memory_store.get_latest_campaign_brief(
            campaign_id,
            status=request.args.get("status"),
        )
        return json_utf8_response({
            "ok": True,
            "brief": brief,
        })
    except ValueError as exc:
        code = str(exc)
        return json_utf8_response(
            {"ok": False, "error": code},
            404 if code == "CAMPAIGN_NOT_FOUND" else 400,
        )


@app.route(
    '/api/campaigns/<campaign_id>/briefs/<brief_id>/ready',
    methods=['POST'],
)
def mark_campaign_brief_ready_api(campaign_id, brief_id):
    try:
        brief = memory_store.get_campaign_brief(brief_id)
        if brief is None:
            raise ValueError("CAMPAIGN_BRIEF_NOT_FOUND")
        if brief.get("campaign_id") != campaign_id:
            raise ValueError("CAMPAIGN_BRIEF_CAMPAIGN_MISMATCH")

        brief = _campaign_brief_service().mark_ready(brief_id)
        return json_utf8_response({
            "ok": True,
            "brief": brief,
        })
    except ValueError as exc:
        code = str(exc)
        return json_utf8_response(
            {"ok": False, "error": code},
            404 if code == "CAMPAIGN_BRIEF_NOT_FOUND" else 400,
        )


# =========================================================
# Phase 2-E Creative Brief / Asset Model API
# =========================================================

def _creative_asset_service():
    from creative_asset_service import (
        CreativeAssetService,
    )
    return CreativeAssetService(memory_store)


@app.route(
    '/api/content-workflows/<content_id>/creative-briefs',
    methods=['POST'],
)
def create_creative_brief_api(content_id):
    try:
        payload = request.json or {}
        brief = (
            _creative_asset_service()
            .create_creative_brief(
                content_id,
                payload,
            )
        )
        return json_utf8_response(
            {"ok": True, "creative_brief": brief},
            201,
        )
    except ValueError as exc:
        code = str(exc)
        return json_utf8_response(
            {"ok": False, "error": code},
            404
            if code == "CONTENT_WORKFLOW_NOT_FOUND"
            else 400,
        )


@app.route(
    '/api/content-workflows/<content_id>/creative-briefs',
    methods=['GET'],
)
def list_creative_briefs_api(content_id):
    try:
        limit = parse_connector_limit(
            request.args.get("limit"),
            default=100,
            maximum=1000,
        )
        items = memory_store.list_creative_briefs(
            content_id=content_id,
            status=request.args.get("status"),
            limit=limit,
        )
        return json_utf8_response({
            "ok": True,
            "count": len(items),
            "creative_briefs": items,
        })
    except ValueError as exc:
        return json_utf8_response(
            {"ok": False, "error": str(exc)},
            400,
        )


@app.route(
    '/api/creative-briefs/<creative_brief_id>/ready',
    methods=['POST'],
)
def mark_creative_brief_ready_api(creative_brief_id):
    try:
        brief = (
            _creative_asset_service()
            .mark_ready(creative_brief_id)
        )
        return json_utf8_response({
            "ok": True,
            "creative_brief": brief,
        })
    except ValueError as exc:
        code = str(exc)
        return json_utf8_response(
            {"ok": False, "error": code},
            404
            if code == "CREATIVE_BRIEF_NOT_FOUND"
            else 400,
        )


@app.route(
    '/api/creative-briefs/<creative_brief_id>/assets',
    methods=['POST'],
)
def provision_creative_assets_api(creative_brief_id):
    try:
        result = (
            _creative_asset_service()
            .provision_asset_requests(
                creative_brief_id,
                request.json or {},
            )
        )
        return json_utf8_response(
            {"ok": True, **result},
            201,
        )
    except ValueError as exc:
        code = str(exc)
        return json_utf8_response(
            {"ok": False, "error": code},
            404
            if code == "CREATIVE_BRIEF_NOT_FOUND"
            else 400,
        )


@app.route(
    '/api/creative-briefs/<creative_brief_id>/assets',
    methods=['GET'],
)
def list_creative_assets_api(creative_brief_id):
    items = memory_store.list_marketing_assets(
        creative_brief_id=creative_brief_id,
        status=request.args.get("status"),
    )
    return json_utf8_response({
        "ok": True,
        "count": len(items),
        "assets": items,
    })


@app.route(
    '/api/creative-briefs/<creative_brief_id>',
    methods=['GET'],
)
def get_creative_brief_snapshot_api(creative_brief_id):
    try:
        snapshot = (
            _creative_asset_service()
            .get_snapshot(creative_brief_id)
        )
        return json_utf8_response({
            "ok": True,
            **snapshot,
        })
    except ValueError as exc:
        code = str(exc)
        return json_utf8_response(
            {"ok": False, "error": code},
            404
            if code == "CREATIVE_BRIEF_NOT_FOUND"
            else 400,
        )


@app.route(
    '/api/assets/<asset_id>/status',
    methods=['PATCH'],
)
def update_marketing_asset_status_api(asset_id):
    try:
        payload = request.json or {}
        asset = memory_store.update_marketing_asset_status(
            asset_id,
            payload.get("status"),
            provider=payload.get("provider"),
            storage_uri=payload.get("storage_uri"),
            public_url=payload.get("public_url"),
            checksum=payload.get("checksum"),
            mime_type=payload.get("mime_type"),
            metadata=payload.get("metadata"),
        )
        return json_utf8_response({
            "ok": True,
            "asset": asset,
        })
    except ValueError as exc:
        code = str(exc)
        return json_utf8_response(
            {"ok": False, "error": code},
            404 if code == "ASSET_NOT_FOUND" else 400,
        )


# =========================================================
# Phase 2-F Claim-Level Fact Binding API
# =========================================================

def _fact_binding_service():
    from fact_binding_service import (
        FactBindingService,
    )
    return FactBindingService(memory_store)


@app.route(
    '/api/content-workflows/<content_id>/claims',
    methods=['POST'],
)
def create_content_claim_api(content_id):
    try:
        claim = (
            _fact_binding_service()
            .create_claim(
                content_id,
                request.json or {},
            )
        )
        return json_utf8_response(
            {
                "ok": True,
                "claim": claim,
            },
            201,
        )
    except ValueError as exc:
        code = str(exc)
        return json_utf8_response(
            {
                "ok": False,
                "error": code,
            },
            404
            if code == "CONTENT_WORKFLOW_NOT_FOUND"
            else 400,
        )


@app.route(
    '/api/content-workflows/<content_id>/claims',
    methods=['GET'],
)
def list_content_claims_api(content_id):
    version = request.args.get(
        "version"
    )

    try:
        items = (
            memory_store
            .list_content_claims(
                content_id,
                int(version)
                if version is not None
                else None,
            )
        )
        return json_utf8_response({
            "ok": True,
            "count": len(items),
            "claims": items,
        })
    except (
        ValueError,
        TypeError,
    ) as exc:
        return json_utf8_response(
            {
                "ok": False,
                "error": str(exc),
            },
            400,
        )


@app.route(
    '/api/content-claims/<claim_id>/facts',
    methods=['POST'],
)
def bind_fact_to_content_claim_api(claim_id):
    try:
        payload = request.json or {}
        result = (
            _fact_binding_service()
            .bind_fact(
                claim_id,
                payload.get("fact_id"),
                payload.get("fact_version"),
            )
        )
        return json_utf8_response(
            {
                "ok": True,
                "binding": result,
            },
            201,
        )
    except (
        ValueError,
        TypeError,
    ) as exc:
        code = str(exc)
        return json_utf8_response(
            {
                "ok": False,
                "error": code,
            },
            404
            if code
            in {
                "CONTENT_CLAIM_NOT_FOUND",
                "CONTENT_CLAIM_FACT_NOT_FOUND",
            }
            else 400,
        )


@app.route(
    '/api/content-claims/<claim_id>/ready',
    methods=['POST'],
)
def mark_content_claim_ready_api(claim_id):
    try:
        result = (
            _fact_binding_service()
            .mark_claim_ready(
                claim_id
            )
        )
        return json_utf8_response({
            "ok": True,
            "evidence": result,
        })
    except ValueError as exc:
        code = str(exc)
        return json_utf8_response(
            {
                "ok": False,
                "error": code,
            },
            404
            if code == "CONTENT_CLAIM_NOT_FOUND"
            else 400,
        )


@app.route(
    '/api/content-workflows/<content_id>/evidence',
    methods=['GET'],
)
def get_content_evidence_api(content_id):
    version = request.args.get(
        "version"
    )

    try:
        result = (
            _fact_binding_service()
            .evaluate_content(
                content_id,
                int(version)
                if version is not None
                else None,
            )
        )
        return json_utf8_response({
            "ok": True,
            "evidence": result,
        })
    except (
        ValueError,
        TypeError,
    ) as exc:
        code = str(exc)
        return json_utf8_response(
            {
                "ok": False,
                "error": code,
            },
            404
            if code == "CONTENT_WORKFLOW_NOT_FOUND"
            else 400,
        )


@app.route(
    '/api/content-workflows/<content_id>/evidence/prepare',
    methods=['POST'],
)
def prepare_content_evidence_api(content_id):
    try:
        payload = request.json or {}
        result = (
            _fact_binding_service()
            .prepare_for_qa(
                content_id,
                payload.get(
                    "version"
                ),
            )
        )
        return json_utf8_response({
            "ok": True,
            "evidence": result,
        })
    except (
        ValueError,
        TypeError,
    ) as exc:
        code = str(exc)
        return json_utf8_response(
            {
                "ok": False,
                "error": code,
            },
            404
            if code == "CONTENT_WORKFLOW_NOT_FOUND"
            else 400,
        )


# =========================================================
# Phase 2-L Audit / Recovery API
# =========================================================

def _workflow_audit_recovery_service():
    from workflow_audit_recovery_service import (
        WorkflowAuditRecoveryService,
    )
    return WorkflowAuditRecoveryService(
        memory_store
    )


@app.route(
    '/api/workflow-audit',
    methods=['GET'],
)
def list_workflow_audit_api():
    try:
        items = (
            _workflow_audit_recovery_service()
            .list_audits(
                campaign_id=request.args.get(
                    "campaign_id"
                ),
                entity_type=request.args.get(
                    "entity_type"
                ),
                entity_id=request.args.get(
                    "entity_id"
                ),
                severity=request.args.get(
                    "severity"
                ),
                limit=request.args.get(
                    "limit",
                    200,
                ),
            )
        )
        return json_utf8_response({
            "ok": True,
            "count": len(items),
            "events": items,
        })
    except (ValueError, TypeError) as exc:
        return json_utf8_response(
            {"ok": False, "error": str(exc)},
            400,
        )


@app.route(
    '/api/campaigns/<campaign_id>/integrity-scan',
    methods=['POST'],
)
def campaign_integrity_scan_api(campaign_id):
    try:
        result = (
            _workflow_audit_recovery_service()
            .scan_campaign_integrity(
                campaign_id
            )
        )
        return json_utf8_response({
            "ok": True,
            **result,
        })
    except ValueError as exc:
        code = str(exc)
        return json_utf8_response(
            {"ok": False, "error": code},
            404
            if code == "CAMPAIGN_NOT_FOUND"
            else 400,
        )


@app.route(
    '/api/campaigns/<campaign_id>/operational-history',
    methods=['GET'],
)
def campaign_operational_history_api(campaign_id):
    try:
        result = (
            _workflow_audit_recovery_service()
            .build_operational_history(
                campaign_id
            )
        )
        return json_utf8_response({
            "ok": True,
            **result,
        })
    except ValueError as exc:
        code = str(exc)
        return json_utf8_response(
            {"ok": False, "error": code},
            404
            if code == "CAMPAIGN_NOT_FOUND"
            else 400,
        )


@app.route(
    '/api/recovery/expired-claims',
    methods=['POST'],
)
def recover_expired_claims_api():
    payload = request.json or {}
    try:
        result = (
            _workflow_audit_recovery_service()
            .recover_expired_claims(
                now=payload.get("now"),
                actor=payload.get(
                    "actor",
                    "SYSTEM",
                ),
            )
        )
        return json_utf8_response({
            "ok": True,
            **result,
        })
    except (ValueError, TypeError) as exc:
        return json_utf8_response(
            {"ok": False, "error": str(exc)},
            400,
        )


@app.route(
    '/api/publish-queue/<queue_id>/recover',
    methods=['POST'],
)
def recover_failed_publish_queue_api(queue_id):
    payload = request.json or {}
    try:
        result = (
            _workflow_audit_recovery_service()
            .recover_failed_queue(
                queue_id,
                actor=payload.get(
                    "actor",
                    "SYSTEM",
                ),
                next_attempt_at=payload.get(
                    "next_attempt_at"
                ),
            )
        )
        return json_utf8_response({
            "ok": True,
            **result,
        })
    except ValueError as exc:
        code = str(exc)
        return json_utf8_response(
            {"ok": False, "error": code},
            404
            if code == "PUBLISH_QUEUE_NOT_FOUND"
            else 400,
        )


# =========================================================

# Phase 2-K Campaign Dashboard API

# =========================================================


def _campaign_dashboard_service():
    from campaign_dashboard_service import (
        CampaignDashboardService,
    )
    return CampaignDashboardService(
        memory_store
    )


@app.route(
    '/api/campaign-dashboard',
    methods=['GET'],
)
def campaign_dashboard_overview_api():
    try:
        result = (
            _campaign_dashboard_service()
            .build_overview(
                limit=request.args.get(
                    "limit",
                    100,
                )
            )
        )
        return json_utf8_response({
            "ok": True,
            **result,
        })
    except (ValueError, TypeError) as exc:
        return json_utf8_response(
            {"ok": False, "error": str(exc)},
            400,
        )


@app.route(
    '/api/campaign-dashboard/<campaign_id>',
    methods=['GET'],
)
def campaign_dashboard_detail_api(campaign_id):
    try:
        result = (
            _campaign_dashboard_service()
            .build_campaign_snapshot(
                campaign_id
            )
        )
        return json_utf8_response({
            "ok": True,
            **result,
        })
    except ValueError as exc:
        code = str(exc)
        return json_utf8_response(
            {"ok": False, "error": code},
            404
            if code == "CAMPAIGN_NOT_FOUND"
            else 400,
        )



# =========================================================
# Phase 3-K Publishing Dashboard API
# =========================================================

def _publishing_dashboard_service():
    from publishing_dashboard_service import (
        PublishingDashboardService,
    )
    return PublishingDashboardService(
        memory_store
    )


def _publishing_recovery_coordinator():
    from publishing_recovery_coordinator import (
        PublishingRecoveryCoordinator,
    )
    return PublishingRecoveryCoordinator(
        memory_store
    )


@app.route(
    '/api/publishing/dashboard',
    methods=['GET'],
)
def publishing_dashboard_api():
    try:
        result = (
            _publishing_dashboard_service()
            .build_dashboard(
                queue_limit=request.args.get(
                    "queue_limit",
                    200,
                ),
                receipt_limit=request.args.get(
                    "receipt_limit",
                    200,
                ),
                recovery_limit=request.args.get(
                    "recovery_limit",
                    200,
                ),
            )
        )
        return json_utf8_response({
            "ok": True,
            **result,
        })
    except (ValueError, TypeError) as exc:
        return json_utf8_response(
            {
                "ok": False,
                "error": str(exc),
            },
            400,
        )


@app.route(
    '/api/publishing/queue/<queue_id>/recover',
    methods=['POST'],
)
def publishing_manual_recovery_api(queue_id):
    payload = request.json or {}
    try:
        result = (
            _publishing_recovery_coordinator()
            .recover_failed(
                queue_id,
                approved_by=payload.get(
                    "approved_by"
                ),
                approval_note=payload.get(
                    "approval_note"
                ),
            )
        )
        return json_utf8_response({
            "ok": True,
            **result,
        })
    except ValueError as exc:
        code = str(exc)
        if code == "PUBLISH_QUEUE_NOT_FOUND":
            status_code = 404
        elif code == "PUBLISH_RECOVERY_CONFLICT":
            status_code = 409
        else:
            status_code = 400
        return json_utf8_response(
            {
                "ok": False,
                "error": code,
            },
            status_code,
        )


# =========================================================
# Phase 3-FINAL-A LIVE Publishing Safety Commands
# =========================================================

def _live_publish_confirm_service():
    import os
    from live_publish_confirm_service import LivePublishConfirmService
    return LivePublishConfirmService(
        memory_store,
        ttl_seconds=int(os.environ.get("LIVE_CONFIRM_TTL_SECONDS", "600") or 600),
    )


def _live_publishing_safety_service():
    from live_publishing_safety_service import LivePublishingSafetyService
    return LivePublishingSafetyService(memory_store)


def _publishing_reconciliation_service():
    from publishing_reconciliation_service import PublishingReconciliationService
    return PublishingReconciliationService(memory_store)


@app.route('/api/publishing/live-confirms', methods=['POST'])
def publishing_live_confirm_api():
    payload = request.json or {}
    try:
        confirm = _live_publish_confirm_service().create(
            queue_id=payload.get("queue_id"),
            approved_by=payload.get("approved_by"),
        )
        return json_utf8_response({"ok": True, "confirm": confirm}, 201)
    except ValueError as exc:
        code = str(exc)
        return json_utf8_response({"ok": False, "error": code}, 404 if code == "PUBLISH_QUEUE_NOT_FOUND" else 400)


@app.route('/api/publishing/providers/<channel>/credential-health', methods=['POST'])
def publishing_provider_credential_health_api(channel):
    payload = request.json or {}
    try:
        from publishing_execution_service import PublishingExecutionService
        from credential_health_service import CredentialHealthService
        import os

        channel_name = str(channel or "").strip().upper()
        result = PublishingExecutionService(memory_store).check_live_credential_health(
            channel_name,
            credential_ref=payload.get("credential_ref"),
            credential_metadata=payload.get("credential_metadata") or {},
        )
        if result.get("healthy") is True:
            status = "HEALTHY"
        elif str(result.get("failure_class", "")).upper() == "AUTH_FAILURE":
            status = "INVALID"
        else:
            status = "DEGRADED"
        safe_metadata = {
            key: result.get(key)
            for key in ("http_status", "provider_user_id", "failure_class", "safe_error_code")
            if result.get(key) not in (None, "")
        }
        health = CredentialHealthService(
            memory_store,
            ttl_seconds=int(os.environ.get("CREDENTIAL_HEALTH_TTL_SECONDS", "900") or 900),
        ).record_health(
            payload.get("credential_ref"),
            channel_name,
            status,
            safe_metadata=safe_metadata,
        )
        return json_utf8_response({"ok": True, "result": result, "health": health})
    except ValueError as exc:
        return json_utf8_response({"ok": False, "error": str(exc)}, 400)


@app.route('/api/publishing/providers/<channel>/promotion', methods=['POST'])
def publishing_provider_promotion_api(channel):
    payload = request.json or {}
    try:
        provider = _live_publishing_safety_service().set_activation(
            channel,
            payload.get("activation_state"),
            promoted_by=payload.get("promoted_by"),
            promotion_note=payload.get("promotion_note", ""),
            canary_targets=payload.get("canary_targets") or [],
        )
        return json_utf8_response({"ok": True, "provider": provider})
    except ValueError as exc:
        return json_utf8_response({"ok": False, "error": str(exc)}, 400)


@app.route('/api/publishing/queue/<queue_id>/reconcile-delivered', methods=['POST'])
def publishing_reconcile_delivered_api(queue_id):
    payload = request.json or {}
    try:
        result = _publishing_reconciliation_service().resolve_delivered(
            queue_id,
            resolved_by=payload.get("resolved_by"),
            resolution_note=payload.get("resolution_note"),
            provider_reference=payload.get("provider_reference"),
        )
        return json_utf8_response({"ok": True, **result})
    except ValueError as exc:
        code = str(exc)
        return json_utf8_response({"ok": False, "error": code}, 404 if code == "PUBLISH_QUEUE_NOT_FOUND" else 400)


@app.route('/api/publishing/queue/<queue_id>/reconcile-not-delivered', methods=['POST'])
def publishing_reconcile_not_delivered_api(queue_id):
    payload = request.json or {}
    try:
        result = _publishing_reconciliation_service().resolve_not_delivered(
            queue_id,
            resolved_by=payload.get("resolved_by"),
            resolution_note=payload.get("resolution_note"),
        )
        return json_utf8_response({"ok": True, **result})
    except ValueError as exc:
        code = str(exc)
        return json_utf8_response({"ok": False, "error": code}, 404 if code == "PUBLISH_QUEUE_NOT_FOUND" else 400)


# =========================================================
# Phase 2-J Scheduling / Queue API
# =========================================================

def _publish_queue_service():
    from publish_queue_service import (
        PublishQueueService,
    )
    return PublishQueueService(
        memory_store
    )


@app.route(
    '/api/publisher-jobs/<job_id>/queue',
    methods=['POST'],
)
def enqueue_publisher_job_api(job_id):
    try:
        item = (
            _publish_queue_service()
            .enqueue(
                job_id,
                request.json or {},
            )
        )
        return json_utf8_response(
            {"ok": True, "queue": item},
            201,
        )
    except (ValueError, TypeError) as exc:
        code = str(exc)
        return json_utf8_response(
            {"ok": False, "error": code},
            404
            if code == "PUBLISHER_JOB_NOT_FOUND"
            else 400,
        )


@app.route(
    '/api/publish-queue',
    methods=['GET'],
)
def list_publish_queue_api():
    try:
        items = (
            _publish_queue_service()
            .list_items(
                status=request.args.get(
                    "status"
                ),
                limit=request.args.get(
                    "limit",
                    100,
                ),
            )
        )
        return json_utf8_response({
            "ok": True,
            "count": len(items),
            "queue": items,
        })
    except (ValueError, TypeError) as exc:
        return json_utf8_response(
            {"ok": False, "error": str(exc)},
            400,
        )


@app.route(
    '/api/publish-queue/due',
    methods=['GET'],
)
def list_due_publish_queue_api():
    try:
        items = (
            _publish_queue_service()
            .list_due(
                now=request.args.get("now"),
                limit=request.args.get(
                    "limit",
                    100,
                ),
            )
        )
        return json_utf8_response({
            "ok": True,
            "count": len(items),
            "queue": items,
        })
    except (ValueError, TypeError) as exc:
        return json_utf8_response(
            {"ok": False, "error": str(exc)},
            400,
        )


@app.route(
    '/api/publish-queue/claim-next',
    methods=['POST'],
)
def claim_next_publish_queue_api():
    payload = request.json or {}
    try:
        item = (
            _publish_queue_service()
            .claim_next(
                worker_id=payload.get(
                    "worker_id",
                    "10",
                ),
                now=payload.get("now"),
                lease_seconds=payload.get(
                    "lease_seconds",
                    300,
                ),
            )
        )
        return json_utf8_response({
            "ok": True,
            "queue": item,
        })
    except (ValueError, TypeError) as exc:
        return json_utf8_response(
            {"ok": False, "error": str(exc)},
            400,
        )


@app.route(
    '/api/publish-queue/<queue_id>/complete',
    methods=['POST'],
)
def complete_publish_queue_claim_api(queue_id):
    payload = request.json or {}
    try:
        item = (
            _publish_queue_service()
            .complete_claim(
                queue_id,
                payload.get(
                    "claim_token",
                    "",
                ),
                success=payload.get(
                    "success",
                    False,
                ),
                error=payload.get(
                    "error",
                    "",
                ),
                retry_delay_seconds=payload.get(
                    "retry_delay_seconds",
                    300,
                ),
                now=payload.get("now"),
            )
        )
        return json_utf8_response({
            "ok": True,
            "queue": item,
        })
    except (ValueError, TypeError) as exc:
        code = str(exc)
        return json_utf8_response(
            {"ok": False, "error": code},
            404
            if code == "PUBLISH_QUEUE_NOT_FOUND"
            else 400,
        )


@app.route(
    '/api/publish-queue/<queue_id>/cancel',
    methods=['POST'],
)
def cancel_publish_queue_api(queue_id):
    payload = request.json or {}
    try:
        item = (
            _publish_queue_service()
            .cancel(
                queue_id,
                payload.get(
                    "reason",
                    "",
                ),
            )
        )
        return json_utf8_response({
            "ok": True,
            "queue": item,
        })
    except ValueError as exc:
        code = str(exc)
        return json_utf8_response(
            {"ok": False, "error": code},
            404
            if code == "PUBLISH_QUEUE_NOT_FOUND"
            else 400,
        )


# =========================================================
# Phase 2-I Publisher Job Model API
# =========================================================

def _publisher_job_service():
    from publisher_job_service import (
        PublisherJobService,
    )
    return PublisherJobService(
        memory_store
    )


@app.route(
    '/api/ceo-approvals/<approval_id>/publisher-jobs',
    methods=['POST'],
)
def create_publisher_job_api(approval_id):
    try:
        job = (
            _publisher_job_service()
            .create_job(
                approval_id,
                request.json or {},
            )
        )
        return json_utf8_response(
            {"ok": True, "job": job},
            201,
        )
    except (ValueError, TypeError) as exc:
        code = str(exc)
        return json_utf8_response(
            {"ok": False, "error": code},
            404
            if code in {
                "CEO_APPROVAL_NOT_FOUND",
                "CONTENT_WORKFLOW_NOT_FOUND",
                "CONTENT_VERSION_NOT_FOUND",
                "ASSET_NOT_FOUND",
            }
            else 400,
        )


@app.route(
    '/api/publisher-jobs/<job_id>',
    methods=['GET'],
)
def get_publisher_job_api(job_id):
    job = (
        _publisher_job_service()
        .get_job(job_id)
    )
    if job is None:
        return json_utf8_response(
            {
                "ok": False,
                "error": "PUBLISHER_JOB_NOT_FOUND",
            },
            404,
        )
    return json_utf8_response(
        {"ok": True, "job": job}
    )


@app.route(
    '/api/publisher-jobs',
    methods=['GET'],
)
def list_publisher_jobs_api():
    try:
        items = (
            _publisher_job_service()
            .list_jobs(
                content_id=request.args.get(
                    "content_id"
                ),
                status=request.args.get(
                    "status"
                ),
                channel=request.args.get(
                    "channel"
                ),
                limit=request.args.get(
                    "limit",
                    100,
                ),
            )
        )
        return json_utf8_response({
            "ok": True,
            "count": len(items),
            "jobs": items,
        })
    except (ValueError, TypeError) as exc:
        return json_utf8_response(
            {"ok": False, "error": str(exc)},
            400,
        )


@app.route(
    '/api/publisher-jobs/<job_id>/validate',
    methods=['GET'],
)
def validate_publisher_job_api(job_id):
    try:
        result = (
            _publisher_job_service()
            .validate_job(job_id)
        )
        return json_utf8_response({
            "ok": True,
            **result,
        })
    except ValueError as exc:
        code = str(exc)
        return json_utf8_response(
            {"ok": False, "error": code},
            404
            if code == "PUBLISHER_JOB_NOT_FOUND"
            else 400,
        )


@app.route(
    '/api/publisher-jobs/<job_id>/preview-ready',
    methods=['POST'],
)
def preview_ready_publisher_job_api(job_id):
    try:
        job = (
            _publisher_job_service()
            .mark_preview_ready(job_id)
        )
        return json_utf8_response({
            "ok": True,
            "job": job,
        })
    except ValueError as exc:
        code = str(exc)
        return json_utf8_response(
            {"ok": False, "error": code},
            404
            if code == "PUBLISHER_JOB_NOT_FOUND"
            else 400,
        )


@app.route(
    '/api/publisher-jobs/<job_id>/cancel',
    methods=['POST'],
)
def cancel_publisher_job_api(job_id):
    try:
        payload = request.json or {}
        job = (
            _publisher_job_service()
            .cancel_job(
                job_id,
                payload.get("reason", ""),
            )
        )
        return json_utf8_response({
            "ok": True,
            "job": job,
        })
    except ValueError as exc:
        code = str(exc)
        return json_utf8_response(
            {"ok": False, "error": code},
            404
            if code == "PUBLISHER_JOB_NOT_FOUND"
            else 400,
        )


# =========================================================
# Phase 2-H CEO Approval Workflow API
# =========================================================

def _ceo_approval_service():
    from ceo_approval_service import (
        CEOApprovalService,
    )
    return CEOApprovalService(
        memory_store
    )


@app.route(
    '/api/qa-reviews/<review_id>/ceo-approvals',
    methods=['POST'],
)
def create_ceo_approval_api(review_id):
    try:
        approval = (
            _ceo_approval_service()
            .create_approval(
                review_id,
                request.json or {},
            )
        )
        return json_utf8_response(
            {"ok": True, "approval": approval},
            201,
        )
    except (ValueError, TypeError) as exc:
        code = str(exc)
        return json_utf8_response(
            {"ok": False, "error": code},
            404
            if code == "QA_REVIEW_NOT_FOUND"
            else 400,
        )


@app.route(
    '/api/ceo-approvals/<approval_id>',
    methods=['GET'],
)
def get_ceo_approval_api(approval_id):
    approval = (
        _ceo_approval_service()
        .get_approval(approval_id)
    )
    if approval is None:
        return json_utf8_response(
            {
                "ok": False,
                "error": "CEO_APPROVAL_NOT_FOUND",
            },
            404,
        )
    return json_utf8_response(
        {"ok": True, "approval": approval}
    )


@app.route(
    '/api/ceo-approvals/<approval_id>/approve',
    methods=['POST'],
)
def approve_ceo_approval_api(approval_id):
    payload = request.json or {}
    try:
        approval = (
            _ceo_approval_service()
            .decide(
                approval_id,
                approved=True,
                note=payload.get("note", ""),
                actor=payload.get("actor", "CEO"),
            )
        )
        return json_utf8_response({
            "ok": True,
            "approval": approval,
        })
    except (ValueError, TypeError) as exc:
        code = str(exc)
        return json_utf8_response(
            {"ok": False, "error": code},
            404
            if code == "CEO_APPROVAL_NOT_FOUND"
            else 400,
        )


@app.route(
    '/api/ceo-approvals/<approval_id>/reject',
    methods=['POST'],
)
def reject_ceo_approval_api(approval_id):
    payload = request.json or {}
    try:
        approval = (
            _ceo_approval_service()
            .decide(
                approval_id,
                approved=False,
                note=payload.get("note", ""),
                actor=payload.get("actor", "CEO"),
            )
        )
        return json_utf8_response({
            "ok": True,
            "approval": approval,
        })
    except (ValueError, TypeError) as exc:
        code = str(exc)
        return json_utf8_response(
            {"ok": False, "error": code},
            404
            if code == "CEO_APPROVAL_NOT_FOUND"
            else 400,
        )


@app.route(
    '/api/ceo-approvals/<approval_id>/revoke',
    methods=['POST'],
)
def revoke_ceo_approval_api(approval_id):
    payload = request.json or {}
    try:
        approval = (
            _ceo_approval_service()
            .revoke(
                approval_id,
                note=payload.get("note", ""),
                actor=payload.get("actor", "CEO"),
            )
        )
        return json_utf8_response({
            "ok": True,
            "approval": approval,
        })
    except (ValueError, TypeError) as exc:
        code = str(exc)
        return json_utf8_response(
            {"ok": False, "error": code},
            404
            if code == "CEO_APPROVAL_NOT_FOUND"
            else 400,
        )


@app.route(
    '/api/content-workflows/<content_id>/ceo-approvals',
    methods=['GET'],
)
def list_ceo_approvals_api(content_id):
    try:
        version = request.args.get("version")
        items = (
            _ceo_approval_service()
            .list_approvals(
                content_id,
                int(version)
                if version is not None
                else None,
                request.args.get("status"),
            )
        )
        return json_utf8_response({
            "ok": True,
            "count": len(items),
            "approvals": items,
        })
    except (ValueError, TypeError) as exc:
        return json_utf8_response(
            {"ok": False, "error": str(exc)},
            400,
        )


@app.route(
    '/api/content-workflows/<content_id>/ceo-approvals/latest',
    methods=['GET'],
)
def latest_ceo_approval_api(content_id):
    approval = (
        _ceo_approval_service()
        .latest_approval(content_id)
    )
    if approval is None:
        return json_utf8_response(
            {
                "ok": False,
                "error": "CEO_APPROVAL_NOT_FOUND",
            },
            404,
        )
    return json_utf8_response(
        {"ok": True, "approval": approval}
    )


@app.route(
    '/api/content-workflows/<content_id>/publish-authorization',
    methods=['GET'],
)
def get_publish_authorization_api(content_id):
    try:
        version = request.args.get("version")
        result = (
            _ceo_approval_service()
            .get_publish_authorization(
                content_id,
                int(version)
                if version is not None
                else None,
            )
        )
        return json_utf8_response({
            "ok": True,
            **result,
        })
    except (ValueError, TypeError) as exc:
        code = str(exc)
        return json_utf8_response(
            {"ok": False, "error": code},
            404
            if code == "CONTENT_WORKFLOW_NOT_FOUND"
            else 400,
        )


# =========================================================
# Phase 2-G QA Production Workflow API
# =========================================================

def _qa_agent_executor(prompt):
    return bridge.chat_with_agent("09", prompt)


def _qa_production_service():
    from qa_production_service import (
        QAProductionService,
    )
    return QAProductionService(
        memory_store,
        agent_executor=_qa_agent_executor,
    )


@app.route(
    '/api/content-workflows/<content_id>/qa-reviews',
    methods=['POST'],
)
def create_qa_review_api(content_id):
    try:
        review = (
            _qa_production_service()
            .create_review(
                content_id,
                request.json or {},
            )
        )
        return json_utf8_response(
            {"ok": True, "review": review},
            201,
        )
    except (ValueError, TypeError) as exc:
        code = str(exc)
        return json_utf8_response(
            {"ok": False, "error": code},
            404
            if code
            in {
                "CONTENT_WORKFLOW_NOT_FOUND",
                "CONTENT_VERSION_NOT_FOUND",
            }
            else 400,
        )


@app.route(
    '/api/qa-reviews/<review_id>',
    methods=['GET'],
)
def get_qa_review_api(review_id):
    review = (
        _qa_production_service()
        .get_review(review_id)
    )
    if review is None:
        return json_utf8_response(
            {"ok": False, "error": "QA_REVIEW_NOT_FOUND"},
            404,
        )
    return json_utf8_response(
        {"ok": True, "review": review}
    )


@app.route(
    '/api/content-workflows/<content_id>/qa-reviews',
    methods=['GET'],
)
def list_qa_reviews_api(content_id):
    version = request.args.get("version")
    try:
        reviews = (
            _qa_production_service()
            .list_reviews(
                content_id,
                int(version)
                if version is not None
                else None,
            )
        )
        return json_utf8_response({
            "ok": True,
            "count": len(reviews),
            "reviews": reviews,
        })
    except (ValueError, TypeError) as exc:
        return json_utf8_response(
            {"ok": False, "error": str(exc)},
            400,
        )


@app.route(
    '/api/content-workflows/<content_id>/qa-reviews/latest',
    methods=['GET'],
)
def latest_qa_review_api(content_id):
    review = (
        _qa_production_service()
        .latest_review(content_id)
    )
    if review is None:
        return json_utf8_response(
            {"ok": False, "error": "QA_REVIEW_NOT_FOUND"},
            404,
        )
    return json_utf8_response(
        {"ok": True, "review": review}
    )


@app.route(
    '/api/qa-reviews/<review_id>/run',
    methods=['POST'],
)
def run_qa_review_api(review_id):
    try:
        review = (
            _qa_production_service()
            .run_review(review_id)
        )
        return json_utf8_response({
            "ok": True,
            "review": review,
        })
    except (ValueError, TypeError) as exc:
        code = str(exc)
        return json_utf8_response(
            {"ok": False, "error": code},
            404
            if code == "QA_REVIEW_NOT_FOUND"
            else 400,
        )


@app.route(
    '/api/content-workflows/<content_id>/revision-requests',
    methods=['GET'],
)
def list_revision_requests_api(content_id):
    try:
        items = (
            _qa_production_service()
            .list_revision_requests(
                content_id,
                request.args.get("status"),
            )
        )
        return json_utf8_response({
            "ok": True,
            "count": len(items),
            "revision_requests": items,
        })
    except ValueError as exc:
        return json_utf8_response(
            {"ok": False, "error": str(exc)},
            400,
        )


# =========================================================
# Phase 2-D Content Production Workflow API
# =========================================================

def _content_production_service():
    from content_production_service import (
        ContentProductionService,
    )
    return ContentProductionService(memory_store)


@app.route(
    '/api/campaigns/<campaign_id>/content-workflows',
    methods=['POST'],
)
def create_content_workflow_api(campaign_id):
    try:
        payload = request.json or {}
        result = (
            _content_production_service()
            .provision_from_ready_brief(
                campaign_id,
                payload.get("brief_id"),
                payload,
            )
        )
        return json_utf8_response(
            {"ok": True, **result},
            201,
        )
    except ValueError as exc:
        code = str(exc)
        return json_utf8_response(
            {"ok": False, "error": code},
            404
            if code in {
                "CAMPAIGN_NOT_FOUND",
                "CAMPAIGN_BRIEF_NOT_FOUND",
            }
            else 400,
        )


@app.route(
    '/api/campaigns/<campaign_id>/content-workflows',
    methods=['GET'],
)
def list_content_workflows_api(campaign_id):
    try:
        limit = parse_connector_limit(
            request.args.get("limit"),
            default=100,
            maximum=1000,
        )
        items = memory_store.list_content_workflows(
            campaign_id=campaign_id,
            workflow_status=request.args.get("status"),
            limit=limit,
        )
        return json_utf8_response({
            "ok": True,
            "count": len(items),
            "content_workflows": items,
        })
    except ValueError as exc:
        return json_utf8_response(
            {"ok": False, "error": str(exc)},
            400,
        )


@app.route(
    '/api/content-workflows/<content_id>',
    methods=['GET'],
)
def get_content_workflow_api(content_id):
    try:
        snapshot = (
            _content_production_service()
            .get_snapshot(content_id)
        )
        return json_utf8_response({
            "ok": True,
            **snapshot,
        })
    except ValueError as exc:
        code = str(exc)
        return json_utf8_response(
            {"ok": False, "error": code},
            404
            if code == "CONTENT_WORKFLOW_NOT_FOUND"
            else 400,
        )


@app.route(
    '/api/content-workflows/<content_id>/sync',
    methods=['POST'],
)
def sync_content_workflow_api(content_id):
    try:
        workflow = (
            _content_production_service()
            .sync_from_tasks(content_id)
        )
        return json_utf8_response({
            "ok": True,
            "workflow": workflow,
        })
    except ValueError as exc:
        code = str(exc)
        return json_utf8_response(
            {"ok": False, "error": code},
            404
            if code == "CONTENT_WORKFLOW_NOT_FOUND"
            else 400,
        )


# =========================================================
# Phase 2-B Agent Workflow Orchestrator API
# =========================================================

def _campaign_workflow_orchestrator():
    from campaign_workflow_orchestrator import (
        CampaignWorkflowOrchestrator,
    )

    return CampaignWorkflowOrchestrator(
        memory_store,
        lambda agent_id, prompt:
            bridge.chat_with_agent(
                agent_id,
                prompt,
            ),
    )


@app.route(
    '/api/campaigns/<campaign_id>/workflow',
    methods=['GET'],
)
def get_campaign_workflow_api(campaign_id):
    try:
        snapshot = (
            _campaign_workflow_orchestrator()
            .get_snapshot(campaign_id)
        )
        return json_utf8_response({
            "ok": True,
            "workflow": snapshot,
        })
    except ValueError as exc:
        code = str(exc)
        return json_utf8_response(
            {"ok": False, "error": code},
            404 if code == "CAMPAIGN_NOT_FOUND" else 400,
        )


@app.route(
    '/api/campaigns/<campaign_id>/workflow/start',
    methods=['POST'],
)
def start_campaign_workflow_api(campaign_id):
    try:
        snapshot = (
            _campaign_workflow_orchestrator()
            .start_campaign(campaign_id)
        )
        return json_utf8_response({
            "ok": True,
            "workflow": snapshot,
        })
    except ValueError as exc:
        code = str(exc)
        return json_utf8_response(
            {"ok": False, "error": code},
            404 if code == "CAMPAIGN_NOT_FOUND" else 400,
        )


@app.route(
    '/api/campaigns/<campaign_id>/workflow/refresh',
    methods=['POST'],
)
def refresh_campaign_workflow_api(campaign_id):
    try:
        snapshot = (
            _campaign_workflow_orchestrator()
            .refresh_campaign(campaign_id)
        )
        return json_utf8_response({
            "ok": True,
            "workflow": snapshot,
        })
    except ValueError as exc:
        code = str(exc)
        return json_utf8_response(
            {"ok": False, "error": code},
            404 if code == "CAMPAIGN_NOT_FOUND" else 400,
        )


@app.route(
    '/api/campaigns/<campaign_id>/workflow/run-next',
    methods=['POST'],
)
def run_next_campaign_workflow_api(campaign_id):
    try:
        result = (
            _campaign_workflow_orchestrator()
            .run_next(campaign_id)
        )
        return json_utf8_response({
            "ok": result.get("ok", False),
            "result": result,
        })
    except ValueError as exc:
        code = str(exc)
        return json_utf8_response(
            {"ok": False, "error": code},
            404 if code == "CAMPAIGN_NOT_FOUND" else 400,
        )


@app.route(
    '/api/campaigns/<campaign_id>/workflow/run',
    methods=['POST'],
)
def run_campaign_workflow_api(campaign_id):
    try:
        payload = request.json or {}
        result = (
            _campaign_workflow_orchestrator()
            .run_until_wait(
                campaign_id,
                max_steps=payload.get(
                    "max_steps",
                    20,
                ),
            )
        )
        return json_utf8_response({
            "ok": result.get("ok", False),
            "result": result,
        })
    except (ValueError, TypeError) as exc:
        code = str(exc)
        return json_utf8_response(
            {"ok": False, "error": code},
            404 if code == "CAMPAIGN_NOT_FOUND" else 400,
        )


@app.route('/api/memory/clear', methods=['POST'])
def reset_memory():
    msg = clear_memory_logs()
    return json_utf8_response({'message': msg, 'status': 'success'})

if __name__ == '__main__':
    import os

    from dotenv import load_dotenv

    load_dotenv(
        dotenv_path=".env"
    )

    # -----------------------------------------------------
    # Phase 1-M-9
    # Flask debug reloader safety
    #
    # debug=True starts a parent reloader process and
    # a child application process.
    #
    # Background scheduler must start only in the child.
    # -----------------------------------------------------

    is_reloader_child = (
        os.environ.get(
            "WERKZEUG_RUN_MAIN"
        )
        == "true"
    )

    if is_reloader_child:

        from connectors.runtime_lifecycle import (
            startup_runtime,
        )

        runtime_start = (
            startup_runtime()
        )

        print(
            "[PRODUCTION_RUNTIME_STARTUP]",
            runtime_start
        )

    else:
        print(
            "[PRODUCTION_RUNTIME_GUARD]"
            " reloader_parent_skip=True"
        )

    from app_config import (
        get_app_config,
    )

    app_config = (
        get_app_config()
    )

    app.config[
        "TESTING"
    ] = app_config[
        "testing"
    ]

    app.run(
        host=app_config[
            "host"
        ],
        port=app_config[
            "port"
        ],
        debug=app_config[
            "debug"
        ],
        threaded=True,
    )

# =========================================================
# Phase 4-A Semi-Autonomous Marketing Operation API
# =========================================================
def _phase4a_services():
    from campaign_operations_store import CampaignOperationsStore
    from campaign_brief_service import CampaignBriefService
    from campaign_approval_service import CampaignApprovalService
    from campaign_workflow_orchestrator import CampaignWorkflowOrchestrator
    from campaign_dashboard_service import CampaignDashboardService
    ops = CampaignOperationsStore(memory_store)
    brief = CampaignBriefService(memory_store)
    approvals = CampaignApprovalService(ops)
    orch = CampaignWorkflowOrchestrator(memory_store, bridge.chat_with_agent, ops_store=ops)
    dash = CampaignDashboardService(memory_store)
    return ops, brief, approvals, orch, dash


def _phase4a_cmo_structurer(instruction):
    prompt = (
        "Return JSON only with keys title, objective, target_audience, key_message, channels, "
        "recommended_agent_ids, priority. External channels are MOCK/SIMULATED only.\n"
        f"CEO instruction: {instruction}"
    )
    raw = bridge.chat_with_agent('01', prompt)
    if isinstance(raw, dict):
        return raw
    text = str(raw or '').strip()
    if text.startswith('```'):
        text = text.strip('`')
        if text.lower().startswith('json'):
            text = text[4:].strip()
    try:
        data = json.loads(text)
    except Exception as exc:
        raise ValueError('CMO_BRIEF_JSON_REQUIRED') from exc
    if not isinstance(data, dict):
        raise ValueError('CMO_BRIEF_OUTPUT_INVALID')
    return data


@app.route('/api/phase4a/campaigns', methods=['POST'])
def phase4a_create_campaign_api():
    try:
        payload = request.get_json(silent=True) or {}
        instruction = str(payload.get('instruction', '')).strip()
        ops, brief, _, _, _ = _phase4a_services()
        result = brief.create_from_ceo_instruction(instruction, _phase4a_cmo_structurer, ops_store=ops)
        return json_utf8_response({'ok': True, **result})
    except ValueError as exc:
        return json_utf8_response({'ok': False, 'error': str(exc)}, 400)


@app.route('/api/phase4a/campaigns/<campaign_id>/brief-approve', methods=['POST'])
def phase4a_approve_brief_api(campaign_id):
    try:
        _, _, approvals, orch, _ = _phase4a_services()
        row = approvals.approve_brief(campaign_id, 'CEO', (request.get_json(silent=True) or {}).get('note',''))
        brief = memory_store.get_latest_campaign_brief(campaign_id, status='READY')
        tasks = orch.plan_phase4a_tasks(campaign_id, brief)
        return json_utf8_response({'ok': True, 'approval': row, 'tasks': tasks})
    except ValueError as exc:
        return json_utf8_response({'ok': False, 'error': str(exc)}, 400)


@app.route('/api/phase4a/campaigns/<campaign_id>/start', methods=['POST'])
def phase4a_start_api(campaign_id):
    try:
        *_, orch, _ = _phase4a_services()
        return json_utf8_response({'ok': True, 'workflow': orch.start_phase4a(campaign_id)})
    except ValueError as exc:
        return json_utf8_response({'ok': False, 'error': str(exc)}, 400)


@app.route('/api/phase4a/campaigns/<campaign_id>/run', methods=['POST'])
def phase4a_run_api(campaign_id):
    try:
        *_, orch, _ = _phase4a_services()
        return json_utf8_response({'ok': True, 'result': orch.run_phase4a_available(campaign_id)})
    except ValueError as exc:
        return json_utf8_response({'ok': False, 'error': str(exc)}, 400)


@app.route('/api/phase4a/campaigns/<campaign_id>/qa/process', methods=['POST'])
def phase4a_qa_process_api(campaign_id):
    try:
        from campaign_qa_service import CampaignQaService
        ops, _, _, orch, _ = _phase4a_services()
        return json_utf8_response({'ok': True, 'qa': CampaignQaService(memory_store, ops, orch).process_latest(campaign_id)})
    except ValueError as exc:
        return json_utf8_response({'ok': False, 'error': str(exc)}, 400)


@app.route('/api/phase4a/campaigns/<campaign_id>/final-approve', methods=['POST'])
def phase4a_final_approve_api(campaign_id):
    try:
        _, _, approvals, _, _ = _phase4a_services()
        row = approvals.approve_final_publish(campaign_id, 'CEO', (request.get_json(silent=True) or {}).get('note',''))
        return json_utf8_response({'ok': True, 'approval': row})
    except ValueError as exc:
        return json_utf8_response({'ok': False, 'error': str(exc)}, 400)


@app.route('/api/phase4a/campaigns/<campaign_id>/mock-publish', methods=['POST'])
def phase4a_mock_publish_api(campaign_id):
    try:
        from campaign_mock_publish_service import CampaignMockPublishService
        ops, _, approvals, _, _ = _phase4a_services()
        payload=request.get_json(silent=True) or {}
        receipt=CampaignMockPublishService(memory_store,ops,approvals).publish(campaign_id,channel=payload.get('channel','GENERIC'),execution_mode='NO_NETWORK')
        return json_utf8_response({'ok':True,'receipt':receipt})
    except ValueError as exc:
        return json_utf8_response({'ok':False,'error':str(exc)},400)


@app.route('/api/phase4a/campaigns/<campaign_id>/summary', methods=['POST','GET'])
def phase4a_summary_api(campaign_id):
    try:
        from campaign_summary_service import CampaignSummaryService
        ops, _, _, _, _ = _phase4a_services()
        service=CampaignSummaryService(memory_store,ops)
        if request.method=='POST':
            summary=service.generate(campaign_id,(request.get_json(silent=True) or {}).get('final_status','COMPLETED'))
        else:
            summary=ops.get_latest_summary(campaign_id)
        return json_utf8_response({'ok':True,'summary':summary})
    except ValueError as exc:
        return json_utf8_response({'ok':False,'error':str(exc)},400)


@app.route('/api/phase4a/campaigns/<campaign_id>/operations', methods=['GET'])
def phase4a_operations_api(campaign_id):
    try:
        ops, _, _, _, dash = _phase4a_services()
        return json_utf8_response({'ok':True,'operations':dash.build_phase4a_snapshot(campaign_id,ops_store=ops)})
    except ValueError as exc:
        return json_utf8_response({'ok':False,'error':str(exc)},404)


@app.route('/api/phase4a/action-required', methods=['GET'])
def phase4a_action_required_api():
    ops, _, _, _, _ = _phase4a_services()
    return json_utf8_response({'ok':True,'items':ops.list_escalations(open_only=True)})


@app.route('/api/phase4a/campaigns/<campaign_id>/<action>', methods=['POST'])
def phase4a_control_api(campaign_id, action):
    try:
        *_, orch, _ = _phase4a_services()
        actions={'pause':orch.pause_phase4a,'resume':orch.resume_phase4a,'cancel':orch.cancel_phase4a}
        if action not in actions: raise ValueError('PHASE4A_CONTROL_ACTION_INVALID')
        row=actions[action](campaign_id,'CEO')
        return json_utf8_response({'ok':True,'operation':row})
    except ValueError as exc:
        return json_utf8_response({'ok':False,'error':str(exc)},400)
