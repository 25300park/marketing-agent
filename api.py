# -*- coding: utf-8 -*-
import os
import hmac
import sys
import json

os.environ['PYTHONUTF8'] = '1'
os.environ['PYTHONIOENCODING'] = 'utf-8'

from flask import Flask, request, Response, render_template, session, redirect, url_for
from gemini_bridge import (
    GeminiAgentBridge,
    get_memory_logs,
    clear_memory_logs,
    build_observability_snapshot,
    get_connector_health_metrics
)

from memory_store import memory_store


from phase21_api import register_phase21_routes
app = Flask(
    __name__,
    template_folder='.',
    static_folder='public',
    static_url_path='/assets',
)
# R7L_MVP_LOGIN_GATE_SESSION_CONFIG
app.secret_key = os.environ.get("MARKETING_SESSION_SECRET", "")
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SECURE=True,
    SESSION_COOKIE_SAMESITE="Lax",
)

register_phase21_routes(app)

from security_hardening import (
    apply_security_headers,
)

@app.after_request
def apply_production_security_headers(response):
    return apply_security_headers(response)
bridge = GeminiAgentBridge()

from executive_decision_api import register_executive_decision_routes
register_executive_decision_routes(app)
from phase8_3_final_gate_api import register_phase8_3_final_gate_routes
register_phase8_3_final_gate_routes(app)

def json_utf8_response(data_dict, status_code=200):
    """ASCII 변환 과정을 거치지 않는 UTF-8 전용 JSON Response"""
    json_str = json.dumps(data_dict, ensure_ascii=False)
    return Response(json_str, status=status_code, mimetype='application/json; charset=utf-8')


# =========================================================
# MVP-2A: API authentication boundary
# Reuses the existing Marketing login session (session["marketing_authenticated"]).
# Route inventory (396 routes): every /api/* route is operator-only (390). Public by design:
# "/", "/login", "/logout" (own handling), "/health/live", "/health/ready" (platform probes)
# and "/assets/*" (static css/fonts). The app has no inbound webhook/OAuth-callback routes;
# if one is ever added, list its exact path in MARKETING_PUBLIC_API_PATHS.
# =========================================================
MARKETING_PUBLIC_API_PATHS = frozenset()


@app.before_request
def require_marketing_api_session():
    path = request.path or ""
    if not (path == "/api" or path.startswith("/api/")):
        return None
    if path in MARKETING_PUBLIC_API_PATHS:
        return None
    if session.get("marketing_authenticated") is True:
        return None
    return json_utf8_response(
        {
            "ok": False,
            "error": {
                "code": "AUTH_REQUIRED",
                "message": "Authentication required.",
            },
        },
        401,
    )


from flask.testing import FlaskClient


class MarketingTestClient(FlaskClient):
    """Test-only seam (never used while serving): Flask test clients start logged in,
    so existing in-process API tests keep working. Pass marketing_anonymous=True for a
    client without a session."""

    def __init__(self, *args, marketing_anonymous=False, **kwargs):
        super().__init__(*args, **kwargs)
        if marketing_anonymous:
            return
        if not self.application.secret_key:
            self.application.secret_key = "test-client-secret-not-for-production"
        with self.session_transaction() as sess:
            sess["marketing_authenticated"] = True
            sess["marketing_username"] = "test-client"


app.test_client_class = MarketingTestClient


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
    # R7L_MVP_LOGIN_GATE_ROOT
    if not session.get("marketing_authenticated"):
        return redirect(url_for("marketing_login"))
    return render_template('workspace.html')


@app.route('/login', methods=['GET', 'POST'])
def marketing_login():
    expected_username = os.environ.get("MARKETING_ADMIN_USERNAME", "")
    expected_password = os.environ.get("MARKETING_ADMIN_PASSWORD", "")
    session_secret = os.environ.get("MARKETING_SESSION_SECRET", "")

    if not expected_username or not expected_password or not session_secret:
        return render_template(
            'login.html',
            login_error="LOGIN_CONFIGURATION_MISSING",
        ), 503

    if request.method == 'GET':
        if session.get("marketing_authenticated"):
            return redirect(url_for("index"))
        return render_template('login.html', login_error="")

    username = str(request.form.get("username", "") or "")
    password = str(request.form.get("password", "") or "")

    if not (
        hmac.compare_digest(username, expected_username)
        and hmac.compare_digest(password, expected_password)
    ):
        return render_template(
            'login.html',
            login_error="INVALID_CREDENTIALS",
        ), 401

    session.clear()
    session["marketing_authenticated"] = True
    session["marketing_username"] = expected_username
    return redirect(url_for("index"))


@app.route('/logout', methods=['POST'])
def marketing_logout():
    session.clear()
    return redirect(url_for("marketing_login"))


@app.route('/api/chat', methods=['POST'])
def chat():
    data = request.json or {}
    agent_id = str(data.get('agent_id', '01')).zfill(2)
    message = str(data.get('message', '')).strip()

    if not message:
        return json_utf8_response({'reply': '지시사항이 입력되지 않았습니다.', 'status': 'error'}, 400)

    try:
        # MVP-2: a blog-writing request to the CMO prepares a real Phase 4-A campaign
        # (brief only, nothing is executed until the CEO starts it from the UI).
        if agent_id == '01' and _mvp2_is_blog_campaign_request(message):
            prepared = _mvp2_prepare_blog_campaign(message)
            return json_utf8_response({
                'reply': prepared['reply'],
                'status': 'success',
                'campaign': prepared.get('campaign'),
                'memory_logs': get_memory_logs()
            })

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


# OPS-002 CHANNEL CONTENT ADAPTER ROUTES START




# OPS-005C CREATIVE VARIANT PREVIEW API
@app.get(
    "/api/creative-variants/dimensions"
)
def creative_variant_dimensions_api():
    from creative_variant_service import (
        CREATIVE_VARIANT_CONTRACT_VERSION,
        CreativeVariantService,
    )

    return json_utf8_response({
        "ok": True,
        "contract_version":
            CREATIVE_VARIANT_CONTRACT_VERSION,
        "dimensions":
            CreativeVariantService.supported_dimensions(),
        "deferred_dimensions":
            CreativeVariantService.deferred_dimensions(),
        "minimum_variants": 2,
        "maximum_variants": 5,
        "provider_write_allowed": False,
        "publication_authority": False,
        "experiment_authority": False,
    })


@app.post(
    "/api/content-workflows/<content_id>/creative-variants/preview"
)
def creative_variant_preview_api(content_id):
    from creative_variant_service import (
        CreativeVariantWorkflowService,
    )

    payload = request.get_json(silent=True) or {}

    try:
        result = CreativeVariantWorkflowService(
            memory_store
        ).preview(
            content_id,
            dimension=payload.get("dimension"),
            variant_count=payload.get("variant_count", 3),
            source_content_version=payload.get(
                "source_content_version"
            ),
        )

        return json_utf8_response({
            "ok": True,
            "variant_set": result,
        })

    except (TypeError, ValueError) as exc:
        code = str(exc)
        status = 400

        if code in {
            "CONTENT_WORKFLOW_NOT_FOUND",
            "CONTENT_VERSION_NOT_FOUND",
        }:
            status = 404
        elif code.startswith(
            "STALE_CREATIVE_VARIANT_SOURCE_VERSION"
        ):
            status = 409

        return json_utf8_response(
            {
                "ok": False,
                "error": code,
            },
            status=status,
        )


# OPS-004C CONTENT REPURPOSING PREVIEW API
@app.get(
    "/api/content-repurposing/modes"
)
def content_repurposing_modes_api():
    from content_repurposing_service import (
        ContentRepurposingService,
    )

    return json_utf8_response({
        "ok": True,
        "contract_version":
            "OPS004_REPURPOSING_CONTRACT_V1",
        "modes":
            ContentRepurposingService
            .supported_modes(),
        "provider_write_allowed":
            False,
        "publication_authority":
            False,
    })


@app.post(
    "/api/content-workflows/<content_id>/repurpose"
)
def content_repurposing_preview_api(
    content_id,
):
    from content_repurposing_service import (
        ContentRepurposingWorkflowService,
    )

    payload = (
        request.get_json(
            silent=True
        )
        or {}
    )

    try:
        result = (
            ContentRepurposingWorkflowService(
                memory_store
            )
            .preview(
                content_id,
                mode=payload.get(
                    "mode"
                ),
                source_content_version=
                    payload.get(
                        "source_content_version"
                    ),
            )
        )

        return json_utf8_response({
            "ok": True,
            "repurposed":
                result,
        })

    except (
        TypeError,
        ValueError,
    ) as exc:
        code = str(exc)

        status = 400

        if code in {
            "CONTENT_WORKFLOW_NOT_FOUND",
            "CONTENT_VERSION_NOT_FOUND",
        }:
            status = 404
        elif code.startswith(
            "STALE_REPURPOSING_SOURCE_VERSION"
        ):
            status = 409

        return json_utf8_response(
            {
                "ok": False,
                "error": code,
            },
            status=status,
        )


# OPS-003J COMPOSER QA HANDOFF API
@app.post(
    "/api/content-workflows/<content_id>/composer-review-handoff"
)
def composer_review_handoff_api(content_id):
    from composer_review_handoff_service import (
        ComposerReviewHandoffService,
    )

    payload = request.get_json(silent=True) or {}

    try:
        result = ComposerReviewHandoffService(
            memory_store
        ).handoff(
            content_id,
            base_version=payload.get(
                "base_version"
            ),
            reviewer_agent_id=payload.get(
                "reviewer_agent_id",
                "09",
            ),
        )

        return json_utf8_response({
            "ok": True,
            "handoff": result,
        })

    except (TypeError, ValueError) as exc:
        code = str(exc)

        status = 400

        if code.startswith(
            "STALE_CONTENT_BASE_VERSION"
        ):
            status = 409
        elif code in {
            "CONTENT_WORKFLOW_NOT_FOUND",
            "CONTENT_VERSION_NOT_FOUND",
        }:
            status = 404
        elif code in {
            "QA_EVIDENCE_NOT_READY",
            "QA_REQUIRES_REVIEW_READY_CONTENT",
        }:
            status = 409

        return json_utf8_response(
            {
                "ok": False,
                "error": code,
            },
            status=status,
        )


# OPS-003I COMPOSER DRAFT SAVE API
@app.post(
    "/api/content-workflows/<content_id>/composer-draft"
)
def save_composer_draft_api(content_id):
    from composer_draft_service import ComposerDraftService

    payload = request.get_json(silent=True) or {}

    try:
        result = ComposerDraftService(
            memory_store
        ).save_draft(
            content_id,
            base_version=payload.get("base_version"),
            master_content=payload.get("master_content"),
            channels=payload.get("channels"),
            repurposing_provenance=payload.get(
                "repurposing_provenance"
            ),
            creative_variant_provenance=payload.get(
                "creative_variant_provenance"
            ),
            created_by=payload.get(
                "created_by",
                "COMPOSER_UI",
            ),
        )
        return json_utf8_response({
            "ok": True,
            "draft": result,
        })
    except (TypeError, ValueError) as exc:
        code = str(exc)

        status = 409 if (
            code.startswith("STALE_CONTENT_BASE_VERSION")
            or code == "COMPOSER_DRAFT_PUBLISHER_JOB_EXISTS"
        ) else 400

        if code in {
            "CONTENT_WORKFLOW_NOT_FOUND",
            "CONTENT_VERSION_NOT_FOUND",
        }:
            status = 404

        return json_utf8_response(
            {
                "ok": False,
                "error": code,
            },
            status=status,
        )


from channel_content_adapter_api import register_channel_content_adapter_routes
register_channel_content_adapter_routes(app, memory_store)
# OPS-002 CHANNEL CONTENT ADAPTER ROUTES END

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

    from src.foundations.app_config import (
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


# =========================================================
# MVP-2B: CMO provider failures are not "invalid JSON"
# chat_with_agent() returns "[PROVIDER_FAILURE] ..." / "[STRUCTURED_OUTPUT_ERROR] ..." text when the
# Gemini call fails. That text must never reach the JSON parser / schema validation.
# =========================================================
CMO_PROVIDER_FAILURE_PREFIXES = ("[PROVIDER_FAILURE]", "[STRUCTURED_OUTPUT_ERROR]")
CMO_PROVIDER_UNAVAILABLE_MESSAGE = (
    "AI 서비스가 일시적으로 응답하지 않습니다.\n"
    "잠시 후 다시 시도해 주세요.\n"
    "아직 어떤 작업도 생성되거나 시작되지 않았습니다."
)


def _raise_if_cmo_provider_failure(raw):
    if isinstance(raw, str) and raw.lstrip().startswith(CMO_PROVIDER_FAILURE_PREFIXES):
        raise ValueError('CMO_PROVIDER_UNAVAILABLE')


def _cmo_failure_response(exc):
    """JSON error for the Phase 4-A/4-B create routes: 503 for provider failure, 400 otherwise."""
    code = str(exc)
    if code == 'CMO_PROVIDER_UNAVAILABLE':
        return json_utf8_response(
            {'ok': False, 'error': code, 'message': CMO_PROVIDER_UNAVAILABLE_MESSAGE}, 503)
    return json_utf8_response({'ok': False, 'error': code}, 400)


def _phase4a_cmo_structurer(instruction):
    prompt = (
        "Return JSON only with keys title, objective, target_audience, key_message, channels, "
        "recommended_agent_ids, priority. External channels are MOCK/SIMULATED only.\n"
        f"CEO instruction: {instruction}"
    )
    raw = bridge.chat_with_agent('01', prompt)
    _raise_if_cmo_provider_failure(raw)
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


# =========================================================
# MVP-2: CEO chat -> real Phase 4-A campaign (BLOG only)
# Reuses the existing brief service / orchestrator. No new engine.
# =========================================================
def _mvp2_is_blog_campaign_request(message):
    """Conservative intent check: a request to WRITE a blog/article, not a question about one."""
    import re
    text = str(message or '').strip()
    if len(text) < 8:
        return False
    has_blog = re.search(r'(blog|article|블로그|아티클|포스팅|포스트)', text, re.I)
    has_write = re.search(r'(write|draft|create|compose|작성|써\s*줘|써\s*주|만들|생성|초안)', text, re.I)
    is_status_question = re.search(
        r'(어떻게\s*됐|됐나요|됐어\??|진행\s*상황|상태|status|how is|how\'s|did you)', text, re.I)
    return bool(has_blog and has_write and not is_status_question)


def _mvp2_blog_structurer(instruction):
    """CMO structures the CEO instruction into a brief. Scope is forced to BLOG -> Agent 04 (+ QA 09)."""
    prompt = (
        "Return JSON only with keys title, objective, target_audience, key_message, channels, "
        "recommended_agent_ids, priority. This is a single BLOG article campaign. "
        "target_audience MUST be a non-empty JSON object such as {\"segment\": \"...\"}. "
        "Write all values in English unless the CEO instruction explicitly requests another language. "
        "The audience is Philippine locals, foreign residents, expats and investors unless the CEO says otherwise. "
        "External publishing is OFF.\n"
        f"CEO instruction: {instruction}"
    )
    raw = bridge.chat_with_agent('01', prompt)
    _raise_if_cmo_provider_failure(raw)
    if isinstance(raw, dict):
        data = dict(raw)
    else:
        text = str(raw or '').strip()
        if text.startswith('```'):
            text = text.strip('`')
            if text.lower().startswith('json'):
                text = text[4:].strip()
        try:
            data = json.loads(text)
        except Exception as exc:
            start, end = text.find('{'), text.rfind('}')
            try:
                data = json.loads(text[start:end + 1]) if start != -1 and end > start else None
            except Exception:
                data = None
            if data is None:
                raise ValueError('CMO_BRIEF_JSON_REQUIRED') from exc
    if not isinstance(data, dict):
        raise ValueError('CMO_BRIEF_OUTPUT_INVALID')
    audience = data.get('target_audience')
    if isinstance(audience, str) and audience.strip():
        data['target_audience'] = {'segment': audience.strip()}
    elif not isinstance(audience, dict) or not audience:
        data['target_audience'] = {'segment': 'Philippine locals, foreign residents, expats and investors'}
    # Deterministic scope: the model cannot widen it beyond blog authoring + QA.
    data['recommended_agent_ids'] = ['04']
    data['channels'] = ['BLOG']
    if str(data.get('priority') or '').upper() not in {'CRITICAL', 'HIGH', 'NORMAL', 'LOW'}:
        data['priority'] = 'NORMAL'
    return data


def _mvp2_prepare_blog_campaign(message):
    """Create (or reuse) the Phase 4-A campaign + READY brief. Does NOT approve, plan or run anything."""
    try:
        ops, brief_service, _, _, _ = _phase4a_services()
        result = brief_service.create_from_ceo_instruction(message, _mvp2_blog_structurer, ops_store=ops)
    except ValueError as exc:
        if str(exc) == 'CMO_PROVIDER_UNAVAILABLE':
            return {'reply': CMO_PROVIDER_UNAVAILABLE_MESSAGE, 'campaign': None}
        return {
            'reply': (
                '블로그 캠페인 준비에 실패했습니다 (' + str(exc) + '). '
                '아직 어떤 작업도 생성되거나 시작되지 않았습니다. 잠시 후 다시 요청해 주세요.'
            ),
            'campaign': None,
        }
    campaign = result['campaign']
    brief = result['brief']
    op = ops.get_campaign_operation(campaign['campaign_id']) or {}
    audience = brief.get('target_audience') or {}
    audience_text = ', '.join(str(v) for v in audience.values()) if isinstance(audience, dict) else str(audience)
    note = ''
    if result.get('idempotent'):
        note = '\n(동일한 지시로 이미 준비된 캠페인입니다. 현재 상태: ' + str(op.get('status')) + ')'
    reply = (
        '블로그 캠페인 준비가 완료되었습니다. 아직 실행 전이며, 어떤 Agent도 시작되지 않았습니다.\n\n'
        '제목: ' + str(brief.get('title') or campaign.get('title')) + '\n'
        '목표: ' + str(brief.get('objective') or '') + '\n'
        '대상: ' + audience_text + '\n'
        '담당: 04 SEO 블로그 에디터\n'
        'QA: 09 QA & 검수원\n'
        '언어: English (지시에 다른 언어가 명시된 경우 제외)\n'
        '외부 게시: OFF (WordPress/SNS 게시 없음)\n\n'
        '[캠페인 시작]을 승인하시면 Agent 04가 초안을 작성하고, 이어서 Agent 09가 QA를 수행합니다.'
        + note
    )
    return {
        'reply': reply,
        'campaign': {
            'campaign_id': campaign['campaign_id'],
            'title': str(brief.get('title') or campaign.get('title')),
            'status': op.get('status'),
            'idempotent': bool(result.get('idempotent')),
            'agents': ['04', '09'],
            'external_publish': 'OFF',
            'language': 'English',
        },
    }


@app.route('/api/phase4a/campaigns', methods=['POST'])
def phase4a_create_campaign_api():
    try:
        payload = request.get_json(silent=True) or {}
        instruction = str(payload.get('instruction', '')).strip()
        ops, brief, _, _, _ = _phase4a_services()
        result = brief.create_from_ceo_instruction(instruction, _phase4a_cmo_structurer, ops_store=ops)
        return json_utf8_response({'ok': True, **result})
    except ValueError as exc:
        return _cmo_failure_response(exc)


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


@app.route('/api/phase4a/wordpress-drafts', methods=['GET'])
def phase4a_wordpress_drafts_list_api():
    from campaign_wordpress_draft_bridge import CampaignWordPressDraftBridge
    ops, _, approvals, _, _ = _phase4a_services()
    draft_bridge = CampaignWordPressDraftBridge(memory_store, ops, approvals)
    try:
        limit = max(1, min(int(request.args.get('limit', 100) or 100), 500))
    except (ValueError, TypeError):
        limit = 100
    include_empty = str(request.args.get('include_empty', '') or '').strip().lower() in {'1', 'true', 'yes', 'on'}
    drafts = draft_bridge.list_drafts(limit=limit, include_empty=include_empty)
    return json_utf8_response({'ok': True, 'drafts': drafts, 'count': len(drafts)})


@app.route('/api/phase4a/campaigns/<campaign_id>/wordpress-draft', methods=['GET','POST'])
def phase4a_wordpress_draft_api(campaign_id):
    # MVP-4A: one WordPress.com DRAFT per campaign (never publish); GET is read-only receipt status.
    from campaign_wordpress_draft_bridge import CampaignWordPressDraftBridge
    ops, _, approvals, _, _ = _phase4a_services()
    draft_bridge=CampaignWordPressDraftBridge(memory_store,ops,approvals)
    if request.method=='GET':
        campaign=memory_store.get_campaign(campaign_id)
        summary=draft_bridge.draft_summary(campaign_id,campaign=campaign)
        return json_utf8_response({'ok':True,'created':summary['created'],'attempts':summary['attempts'],
                                   'unresolved':summary['unresolved'],'ambiguous':summary['ambiguous'],
                                   'draft':summary,'history':summary['history']})
    try:
        result=draft_bridge.create_draft(campaign_id)
    except ValueError as exc:
        code=str(exc)
        return json_utf8_response({'ok':False,'error':code},409 if code in {'WORDPRESS_DRAFT_ALREADY_EXISTS','WORDPRESS_DRAFT_OUTCOME_UNKNOWN'} else 400)
    return json_utf8_response(result,201 if result['ok'] else 502)


@app.route('/api/phase4a/campaigns/<campaign_id>/wordpress-publish', methods=['GET', 'POST'])
def phase5_wordpress_publish_api(campaign_id):
    # Phase 5: promote an approved WordPress.com draft to public status=publish and persist receipt.
    from campaign_wordpress_draft_bridge import CampaignWordPressDraftBridge
    ops, _, approvals, _, _ = _phase4a_services()
    bridge = CampaignWordPressDraftBridge(memory_store, ops, approvals)
    if request.method == 'GET':
        summary = bridge.publish_summary(campaign_id)
        return json_utf8_response({
            'ok': True,
            'published': summary['published'],
            'attempts': summary['attempts'],
            'unresolved': summary['unresolved'],
            'ambiguous': summary['ambiguous'],
            'publish': summary,
            'history': summary['history'],
        })
    try:
        result = bridge.publish_draft(campaign_id)
    except ValueError as exc:
        code = str(exc)
        status_code = 409 if code in {'WORDPRESS_ALREADY_PUBLISHED', 'WORDPRESS_PUBLISH_OUTCOME_UNKNOWN'} else 400
        return json_utf8_response({'ok': False, 'error': code}, status_code)
    return json_utf8_response(result, 200 if result['ok'] else 502)


@app.route('/api/phase4a/facebook-posts', methods=['GET'])
def phase6a_facebook_posts_list_api():
    from campaign_facebook_bridge import CampaignFacebookBridge
    ops, _, approvals, _, _ = _phase4a_services()
    bridge = CampaignFacebookBridge(memory_store, ops, approvals)
    try:
        limit = max(1, min(int(request.args.get('limit', 100) or 100), 500))
    except (ValueError, TypeError):
        limit = 100
    include_empty = str(request.args.get('include_empty', '') or '').strip().lower() in {'1', 'true', 'yes', 'on'}
    posts = bridge.list_posts(limit=limit, include_empty=include_empty)
    return json_utf8_response({'ok': True, 'posts': posts, 'count': len(posts)})


@app.route('/api/phase4a/campaigns/<campaign_id>/facebook-publish', methods=['GET', 'POST'])
def phase6a_facebook_publish_api(campaign_id):
    # Phase 6A: publish approved campaign post to Facebook Page and persist receipt.
    from campaign_facebook_bridge import CampaignFacebookBridge
    ops, _, approvals, _, _ = _phase4a_services()
    bridge = CampaignFacebookBridge(memory_store, ops, approvals)
    if request.method == 'GET':
        summary = bridge.facebook_summary(campaign_id, campaign=memory_store.get_campaign(campaign_id))
        return json_utf8_response({
            'ok': True,
            'published': summary['published'],
            'attempts': summary['attempts'],
            'unresolved': summary['unresolved'],
            'ambiguous': summary['ambiguous'],
            'facebook': summary,
            'history': summary['history'],
        })
    payload = request.get_json(silent=True) or {}
    try:
        result = bridge.publish_page_post(campaign_id, message=payload.get('message'))
    except ValueError as exc:
        code = str(exc)
        status_code = 409 if code in {'FACEBOOK_ALREADY_PUBLISHED', 'FACEBOOK_PUBLISH_OUTCOME_UNKNOWN'} else 400
        return json_utf8_response({'ok': False, 'error': code}, status_code)
    return json_utf8_response(result, 200 if result['ok'] else 502)


@app.route('/api/phase4a/instagram-posts', methods=['GET'])
def phase6b_instagram_posts_list_api():
    from campaign_instagram_bridge import CampaignInstagramBridge
    ops, _, approvals, _, _ = _phase4a_services()
    bridge = CampaignInstagramBridge(memory_store, ops, approvals)
    try:
        limit = max(1, min(int(request.args.get('limit', 100) or 100), 500))
    except (ValueError, TypeError):
        limit = 100
    include_empty = str(request.args.get('include_empty', '') or '').strip().lower() in {'1', 'true', 'yes', 'on'}
    posts = bridge.list_posts(limit=limit, include_empty=include_empty)
    return json_utf8_response({'ok': True, 'posts': posts, 'count': len(posts)})


@app.route('/api/phase4a/campaigns/<campaign_id>/instagram-publish', methods=['GET', 'POST'])
def phase6b_instagram_publish_api(campaign_id):
    # Phase 6B: publish approved campaign post (media container + media_publish) to Instagram.
    from campaign_instagram_bridge import CampaignInstagramBridge
    ops, _, approvals, _, _ = _phase4a_services()
    bridge = CampaignInstagramBridge(memory_store, ops, approvals)
    if request.method == 'GET':
        summary = bridge.instagram_summary(campaign_id, campaign=memory_store.get_campaign(campaign_id))
        return json_utf8_response({
            'ok': True,
            'published': summary['published'],
            'attempts': summary['attempts'],
            'unresolved': summary['unresolved'],
            'ambiguous': summary['ambiguous'],
            'instagram': summary,
            'history': summary['history'],
        })
    payload = request.get_json(silent=True) or {}
    try:
        result = bridge.publish_post(
            campaign_id,
            media_url=payload.get('media_url'),
            caption=payload.get('caption'),
        )
    except ValueError as exc:
        code = str(exc)
        status_code = 409 if code in {'INSTAGRAM_ALREADY_PUBLISHED', 'INSTAGRAM_PUBLISH_OUTCOME_UNKNOWN'} else 400
        return json_utf8_response({'ok': False, 'error': code}, status_code)
    return json_utf8_response(result, 200 if result['ok'] else 502)


@app.route('/api/phase4a/schedules', methods=['GET'])
def phase7_schedules_list_api():
    from campaign_publishing_scheduler import CampaignPublishingScheduler
    ops, _, approvals, _, _ = _phase4a_services()
    scheduler = CampaignPublishingScheduler(memory_store, ops, approvals)
    cid = request.args.get('campaign_id')
    schedules = scheduler.list_schedules(campaign_id=cid or None)
    return json_utf8_response({'ok': True, 'schedules': schedules, 'count': len(schedules)})


@app.route('/api/phase4a/schedules/run-due', methods=['POST'])
def phase7_schedules_run_due_api():
    from campaign_publishing_scheduler import CampaignPublishingScheduler
    ops, _, approvals, _, _ = _phase4a_services()
    scheduler = CampaignPublishingScheduler(memory_store, ops, approvals)
    payload = request.get_json(silent=True) or {}
    try:
        result = scheduler.run_due_schedules(now=payload.get('now'), campaign_id=payload.get('campaign_id'))
        return json_utf8_response(result)
    except ValueError as exc:
        return json_utf8_response({'ok': False, 'error': str(exc)}, 400)


@app.route('/api/phase4a/campaigns/<campaign_id>/schedules', methods=['GET', 'POST'])
def phase7_campaign_schedules_api(campaign_id):
    from campaign_publishing_scheduler import CampaignPublishingScheduler
    ops, _, approvals, _, _ = _phase4a_services()
    scheduler = CampaignPublishingScheduler(memory_store, ops, approvals)
    if request.method == 'GET':
        schedules = scheduler.list_schedules(campaign_id=campaign_id)
        return json_utf8_response({'ok': True, 'schedules': schedules, 'count': len(schedules)})
    payload = request.get_json(silent=True) or {}
    try:
        item = scheduler.schedule_publish(
            campaign_id,
            channel=payload.get('channel'),
            scheduled_at=payload.get('scheduled_at'),
            options=payload.get('options') or {},
        )
        return json_utf8_response({'ok': True, 'schedule': item}, 201)
    except ValueError as exc:
        code = str(exc)
        status_code = 409 if code == 'SCHEDULE_ALREADY_EXISTS' else (404 if code == 'CAMPAIGN_NOT_FOUND' else 400)
        return json_utf8_response({'ok': False, 'error': code}, status_code)


@app.route('/api/phase4a/campaigns/<campaign_id>/schedules/<schedule_id>/cancel', methods=['POST'])
def phase7_campaign_schedule_cancel_api(campaign_id, schedule_id):
    from campaign_publishing_scheduler import CampaignPublishingScheduler
    ops, _, approvals, _, _ = _phase4a_services()
    scheduler = CampaignPublishingScheduler(memory_store, ops, approvals)
    payload = request.get_json(silent=True) or {}
    try:
        item = scheduler.cancel_schedule(campaign_id, schedule_id, reason=payload.get('reason', 'CANCELLED_BY_CEO'))
        return json_utf8_response({'ok': True, 'schedule': item})
    except ValueError as exc:
        code = str(exc)
        return json_utf8_response({'ok': False, 'error': code}, 404 if code == 'SCHEDULE_NOT_FOUND' else 400)


@app.route('/api/phase4a/campaigns/<campaign_id>/schedules/<schedule_id>/retry', methods=['POST'])
def phase7_campaign_schedule_retry_api(campaign_id, schedule_id):
    from campaign_publishing_scheduler import CampaignPublishingScheduler
    ops, _, approvals, _, _ = _phase4a_services()
    scheduler = CampaignPublishingScheduler(memory_store, ops, approvals)
    try:
        result = scheduler.retry_schedule(campaign_id, schedule_id)
        return json_utf8_response(result, 200 if result['ok'] else 502)
    except ValueError as exc:
        code = str(exc)
        status_code = 404 if code == 'SCHEDULE_NOT_FOUND' else (409 if code == 'SCHEDULE_RETRY_FORBIDDEN' else 400)
        return json_utf8_response({'ok': False, 'error': code}, status_code)


@app.route('/api/phase4a/analytics', methods=['GET'])
def phase8_analytics_overview_api():
    from campaign_analytics_service import CampaignAnalyticsService
    ops, _, _, _, _ = _phase4a_services()
    try:
        limit = max(1, min(int(request.args.get('limit', 100) or 100), 500))
    except (ValueError, TypeError):
        limit = 100
    overview = CampaignAnalyticsService(memory_store, ops).overview(limit=limit)
    return json_utf8_response({'ok': True, **overview})


@app.route('/api/phase4a/campaigns/<campaign_id>/analytics', methods=['GET', 'POST'])
def phase8_campaign_analytics_api(campaign_id):
    from campaign_analytics_service import CampaignAnalyticsService
    ops, _, _, _, _ = _phase4a_services()
    svc = CampaignAnalyticsService(memory_store, ops)
    if request.method == 'GET':
        campaign = memory_store.get_campaign(campaign_id)
        if campaign is None:
            return json_utf8_response({'ok': False, 'error': 'CAMPAIGN_NOT_FOUND'}, 404)
        return json_utf8_response({'ok': True, 'analytics': svc.campaign_analytics(campaign_id, campaign=campaign)})
    payload = request.get_json(silent=True) or {}
    try:
        res = svc.record_metrics(
            campaign_id,
            channel=payload.get('channel'),
            views=payload.get('views', 0),
            reactions=payload.get('reactions', 0),
            clicks=payload.get('clicks', 0),
            traffic=payload.get('traffic', 0),
            post_id=payload.get('post_id'),
            source=payload.get('source', 'MANUAL'),
        )
        return json_utf8_response(res, 201)
    except ValueError as exc:
        code = str(exc)
        return json_utf8_response({'ok': False, 'error': code}, 404 if code == 'CAMPAIGN_NOT_FOUND' else 400)


@app.route('/api/phase4a/automation/rules', methods=['GET', 'POST'])
def phase9_automation_rules_api():
    from campaign_recurring_automation import CampaignRecurringAutomation
    ops, _, approvals, orch, _ = _phase4a_services()
    auto = CampaignRecurringAutomation(memory_store, ops, approvals, orch)
    if request.method == 'GET':
        rules = auto.list_rules(enabled_only=False)
        return json_utf8_response({'ok': True, 'rules': rules, 'count': len(rules)})
    payload = request.get_json(silent=True) or {}
    try:
        rule = auto.create_rule(
            name=payload.get('name'),
            topic=payload.get('topic'),
            objective=payload.get('objective', ''),
            cadence=payload.get('cadence', 'WEEKLY'),
            target_channels=payload.get('target_channels'),
            auto_approve_brief=bool(payload.get('auto_approve_brief', True)),
            next_run_at=payload.get('next_run_at'),
        )
        return json_utf8_response({'ok': True, 'rule': rule}, 201)
    except ValueError as exc:
        return json_utf8_response({'ok': False, 'error': str(exc)}, 400)


@app.route('/api/phase4a/automation/rules/<rule_id>/toggle', methods=['POST'])
def phase9_automation_rule_toggle_api(rule_id):
    from campaign_recurring_automation import CampaignRecurringAutomation
    ops, _, approvals, orch, _ = _phase4a_services()
    auto = CampaignRecurringAutomation(memory_store, ops, approvals, orch)
    payload = request.get_json(silent=True) or {}
    try:
        rule = auto.toggle_rule(rule_id, enabled=payload.get('enabled'))
        return json_utf8_response({'ok': True, 'rule': rule})
    except ValueError as exc:
        code = str(exc)
        return json_utf8_response({'ok': False, 'error': code}, 404 if code == 'AUTOMATION_RULE_NOT_FOUND' else 400)


@app.route('/api/phase4a/automation/tick', methods=['POST'])
def phase9_automation_tick_api():
    from campaign_recurring_automation import CampaignRecurringAutomation
    ops, _, approvals, orch, _ = _phase4a_services()
    auto = CampaignRecurringAutomation(memory_store, ops, approvals, orch)
    payload = request.get_json(silent=True) or {}
    try:
        res = auto.run_tick(
            now=payload.get('now'),
            run_schedules=bool(payload.get('run_schedules', True)),
        )
        return json_utf8_response(res)
    except ValueError as exc:
        return json_utf8_response({'ok': False, 'error': str(exc)}, 400)


@app.route('/api/phase4a/readiness', methods=['GET'])
def phase10_readiness_api():
    # Phase 10: read-only operational readiness check (never exposes secret values).
    def _on(name):
        return str(os.environ.get(name, '') or '').strip().lower() in {'1', 'true', 'yes', 'on'}

    global_live = _on('GLOBAL_LIVE_PUBLISHING_ENABLED')
    wp_site = bool(str(os.environ.get('PH22_WORDPRESS_SITE_ID', '') or '').strip())
    fb_page = bool(str(os.environ.get('MARKETING_FACEBOOK_PAGE_ID') or os.environ.get('PH22_FACEBOOK_PAGE_ID') or '').strip())
    ig_acct = bool(str(os.environ.get('MARKETING_INSTAGRAM_ACCOUNT_ID') or os.environ.get('PH22_INSTAGRAM_ACCOUNT_ID') or '').strip())
    channels = {
        'WORDPRESS': {'live_enabled': global_live and _on('WORDPRESS_LIVE_ENABLED'), 'target_configured': wp_site},
        'FACEBOOK': {'live_enabled': global_live and _on('FACEBOOK_LIVE_ENABLED'), 'target_configured': fb_page},
        'INSTAGRAM': {'live_enabled': global_live and _on('INSTAGRAM_LIVE_ENABLED'), 'target_configured': ig_acct},
    }
    for ch in channels.values():
        ch['ready'] = bool(ch['live_enabled'] and ch['target_configured'])
    return json_utf8_response({
        'ok': True,
        'global_live_publishing_enabled': global_live,
        'channels': channels,
    })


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

# =========================================================
# Phase 4-B Automated Campaign Operation API
# MOCK / SIMULATED / NO_EXTERNAL_DELIVERY
# =========================================================
def _phase4b_services():
    from campaign_template_service import CampaignTemplateService
    from campaign_template_selector import CampaignTemplateSelector
    ops, brief, approvals, orch, dash = _phase4a_services()
    dash.ops_store = ops
    templates = CampaignTemplateService(ops)
    selector = CampaignTemplateSelector(ops)
    return ops, brief, approvals, orch, dash, templates, selector


def _phase4b_cmo_structurer(instruction):
    prompt = (
        "Return JSON only with keys title, objective, target_audience, region, product, key_message, channels, "
        "channel_plans, recommended_agent_ids, priority, duration_days. "
        "target_audience MUST be a non-empty JSON object, never a string; use "
        "{\"segment\": \"audience description\"} when one audience segment is sufficient. "
        "channel_plans must map each "
        "channel to {frequency:{per_week:int}, windows:[[HH:MM,HH:MM]]}. Supported channels are "
        "WORDPRESS, FACEBOOK, INSTAGRAM, TELEGRAM, YOUTUBE, TIKTOK. All publishing is MOCK/SIMULATED/NO_EXTERNAL_DELIVERY.\n"
        f"CEO instruction: {instruction}"
    )
    raw = bridge.chat_with_agent('01', prompt)
    _raise_if_cmo_provider_failure(raw)
    if isinstance(raw, dict): return raw
    text = str(raw or '').strip()
    if text.startswith('```'):
        text = text.strip('`')
        if text.lower().startswith('json'): text = text[4:].strip()
    try: data = json.loads(text)
    except Exception as exc: raise ValueError('CMO_BRIEF_JSON_REQUIRED') from exc
    if not isinstance(data, dict): raise ValueError('CMO_BRIEF_OUTPUT_INVALID')
    audience = data.get('target_audience')
    if isinstance(audience, str) and audience.strip():
        data['target_audience'] = {'segment': audience.strip()}
    return data


@app.route('/api/phase4b/templates', methods=['GET'])
def phase4b_templates_api():
    _, _, _, _, _, templates, _ = _phase4b_services()
    templates.seed_default_templates()
    return json_utf8_response({'ok': True, 'templates': templates.list_templates(request.args.get('status'))})


@app.route('/api/phase4b/templates/<template_id>/<action>', methods=['POST'])
def phase4b_template_action_api(template_id, action):
    try:
        _, _, _, _, _, templates, _ = _phase4b_services()
        payload=request.get_json(silent=True) or {}; note=str(payload.get('note',''))
        if action=='activate': row=templates.activate(template_id,actor_id='CEO',note=note)
        elif action=='inactivate': row=templates.inactivate(template_id,actor_id='CEO',note=note)
        else: raise ValueError('PHASE4B_TEMPLATE_ACTION_INVALID')
        return json_utf8_response({'ok':True,'template':row})
    except ValueError as exc: return json_utf8_response({'ok':False,'error':str(exc)},400)



@app.route('/api/phase4b/templates/<template_id>/versions', methods=['POST'])
def phase4b_template_version_api(template_id):
    try:
        ops, templates, _, _, _, _, _ = _phase4b_services(); payload=request.get_json(silent=True) or {}
        changes=payload.get('changes') or {}
        row=templates.update_marketing_defaults(template_id,changes=changes,actor_id='CEO')
        return json_utf8_response({'ok':True,'template_version':row})
    except ValueError as exc: return json_utf8_response({'ok':False,'error':str(exc)},400)

@app.route('/api/phase4b/campaigns', methods=['POST'])
def phase4b_create_campaign_api():
    try:
        from datetime import datetime, timedelta
        from zoneinfo import ZoneInfo
        payload=request.get_json(silent=True) or {}; instruction=str(payload.get('instruction','')).strip()
        ops, brief, _, _, _, templates, selector = _phase4b_services(); templates.seed_default_templates()
        recommendation=selector.recommend(ceo_goal=instruction)
        if recommendation.get('status')!='RECOMMENDED':
            return json_utf8_response({'ok':False,'error':'TEMPLATE_REQUIRED','recommendation':recommendation},409)
        structured=_phase4b_cmo_structurer(instruction)
        tz=ZoneInfo('Asia/Manila'); start_at=datetime.now(tz).replace(microsecond=0); days=max(1,int(structured.get('duration_days') or 14)); due_at=start_at+timedelta(days=days)
        audience=structured.get('target_audience',{})
        signature={
            'goal':str(structured.get('objective') or ''),
            'region':str(structured.get('region') or ''),
            'audience':json.dumps(audience,ensure_ascii=False,sort_keys=True) if isinstance(audience,(dict,list)) else str(audience),
            'product':str(structured.get('product') or ''),
            'start':start_at.date().isoformat(),
            'end':due_at.date().isoformat(),
        }
        duplicate=brief.phase4b_duplicate_check(signature,ops_store=ops)
        if duplicate.get('kind')=='EXACT':
            return json_utf8_response({'ok':False,'error':'CAMPAIGN_EXACT_DUPLICATE','duplicate':duplicate},409)
        result=brief.create_from_ceo_instruction(instruction,lambda _x:structured,ops_store=ops)
        cid=result['campaign']['campaign_id']
        ops.set_campaign_template_pin(cid,recommendation['template_id'],recommendation['template_version_id'])
        ops.register_campaign_signature(cid,duplicate.get('idempotency_key') or brief.phase4b_idempotency_key(signature),signature)
        proposed=structured.get('channel_plans') or {}
        for ch in structured.get('channels',[]):
            ch=str(ch).upper(); cfg=proposed.get(ch) or proposed.get(ch.lower()) or {}
            ops.upsert_channel_plan(cid,ch,cfg.get('frequency') or {'per_week':1},cfg.get('windows') or [['09:00','18:00']],approved_snapshot=False)
        with memory_store._connect() as conn:
            conn.execute('UPDATE marketing_campaigns SET start_at=?,due_at=?,updated_at=? WHERE campaign_id=?',(start_at.isoformat(),due_at.isoformat(),memory_store._now(),cid)); conn.commit()
        similar_confirmation=None
        if duplicate.get('kind')=='SIMILAR':
            similar_confirmation=ops.create_similarity_confirmation(cid,duplicate['campaign_id'],duplicate['score'])
            ops.add_escalation(cid,'SIMILAR_ACTIVE_CAMPAIGN','SIMILAR_CAMPAIGN_CONFIRMATION',recommended_action='CEO confirm intentional duplicate-like campaign')
        status_code=202 if similar_confirmation else 200
        return json_utf8_response({'ok':True,**result,'template_recommendation':recommendation,'channel_plans':ops.list_channel_plans(cid),'similar_campaign_confirmation':similar_confirmation},status_code)
    except ValueError as exc: return _cmo_failure_response(exc)


@app.route('/api/phase4b/campaigns/<campaign_id>/brief-approve', methods=['POST'])
def phase4b_approve_brief_api(campaign_id):
    try:
        from campaign_schedule_service import CampaignScheduleService
        ops, _, approvals, orch, _, _, _ = _phase4b_services(); payload=request.get_json(silent=True) or {}
        pending=ops.get_pending_similarity_confirmation(campaign_id)
        if pending: raise ValueError('SIMILAR_CAMPAIGN_CONFIRMATION_REQUIRED')
        approval=approvals.approve_brief(campaign_id,'CEO',str(payload.get('note','')))
        plans=ops.list_channel_plans(campaign_id)
        for p in plans: ops.upsert_channel_plan(campaign_id,p['channel'],p['frequency'],p['windows'],approved_snapshot=True)
        brief=memory_store.get_latest_campaign_brief(campaign_id,status='READY')
        tasks=orch.plan_phase4b_content_tasks(campaign_id,brief)
        campaign=memory_store.get_campaign(campaign_id); schedules=CampaignScheduleService().build_schedule(campaign=campaign,channel_plans=ops.list_channel_plans(campaign_id))
        for s in schedules: ops.insert_schedule(campaign_id,s['channel'],None,s['scheduled_at'],s['window'])
        return json_utf8_response({'ok':True,'approval':approval,'tasks':tasks,'schedules':ops.list_schedules(campaign_id)})
    except ValueError as exc: return json_utf8_response({'ok':False,'error':str(exc)},400)


@app.route('/api/phase4b/campaigns/<campaign_id>/similar-confirmation/<int:confirmation_id>/<action>', methods=['POST'])
def phase4b_similar_confirmation_api(campaign_id,confirmation_id,action):
    try:
        ops, _, _, _, _, _, _ = _phase4b_services(); payload=request.get_json(silent=True) or {}
        decision={'confirm':'APPROVED','reject':'REJECTED'}.get(action)
        if decision is None: raise ValueError('SIMILAR_CAMPAIGN_CONFIRMATION_ACTION_INVALID')
        current=ops.get_similarity_confirmation(confirmation_id)
        if not current or current['campaign_id']!=campaign_id: raise ValueError('SIMILAR_CAMPAIGN_CONFIRMATION_NOT_FOUND')
        row=ops.decide_similarity_confirmation(confirmation_id,decision,'CEO',str(payload.get('note','')))
        ops.resolve_escalations(campaign_id,'SIMILAR_CAMPAIGN_CONFIRMATION','CEO',decision)
        if decision=='REJECTED':
            ops.update_campaign_operation_status(campaign_id,'CANCELLED')
            try: memory_store.update_campaign_status(campaign_id,'CANCELLED')
            except ValueError: pass
        return json_utf8_response({'ok':True,'confirmation':row})
    except ValueError as exc: return json_utf8_response({'ok':False,'error':str(exc)},400)


@app.route('/api/phase4b/campaigns/<campaign_id>/final-approve', methods=['POST'])
def phase4b_final_approve_api(campaign_id):
    try:
        _, _, approvals, _, _, _, _ = _phase4b_services(); payload=request.get_json(silent=True) or {}
        row=approvals.final_approve_campaign(campaign_id,'CEO',hold_channels=payload.get('hold_channels') or [],note=str(payload.get('note','')))
        return json_utf8_response({'ok':True,'approval':row})
    except ValueError as exc: return json_utf8_response({'ok':False,'error':str(exc)},400)


@app.route('/api/phase4b/campaigns/<campaign_id>/channel/<channel>/<action>', methods=['POST'])
def phase4b_channel_action_api(campaign_id,channel,action):
    try:
        ops, _, approvals, _, _, _, _ = _phase4b_services(); payload=request.get_json(silent=True) or {}; note=str(payload.get('note',''))
        if action=='hold': row=ops.record_channel_approval(campaign_id,channel,'HOLD','CEO',note)
        elif action in {'release','approve'}: row=approvals.release_channel_hold(campaign_id,channel,'CEO',approve=True,note=note)
        else: raise ValueError('PHASE4B_CHANNEL_ACTION_INVALID')
        return json_utf8_response({'ok':True,'channel_approval':row})
    except ValueError as exc: return json_utf8_response({'ok':False,'error':str(exc)},400)


@app.route('/api/phase4b/campaigns/<campaign_id>/actions', methods=['GET'])
def phase4b_campaign_actions_api(campaign_id):
    try:
        _, _, _, _, dash, _, _ = _phase4b_services()
        return json_utf8_response({'ok':True,'items':dash.phase4b_action_required(campaign_id)})
    except ValueError as exc: return json_utf8_response({'ok':False,'error':str(exc)},404)


@app.route('/api/phase4b/campaigns/<campaign_id>/operations', methods=['GET'])
def phase4b_operations_api(campaign_id):
    try:
        _, _, _, _, dash, _, _ = _phase4b_services()
        return json_utf8_response({'ok':True,'operations':dash.build_phase4b_snapshot(campaign_id)})
    except ValueError as exc: return json_utf8_response({'ok':False,'error':str(exc)},404)


@app.route('/api/phase4b/campaigns/<campaign_id>/summary', methods=['GET','POST'])
def phase4b_summary_api(campaign_id):
    try:
        from campaign_summary_service import CampaignSummaryService
        ops, _, _, _, _, _, _ = _phase4b_services(); service=CampaignSummaryService(memory_store,ops)
        if request.method=='POST':
            payload=request.get_json(silent=True) or {}; summary=service.generate(campaign_id,str(payload.get('final_status') or 'COMPLETED'))
        else: summary=ops.get_latest_summary(campaign_id)
        return json_utf8_response({'ok':True,'summary':summary})
    except ValueError as exc: return json_utf8_response({'ok':False,'error':str(exc)},400)


@app.route('/api/phase4b/campaigns/<campaign_id>/control/<action>', methods=['POST'])
def phase4b_control_api(campaign_id,action):
    try:
        _, _, _, orch, _, _, _ = _phase4b_services()
        if action=='pause': row=orch.pause_phase4b(campaign_id,'CEO')
        elif action=='resume': row=orch.resume_phase4b(campaign_id,'CEO')
        elif action=='cancel': row=orch.cancel_phase4a(campaign_id,'CEO')
        else: raise ValueError('PHASE4B_CONTROL_ACTION_INVALID')
        return json_utf8_response({'ok':True,'operation':row})
    except ValueError as exc: return json_utf8_response({'ok':False,'error':str(exc)},400)


@app.route('/api/phase4b/campaigns/<campaign_id>/priority', methods=['POST'])
def phase4b_priority_api(campaign_id):
    try:
        from src.foundations.campaign_contracts import validate_campaign_priority
        ops, _, _, _, _, _, _ = _phase4b_services(); payload=request.get_json(silent=True) or {}; priority=validate_campaign_priority(payload.get('priority'))
        with memory_store._connect() as conn:
            cur=conn.execute('UPDATE marketing_campaigns SET priority=?,updated_at=? WHERE campaign_id=?',(priority,memory_store._now(),campaign_id));
            conn.execute("UPDATE marketing_tasks SET priority=?,updated_at=? WHERE campaign_id=? AND status NOT IN ('DONE','CANCELLED','BLOCKED')",(priority,memory_store._now(),campaign_id)); conn.commit()
        if cur.rowcount==0: raise ValueError('CAMPAIGN_NOT_FOUND')
        ops.append_audit_event(campaign_id,'CAMPAIGN_PRIORITY_CHANGED','CEO','CEO',{'priority':priority})
        return json_utf8_response({'ok':True,'campaign':memory_store.get_campaign(campaign_id)})
    except ValueError as exc: return json_utf8_response({'ok':False,'error':str(exc)},400)


@app.route('/api/phase4b/campaigns/<campaign_id>/amendments', methods=['POST'])
def phase4b_create_amendment_api(campaign_id):
    try:
        from campaign_amendment_service import CampaignAmendmentService
        ops, _, _, _, _, _, _ = _phase4b_services(); payload=request.get_json(silent=True) or {}
        service=CampaignAmendmentService(memory_store,ops)
        amendment=service.create(campaign_id=campaign_id,requested_by='CEO',changes=payload.get('changes') or {},reason=str(payload.get('reason') or ''))
        def cmo_analyzer(changes):
            prompt='Return JSON only describing strategic impact of this approved-campaign amendment. Changes: '+json.dumps(changes,ensure_ascii=False,sort_keys=True)
            raw=bridge.chat_with_agent('01',prompt)
            if isinstance(raw,dict): return raw
            text=str(raw or '').strip()
            if text.startswith('```'):
                text=text.strip('`')
                if text.lower().startswith('json'): text=text[4:].strip()
            try: result=json.loads(text)
            except Exception as exc: raise ValueError('AMENDMENT_CMO_IMPACT_JSON_REQUIRED') from exc
            if not isinstance(result,dict): raise ValueError('AMENDMENT_CMO_IMPACT_INVALID')
            return result
        strategic=service.analyze_strategic_impact(amendment['amendment_id'],analyzer=cmo_analyzer)
        execution=service.analyze_execution_impact(amendment['amendment_id'])
        ops.add_escalation(campaign_id,'AMENDMENT_REQUIRES_CEO_APPROVAL','AMENDMENT_APPROVAL_REQUIRED',recommended_action='Review strategic and execution impact')
        return json_utf8_response({'ok':True,'amendment':amendment,'strategic_impact':strategic,'execution_impact':execution})
    except ValueError as exc: return json_utf8_response({'ok':False,'error':str(exc)},400)


@app.route('/api/phase4b/campaigns/<campaign_id>/amendments/<int:amendment_id>/<action>', methods=['POST'])
def phase4b_amendment_decision_api(campaign_id,amendment_id,action):
    try:
        from campaign_amendment_service import CampaignAmendmentService
        ops, _, _, _, _, _, _ = _phase4b_services(); payload=request.get_json(silent=True) or {}; service=CampaignAmendmentService(memory_store,ops)
        current=ops.get_amendment(amendment_id)
        if not current or current['campaign_id']!=campaign_id: raise ValueError('AMENDMENT_NOT_FOUND')
        if action=='approve': row=service.approve_and_apply(amendment_id,approver_id='CEO',note=str(payload.get('note','')))
        elif action=='reject': row=service.reject(amendment_id,approver_id='CEO',note=str(payload.get('note','')))
        else: raise ValueError('PHASE4B_AMENDMENT_ACTION_INVALID')
        return json_utf8_response({'ok':True,'result':row})
    except ValueError as exc: return json_utf8_response({'ok':False,'error':str(exc)},400)


@app.route('/api/phase4b/campaigns/<campaign_id>/deadline-extension', methods=['POST'])
def phase4b_deadline_proposal_api(campaign_id):
    try:
        from campaign_deadline_service import CampaignDeadlineService
        ops, _, _, _, _, _, _ = _phase4b_services(); payload=request.get_json(silent=True) or {}
        row=CampaignDeadlineService(memory_store,ops).create_proposal(campaign_id,proposed_end_at=payload.get('proposed_end_at'),reason=payload.get('reason') or {})
        return json_utf8_response({'ok':True,'extension':row})
    except ValueError as exc: return json_utf8_response({'ok':False,'error':str(exc)},400)


@app.route('/api/phase4b/campaigns/<campaign_id>/deadline-extension/<int:extension_id>/<action>', methods=['POST'])
def phase4b_deadline_decision_api(campaign_id,extension_id,action):
    try:
        from campaign_deadline_service import CampaignDeadlineService
        ops, _, _, _, _, _, _ = _phase4b_services(); payload=request.get_json(silent=True) or {}; service=CampaignDeadlineService(memory_store,ops)
        current=ops.get_deadline_extension(extension_id)
        if not current or current['campaign_id']!=campaign_id: raise ValueError('DEADLINE_EXTENSION_NOT_FOUND')
        if action=='approve': row=service.approve_extension(extension_id,approver_id='CEO',note=str(payload.get('note','')))
        elif action=='reject': row=service.reject_extension(extension_id,approver_id='CEO',note=str(payload.get('note','')))
        else: raise ValueError('PHASE4B_DEADLINE_ACTION_INVALID')
        return json_utf8_response({'ok':True,'extension':row})
    except ValueError as exc: return json_utf8_response({'ok':False,'error':str(exc)},400)


@app.route('/api/phase4b/action-required', methods=['GET'])
def phase4b_action_required_api():
    ops, _, _, _, dash, _, _ = _phase4b_services(); items=[]
    with ops._connect() as conn: rows=conn.execute("SELECT campaign_id FROM marketing_campaign_operations WHERE status NOT IN ('COMPLETED','CANCELLED','FAILED') ORDER BY created_at").fetchall()
    for r in rows:
        try: items.extend(dash.phase4b_action_required(r['campaign_id']))
        except ValueError: pass
    return json_utf8_response({'ok':True,'items':items})

# Phase 5-1 Marketing Intelligence Foundation

def _phase5_1_service():
    from campaign_operations_store import CampaignOperationsStore
    from marketing_metric_store import MarketingMetricStore
    from marketing_intelligence_service import MarketingIntelligenceService
    ops=CampaignOperationsStore(memory_store)
    metrics=MarketingMetricStore(memory_store)
    return MarketingIntelligenceService(memory_store,metrics,ops)

@app.route('/api/marketing-intelligence/metrics', methods=['GET'])
def phase5_1_metrics_overview_api():
    return json_utf8_response({'ok':True,'intelligence':_phase5_1_service().list_overview()})

@app.route('/api/marketing-intelligence/campaigns/<campaign_id>/metrics', methods=['GET'])
def phase5_1_campaign_metrics_api(campaign_id):
    try:
        if memory_store.get_campaign(campaign_id) is None: raise ValueError('CAMPAIGN_NOT_FOUND')
        return json_utf8_response({'ok':True,'metrics':_phase5_1_service().get_campaign_metrics(campaign_id)})
    except ValueError as exc: return json_utf8_response({'ok':False,'error':str(exc)},404)

@app.route('/api/marketing-intelligence/campaigns/<campaign_id>/kpis', methods=['GET'])
def phase5_1_campaign_kpis_api(campaign_id):
    try:
        if memory_store.get_campaign(campaign_id) is None: raise ValueError('CAMPAIGN_NOT_FOUND')
        return json_utf8_response({'ok':True,'kpis':_phase5_1_service().get_campaign_kpis(campaign_id)})
    except ValueError as exc: return json_utf8_response({'ok':False,'error':str(exc)},404)

@app.route('/api/marketing-intelligence/channels/<channel>/metrics', methods=['GET'])
def phase5_1_channel_metrics_api(channel):
    try:
        from src.foundations.campaign_contracts import validate_channel
        channel=validate_channel(channel)
        return json_utf8_response({'ok':True,'metrics':_phase5_1_service().get_channel_metrics(channel)})
    except ValueError as exc: return json_utf8_response({'ok':False,'error':str(exc)},400)

@app.route('/api/marketing-intelligence/simulations', methods=['GET'])
def phase5_1_simulations_api():
    return json_utf8_response({'ok':True,'simulations':_phase5_1_service().list_simulation_runs(request.args.get('campaign_id'))})

@app.route('/api/marketing-intelligence/campaigns/<campaign_id>/simulate', methods=['POST'])
def phase5_1_simulate_api(campaign_id):
    try:
        payload=request.get_json(silent=True) or {}
        return json_utf8_response({'ok':True,'result':_phase5_1_service().simulate_and_build(campaign_id,seed_hint=str(payload.get('seed_hint','')))})
    except ValueError as exc: return json_utf8_response({'ok':False,'error':str(exc)},400)

@app.route('/api/marketing-intelligence/campaigns/<campaign_id>/reaggregate', methods=['POST'])
def phase5_1_reaggregate_api(campaign_id):
    try: return json_utf8_response({'ok':True,'result':_phase5_1_service().reaggregate(campaign_id)})
    except ValueError as exc: return json_utf8_response({'ok':False,'error':str(exc)},400)

# Phase 5-2 Campaign Performance Analytics

def _phase5_2_service():
    from campaign_operations_store import CampaignOperationsStore
    from marketing_metric_store import MarketingMetricStore
    from campaign_performance_store import CampaignPerformanceStore
    from campaign_performance_service import CampaignPerformanceService
    ops=CampaignOperationsStore(memory_store)
    metrics=MarketingMetricStore(memory_store)
    performance=CampaignPerformanceStore(memory_store)
    return CampaignPerformanceService(memory_store,metrics,performance,ops)

@app.route('/api/marketing-intelligence/campaigns/<campaign_id>/performance', methods=['GET'])
def phase5_2_campaign_performance_api(campaign_id):
    try:
        if memory_store.get_campaign(campaign_id) is None: raise ValueError('CAMPAIGN_NOT_FOUND')
        return json_utf8_response({'ok':True,'performance':_phase5_2_service().get_campaign_performance(campaign_id)})
    except ValueError as exc: return json_utf8_response({'ok':False,'error':str(exc)},404)

@app.route('/api/marketing-intelligence/campaigns/<campaign_id>/trend', methods=['GET'])
def phase5_2_campaign_trend_api(campaign_id):
    try:
        if memory_store.get_campaign(campaign_id) is None: raise ValueError('CAMPAIGN_NOT_FOUND')
        return json_utf8_response({'ok':True,'trend':_phase5_2_service().get_campaign_trend(campaign_id)})
    except ValueError as exc: return json_utf8_response({'ok':False,'error':str(exc)},404)

@app.route('/api/marketing-intelligence/campaigns/<campaign_id>/comparison', methods=['GET'])
def phase5_2_campaign_comparison_api(campaign_id):
    try:
        if memory_store.get_campaign(campaign_id) is None: raise ValueError('CAMPAIGN_NOT_FOUND')
        return json_utf8_response({'ok':True,'comparison':_phase5_2_service().get_campaign_comparison(campaign_id)})
    except ValueError as exc: return json_utf8_response({'ok':False,'error':str(exc)},404)

@app.route('/api/marketing-intelligence/performance/overview', methods=['GET'])
def phase5_2_performance_overview_api():
    return json_utf8_response({'ok':True,'performance':_phase5_2_service().get_performance_overview()})

@app.route('/api/marketing-intelligence/campaigns/<campaign_id>/analyze', methods=['POST'])
def phase5_2_analyze_api(campaign_id):
    try: return json_utf8_response({'ok':True,'performance':_phase5_2_service().analyze_campaign(campaign_id)})
    except ValueError as exc: return json_utf8_response({'ok':False,'error':str(exc)},400)

@app.route('/api/marketing-intelligence/campaigns/<campaign_id>/reanalyze', methods=['POST'])
def phase5_2_reanalyze_api(campaign_id):
    try: return json_utf8_response({'ok':True,'performance':_phase5_2_service().reanalyze_campaign(campaign_id)})
    except ValueError as exc: return json_utf8_response({'ok':False,'error':str(exc)},400)


# Phase 5-3 Channel Intelligence

def _phase5_3_service():
    from campaign_operations_store import CampaignOperationsStore
    from marketing_metric_store import MarketingMetricStore
    from campaign_performance_store import CampaignPerformanceStore
    from channel_intelligence_store import ChannelIntelligenceStore
    from channel_intelligence_service import ChannelIntelligenceService
    ops=CampaignOperationsStore(memory_store)
    metrics=MarketingMetricStore(memory_store)
    performance=CampaignPerformanceStore(memory_store)
    channels=ChannelIntelligenceStore(memory_store)
    return ChannelIntelligenceService(memory_store,metrics,performance,channels,ops)

@app.route('/api/marketing-intelligence/campaigns/<campaign_id>/channels', methods=['GET'])
def phase5_3_campaign_channels_api(campaign_id):
    try:
        if memory_store.get_campaign(campaign_id) is None: raise ValueError('CAMPAIGN_NOT_FOUND')
        return json_utf8_response({'ok':True,'channels':_phase5_3_service().get_campaign_channels(campaign_id)})
    except ValueError as exc: return json_utf8_response({'ok':False,'error':str(exc)},404)

@app.route('/api/marketing-intelligence/campaigns/<campaign_id>/channels/<channel>', methods=['GET'])
def phase5_3_campaign_channel_api(campaign_id,channel):
    try:
        if memory_store.get_campaign(campaign_id) is None: raise ValueError('CAMPAIGN_NOT_FOUND')
        return json_utf8_response({'ok':True,'channel':_phase5_3_service().get_campaign_channel(campaign_id,channel)})
    except ValueError as exc: return json_utf8_response({'ok':False,'error':str(exc)},400)

@app.route('/api/marketing-intelligence/campaigns/<campaign_id>/channels/<channel>/trend', methods=['GET'])
def phase5_3_campaign_channel_trend_api(campaign_id,channel):
    try: return json_utf8_response({'ok':True,'trend':_phase5_3_service().get_channel_trend(campaign_id,channel)})
    except ValueError as exc: return json_utf8_response({'ok':False,'error':str(exc)},400)

@app.route('/api/marketing-intelligence/campaigns/<campaign_id>/channels/<channel>/comparison', methods=['GET'])
def phase5_3_campaign_channel_comparison_api(campaign_id,channel):
    try: return json_utf8_response({'ok':True,'comparison':_phase5_3_service().get_channel_comparison(campaign_id,channel)})
    except ValueError as exc: return json_utf8_response({'ok':False,'error':str(exc)},400)

@app.route('/api/marketing-intelligence/channels/<channel>/overview', methods=['GET'])
def phase5_3_channel_overview_api(channel):
    try: return json_utf8_response({'ok':True,'overview':_phase5_3_service().get_channel_overview(channel)})
    except ValueError as exc: return json_utf8_response({'ok':False,'error':str(exc)},400)

@app.route('/api/marketing-intelligence/campaigns/<campaign_id>/channels/analyze', methods=['POST'])
def phase5_3_analyze_channels_api(campaign_id):
    try: return json_utf8_response({'ok':True,'channels':_phase5_3_service().analyze_campaign_channels(campaign_id)})
    except ValueError as exc: return json_utf8_response({'ok':False,'error':str(exc)},400)

@app.route('/api/marketing-intelligence/campaigns/<campaign_id>/channels/<channel>/reanalyze', methods=['POST'])
def phase5_3_reanalyze_channel_api(campaign_id,channel):
    try: return json_utf8_response({'ok':True,'channel':_phase5_3_service().reanalyze_channel(campaign_id,channel)})
    except ValueError as exc: return json_utf8_response({'ok':False,'error':str(exc)},400)

# Phase 5-4 Content Intelligence

def _phase5_4_service():
    from campaign_operations_store import CampaignOperationsStore
    from marketing_metric_store import MarketingMetricStore
    from campaign_performance_store import CampaignPerformanceStore
    from channel_intelligence_store import ChannelIntelligenceStore
    from content_intelligence_store import ContentIntelligenceStore
    from content_intelligence_service import ContentIntelligenceService
    ops=CampaignOperationsStore(memory_store); metrics=MarketingMetricStore(memory_store); performance=CampaignPerformanceStore(memory_store); channels=ChannelIntelligenceStore(memory_store); contents=ContentIntelligenceStore(memory_store)
    return ContentIntelligenceService(memory_store,metrics,performance,channels,contents,ops)

@app.route('/api/marketing-intelligence/campaigns/<campaign_id>/contents', methods=['GET'])
def phase5_4_campaign_contents_api(campaign_id):
    try:
        if memory_store.get_campaign(campaign_id) is None: raise ValueError('CAMPAIGN_NOT_FOUND')
        return json_utf8_response({'ok':True,'contents':_phase5_4_service().get_campaign_contents(campaign_id)})
    except ValueError as exc:return json_utf8_response({'ok':False,'error':str(exc)},404)

@app.route('/api/marketing-intelligence/campaigns/<campaign_id>/contents/<path:content_ref>', methods=['GET'])
def phase5_4_campaign_content_api(campaign_id,content_ref):
    try:return json_utf8_response({'ok':True,'content':_phase5_4_service().get_campaign_content(campaign_id,content_ref)})
    except ValueError as exc:return json_utf8_response({'ok':False,'error':str(exc)},400)

@app.route('/api/marketing-intelligence/campaigns/<campaign_id>/contents/<path:content_ref>/trend', methods=['GET'])
def phase5_4_content_trend_api(campaign_id,content_ref):
    try:return json_utf8_response({'ok':True,'trend':_phase5_4_service().get_content_trend(campaign_id,content_ref)})
    except ValueError as exc:return json_utf8_response({'ok':False,'error':str(exc)},400)

@app.route('/api/marketing-intelligence/campaigns/<campaign_id>/contents/<path:content_ref>/comparison', methods=['GET'])
def phase5_4_content_comparison_api(campaign_id,content_ref):
    try:return json_utf8_response({'ok':True,'comparison':_phase5_4_service().get_content_comparison(campaign_id,content_ref)})
    except ValueError as exc:return json_utf8_response({'ok':False,'error':str(exc)},400)

@app.route('/api/marketing-intelligence/content/overview', methods=['GET'])
def phase5_4_content_overview_api():return json_utf8_response({'ok':True,'overview':_phase5_4_service().get_content_overview()})

@app.route('/api/marketing-intelligence/campaigns/<campaign_id>/contents/analyze', methods=['POST'])
def phase5_4_analyze_contents_api(campaign_id):
    try:return json_utf8_response({'ok':True,'contents':_phase5_4_service().analyze_campaign_contents(campaign_id)})
    except ValueError as exc:return json_utf8_response({'ok':False,'error':str(exc)},400)

@app.route('/api/marketing-intelligence/campaigns/<campaign_id>/contents/<path:content_ref>/reanalyze', methods=['POST'])
def phase5_4_reanalyze_content_api(campaign_id,content_ref):
    try:
        payload=request.get_json(silent=True) or {}; channel=str(payload.get('channel') or '').upper(); version=str(payload.get('content_version') or 'v1')
        if not channel: raise ValueError('CHANNEL_REQUIRED')
        return json_utf8_response({'ok':True,'content':_phase5_4_service().reanalyze_content(campaign_id,channel,content_ref,version)})
    except ValueError as exc:return json_utf8_response({'ok':False,'error':str(exc)},400)

# Phase 5-5 Lead & Conversion Intelligence

def _phase5_5_service():
    from campaign_operations_store import CampaignOperationsStore
    from marketing_metric_store import MarketingMetricStore
    from campaign_performance_store import CampaignPerformanceStore
    from channel_intelligence_store import ChannelIntelligenceStore
    from content_intelligence_store import ContentIntelligenceStore
    from lead_conversion_store import LeadConversionStore
    from lead_conversion_service import LeadConversionService
    ops=CampaignOperationsStore(memory_store); metrics=MarketingMetricStore(memory_store); performance=CampaignPerformanceStore(memory_store); channels=ChannelIntelligenceStore(memory_store); contents=ContentIntelligenceStore(memory_store); funnels=LeadConversionStore(memory_store)
    return LeadConversionService(memory_store,metrics,performance,channels,contents,funnels,ops)

@app.route('/api/marketing-intelligence/campaigns/<campaign_id>/funnel', methods=['GET'])
def phase5_5_campaign_funnel_api(campaign_id):
    try:
        if memory_store.get_campaign(campaign_id) is None: raise ValueError('CAMPAIGN_NOT_FOUND')
        return json_utf8_response({'ok':True,'funnel':_phase5_5_service().get_campaign_funnel(campaign_id)})
    except ValueError as exc:return json_utf8_response({'ok':False,'error':str(exc)},404)

@app.route('/api/marketing-intelligence/campaigns/<campaign_id>/funnel/channels', methods=['GET'])
def phase5_5_campaign_funnel_channels_api(campaign_id):
    try:return json_utf8_response({'ok':True,'channels':_phase5_5_service().get_campaign_funnel_channels(campaign_id)})
    except ValueError as exc:return json_utf8_response({'ok':False,'error':str(exc)},400)

@app.route('/api/marketing-intelligence/campaigns/<campaign_id>/funnel/channels/<channel>', methods=['GET'])
def phase5_5_campaign_channel_funnel_api(campaign_id,channel):
    try:return json_utf8_response({'ok':True,'funnel':_phase5_5_service().get_campaign_channel_funnel(campaign_id,channel)})
    except ValueError as exc:return json_utf8_response({'ok':False,'error':str(exc)},400)

@app.route('/api/marketing-intelligence/campaigns/<campaign_id>/funnel/contents/<path:content_ref>', methods=['GET'])
def phase5_5_campaign_content_funnel_api(campaign_id,content_ref):
    try:return json_utf8_response({'ok':True,'funnel':_phase5_5_service().get_campaign_content_funnel(campaign_id,content_ref)})
    except ValueError as exc:return json_utf8_response({'ok':False,'error':str(exc)},400)

@app.route('/api/marketing-intelligence/campaigns/<campaign_id>/funnel/comparison', methods=['GET'])
def phase5_5_campaign_funnel_comparison_api(campaign_id):
    try:return json_utf8_response({'ok':True,'comparison':_phase5_5_service().get_campaign_funnel_comparison(campaign_id)})
    except ValueError as exc:return json_utf8_response({'ok':False,'error':str(exc)},400)

@app.route('/api/marketing-intelligence/funnel/overview', methods=['GET'])
def phase5_5_funnel_overview_api():return json_utf8_response({'ok':True,'overview':_phase5_5_service().get_funnel_overview()})

@app.route('/api/marketing-intelligence/campaigns/<campaign_id>/funnel/analyze', methods=['POST'])
def phase5_5_analyze_funnel_api(campaign_id):
    try:return json_utf8_response({'ok':True,'funnel':_phase5_5_service().analyze_campaign_funnel_scopes(campaign_id)})
    except ValueError as exc:return json_utf8_response({'ok':False,'error':str(exc)},400)

@app.route('/api/marketing-intelligence/campaigns/<campaign_id>/funnel/reanalyze', methods=['POST'])
def phase5_5_reanalyze_funnel_api(campaign_id):
    try:return json_utf8_response({'ok':True,'funnel':_phase5_5_service().analyze_campaign_funnel_scopes(campaign_id)})
    except ValueError as exc:return json_utf8_response({'ok':False,'error':str(exc)},400)

# Phase 5-6 Cost & ROI Intelligence — aggregate simulated analysis only.
def _phase5_6_service():
    from campaign_operations_store import CampaignOperationsStore
    from marketing_metric_store import MarketingMetricStore
    from campaign_performance_store import CampaignPerformanceStore
    from channel_intelligence_store import ChannelIntelligenceStore
    from content_intelligence_store import ContentIntelligenceStore
    from lead_conversion_store import LeadConversionStore
    from cost_roi_store import CostROIStore
    from cost_roi_service import CostROIService
    ops=CampaignOperationsStore(memory_store);metrics=MarketingMetricStore(memory_store);performance=CampaignPerformanceStore(memory_store);channels=ChannelIntelligenceStore(memory_store);contents=ContentIntelligenceStore(memory_store);funnels=LeadConversionStore(memory_store);costs=CostROIStore(memory_store)
    return CostROIService(memory_store,metrics,performance,channels,contents,funnels,costs,ops)

@app.route('/api/marketing-intelligence/campaigns/<campaign_id>/cost-roi', methods=['GET'])
def phase5_6_campaign_cost_roi_api(campaign_id):
    try:return json_utf8_response({'ok':True,'cost_roi':_phase5_6_service().get_campaign_cost_roi(campaign_id)})
    except ValueError as exc:return json_utf8_response({'ok':False,'error':str(exc)},400)

@app.route('/api/marketing-intelligence/campaigns/<campaign_id>/cost-roi/channels', methods=['GET'])
def phase5_6_campaign_cost_roi_channels_api(campaign_id):
    try:return json_utf8_response({'ok':True,'channels':_phase5_6_service().get_campaign_cost_roi_channels(campaign_id)})
    except ValueError as exc:return json_utf8_response({'ok':False,'error':str(exc)},400)

@app.route('/api/marketing-intelligence/campaigns/<campaign_id>/cost-roi/channels/<channel>', methods=['GET'])
def phase5_6_campaign_channel_cost_roi_api(campaign_id,channel):
    try:return json_utf8_response({'ok':True,'cost_roi':_phase5_6_service().get_campaign_channel_cost_roi(campaign_id,channel)})
    except ValueError as exc:return json_utf8_response({'ok':False,'error':str(exc)},400)

@app.route('/api/marketing-intelligence/campaigns/<campaign_id>/cost-roi/contents/<path:content_ref>', methods=['GET'])
def phase5_6_campaign_content_cost_roi_api(campaign_id,content_ref):
    try:return json_utf8_response({'ok':True,'cost_roi':_phase5_6_service().get_campaign_content_cost_roi(campaign_id,content_ref)})
    except ValueError as exc:return json_utf8_response({'ok':False,'error':str(exc)},400)

@app.route('/api/marketing-intelligence/campaigns/<campaign_id>/cost-roi/comparison', methods=['GET'])
def phase5_6_campaign_cost_roi_comparison_api(campaign_id):
    try:return json_utf8_response({'ok':True,'comparison':_phase5_6_service().get_campaign_cost_roi_comparison(campaign_id)})
    except ValueError as exc:return json_utf8_response({'ok':False,'error':str(exc)},400)

@app.route('/api/marketing-intelligence/cost-roi/overview', methods=['GET'])
def phase5_6_cost_roi_overview_api():return json_utf8_response({'ok':True,'overview':_phase5_6_service().get_cost_roi_overview()})

@app.route('/api/marketing-intelligence/campaigns/<campaign_id>/cost-roi/analyze', methods=['POST'])
def phase5_6_analyze_cost_roi_api(campaign_id):
    try:return json_utf8_response({'ok':True,'cost_roi':_phase5_6_service().analyze_campaign_cost_roi_scopes(campaign_id)})
    except ValueError as exc:return json_utf8_response({'ok':False,'error':str(exc)},400)

@app.route('/api/marketing-intelligence/campaigns/<campaign_id>/cost-roi/reanalyze', methods=['POST'])
def phase5_6_reanalyze_cost_roi_api(campaign_id):
    try:return json_utf8_response({'ok':True,'cost_roi':_phase5_6_service().analyze_campaign_cost_roi_scopes(campaign_id)})
    except ValueError as exc:return json_utf8_response({'ok':False,'error':str(exc)},400)

# Phase 5-7 Recommendation Engine — deterministic, advisory-only.
def _phase5_7_service():
    from campaign_performance_store import CampaignPerformanceStore
    from channel_intelligence_store import ChannelIntelligenceStore
    from content_intelligence_store import ContentIntelligenceStore
    from lead_conversion_store import LeadConversionStore
    from cost_roi_store import CostROIStore
    from recommendation_store import RecommendationStore
    from recommendation_service import RecommendationService
    return RecommendationService(
        memory_store,
        RecommendationStore(memory_store),
        CampaignPerformanceStore(memory_store),
        ChannelIntelligenceStore(memory_store),
        ContentIntelligenceStore(memory_store),
        LeadConversionStore(memory_store),
        CostROIStore(memory_store),
    )

@app.route('/api/marketing-intelligence/campaigns/<campaign_id>/recommendations', methods=['GET'])
def phase5_7_campaign_recommendations_api(campaign_id):
    try:return json_utf8_response({'ok':True,'recommendations':_phase5_7_service().get_campaign_recommendations(campaign_id)})
    except ValueError as exc:return json_utf8_response({'ok':False,'error':str(exc)},404)

@app.route('/api/marketing-intelligence/campaigns/<campaign_id>/recommendations/<recommendation_id>', methods=['GET'])
def phase5_7_recommendation_detail_api(campaign_id,recommendation_id):
    try:return json_utf8_response({'ok':True,'recommendation':_phase5_7_service().get_recommendation_detail(campaign_id,recommendation_id)})
    except ValueError as exc:return json_utf8_response({'ok':False,'error':str(exc)},404)

@app.route('/api/marketing-intelligence/recommendations/overview', methods=['GET'])
def phase5_7_recommendation_overview_api():return json_utf8_response({'ok':True,'overview':_phase5_7_service().get_recommendation_overview()})

@app.route('/api/marketing-intelligence/campaigns/<campaign_id>/recommendations/analyze', methods=['POST'])
def phase5_7_analyze_recommendations_api(campaign_id):
    try:return json_utf8_response({'ok':True,'recommendations':_phase5_7_service().analyze_campaign_recommendations(campaign_id)})
    except ValueError as exc:return json_utf8_response({'ok':False,'error':str(exc)},400)

@app.route('/api/marketing-intelligence/campaigns/<campaign_id>/recommendations/reanalyze', methods=['POST'])
def phase5_7_reanalyze_recommendations_api(campaign_id):
    try:return json_utf8_response({'ok':True,'recommendations':_phase5_7_service().analyze_campaign_recommendations(campaign_id)})
    except ValueError as exc:return json_utf8_response({'ok':False,'error':str(exc)},400)

@app.route('/api/marketing-intelligence/recommendations/<recommendation_id>/acknowledge', methods=['POST'])
def phase5_7_acknowledge_recommendation_api(recommendation_id):
    try:
        payload=request.get_json(silent=True) or {};actor=str(payload.get('actor') or 'MARKETING_MANAGER');note=str(payload.get('note') or '')
        return json_utf8_response({'ok':True,'recommendation':_phase5_7_service().acknowledge_recommendation(recommendation_id,actor=actor,note=note)})
    except ValueError as exc:return json_utf8_response({'ok':False,'error':str(exc)},400)

@app.route('/api/marketing-intelligence/recommendations/<recommendation_id>/dismiss', methods=['POST'])
def phase5_7_dismiss_recommendation_api(recommendation_id):
    try:
        payload=request.get_json(silent=True) or {};actor=str(payload.get('actor') or 'MARKETING_MANAGER');note=str(payload.get('note') or '')
        return json_utf8_response({'ok':True,'recommendation':_phase5_7_service().dismiss_recommendation(recommendation_id,actor=actor,note=note)})
    except ValueError as exc:return json_utf8_response({'ok':False,'error':str(exc)},400)




# OPS-009 Comment → Lead — governed lead-candidate bridge only.
def _ops009_comment_lead_candidate_service():
    from comment_center_store import CommentCenterStore
    from comment_center_service import CommentCenterService
    from comment_lead_candidate_store import (
        CommentLeadCandidateStore,
    )
    from comment_lead_candidate_service import (
        CommentLeadCandidateService,
    )

    comment_service = CommentCenterService(
        CommentCenterStore(
            memory_store
        )
    )

    return CommentLeadCandidateService(
        store=CommentLeadCandidateStore(
            memory_store
        ),
        comment_service=comment_service,
    )


@app.route(
    '/api/comment-lead-candidates',
    methods=['GET'],
)
def ops009_comment_lead_candidate_list_api():
    try:
        service = (
            _ops009_comment_lead_candidate_service()
        )

        return json_utf8_response(
            {
                'ok':True,
                'comment_lead_candidates':
                    service.list_candidates(
                        state=request.args.get(
                            'state'
                        ),
                        campaign_id=request.args.get(
                            'campaign_id'
                        ),
                        content_id=request.args.get(
                            'content_id'
                        ),
                        provider=request.args.get(
                            'provider'
                        ),
                        comment_id=request.args.get(
                            'comment_id'
                        ),
                    ),
            }
        )

    except ValueError as exc:
        return json_utf8_response(
            {
                'ok':False,
                'error':str(exc),
            },
            400,
        )


@app.route(
    '/api/comment-center/comments/<comment_id>/lead-candidate',
    methods=['POST'],
)
def ops009_comment_lead_candidate_create_api(comment_id):
    try:
        result = (
            _ops009_comment_lead_candidate_service()
            .create_from_comment(
                comment_id
            )
        )

        return json_utf8_response(
            {
                'ok':True,
                'comment_lead_candidate':
                    result,
            },
            (
                201
                if result.get(
                    'result'
                )
                == 'CREATED'
                else 200
            ),
        )

    except ValueError as exc:
        return json_utf8_response(
            {
                'ok':False,
                'error':str(exc),
            },
            400,
        )


@app.route(
    '/api/comment-lead-candidates/<candidate_id>',
    methods=['GET'],
)
def ops009_comment_lead_candidate_get_api(candidate_id):
    try:
        return json_utf8_response(
            {
                'ok':True,
                'comment_lead_candidate':
                    _ops009_comment_lead_candidate_service()
                    .get_candidate(
                        candidate_id
                    ),
            }
        )

    except ValueError as exc:
        return json_utf8_response(
            {
                'ok':False,
                'error':str(exc),
            },
            404,
        )


@app.route(
    '/api/comment-lead-candidates/<candidate_id>/reviews',
    methods=['POST'],
)
def ops009_comment_lead_candidate_review_api(candidate_id):
    try:
        payload = (
            request.get_json(
                silent=True
            )
            or {}
        )

        return json_utf8_response(
            {
                'ok':True,
                'comment_lead_candidate':
                    _ops009_comment_lead_candidate_service()
                    .review_candidate(
                        candidate_id,
                        payload,
                    ),
            },
            201,
        )

    except ValueError as exc:
        return json_utf8_response(
            {
                'ok':False,
                'error':str(exc),
            },
            400,
        )


@app.route(
    '/api/comment-lead-candidates/<candidate_id>/promotion-readiness',
    methods=['GET'],
)
def ops009_comment_lead_candidate_promotion_readiness_api(candidate_id):
    try:
        return json_utf8_response(
            {
                'ok':True,
                'comment_lead_candidate':
                    _ops009_comment_lead_candidate_service()
                    .promotion_readiness(
                        candidate_id
                    ),
            }
        )

    except ValueError as exc:
        return json_utf8_response(
            {
                'ok':False,
                'error':str(exc),
            },
            404,
        )


# OPS-008 Comment Center — internal operational core only.
def _ops008_comment_center_service():
    from comment_center_store import CommentCenterStore
    from comment_center_service import CommentCenterService

    return CommentCenterService(
        CommentCenterStore(
            memory_store
        )
    )


@app.route(
    '/api/comment-center/comments',
    methods=['GET'],
)
def ops008_comment_center_list_api():
    try:
        service = _ops008_comment_center_service()

        return json_utf8_response(
            {
                'ok':True,
                'comment_center':
                    service.list_comments(
                        provider=request.args.get(
                            'provider'
                        ),
                        state=request.args.get(
                            'state'
                        ),
                        campaign_id=request.args.get(
                            'campaign_id'
                        ),
                        content_id=request.args.get(
                            'content_id'
                        ),
                    ),
            }
        )

    except ValueError as exc:
        return json_utf8_response(
            {
                'ok':False,
                'error':str(exc),
            },
            400,
        )


@app.route(
    '/api/comment-center/comments',
    methods=['POST'],
)
def ops008_comment_center_receive_api():
    try:
        payload = (
            request.get_json(
                silent=True
            )
            or {}
        )

        result = (
            _ops008_comment_center_service()
            .receive_comment(
                payload
            )
        )

        return json_utf8_response(
            {
                'ok':True,
                'comment_center':
                    result,
            },
            (
                201
                if result.get(
                    'result'
                )
                == 'CREATED'
                else 200
            ),
        )

    except ValueError as exc:
        return json_utf8_response(
            {
                'ok':False,
                'error':str(exc),
            },
            400,
        )


@app.route(
    '/api/comment-center/comments/<comment_id>',
    methods=['GET'],
)
def ops008_comment_center_get_api(comment_id):
    try:
        return json_utf8_response(
            {
                'ok':True,
                'comment_center':
                    _ops008_comment_center_service()
                    .get_comment(
                        comment_id
                    ),
            }
        )

    except ValueError as exc:
        return json_utf8_response(
            {
                'ok':False,
                'error':str(exc),
            },
            404,
        )


@app.route(
    '/api/comment-center/comments/<comment_id>/classifications',
    methods=['POST'],
)
def ops008_comment_center_classify_api(comment_id):
    try:
        payload = (
            request.get_json(
                silent=True
            )
            or {}
        )

        return json_utf8_response(
            {
                'ok':True,
                'comment_center':
                    _ops008_comment_center_service()
                    .classify_comment(
                        comment_id,
                        payload,
                    ),
            },
            201,
        )

    except ValueError as exc:
        return json_utf8_response(
            {
                'ok':False,
                'error':str(exc),
            },
            400,
        )


@app.route(
    '/api/comment-center/comments/<comment_id>/reply-drafts',
    methods=['POST'],
)
def ops008_comment_center_reply_draft_api(comment_id):
    try:
        payload = (
            request.get_json(
                silent=True
            )
            or {}
        )

        return json_utf8_response(
            {
                'ok':True,
                'comment_center':
                    _ops008_comment_center_service()
                    .create_reply_draft(
                        comment_id,
                        payload,
                    ),
            },
            201,
        )

    except ValueError as exc:
        return json_utf8_response(
            {
                'ok':False,
                'error':str(exc),
            },
            400,
        )


@app.route(
    '/api/comment-center/reply-drafts/<draft_id>',
    methods=['PATCH'],
)
def ops008_comment_center_reply_draft_state_api(draft_id):
    try:
        payload = (
            request.get_json(
                silent=True
            )
            or {}
        )

        return json_utf8_response(
            {
                'ok':True,
                'comment_center':
                    _ops008_comment_center_service()
                    .set_reply_draft_state(
                        draft_id,
                        payload,
                    ),
            }
        )

    except ValueError as exc:
        return json_utf8_response(
            {
                'ok':False,
                'error':str(exc),
            },
            400,
        )


@app.route(
    '/api/comment-center/comments/<comment_id>/state',
    methods=['PATCH'],
)
def ops008_comment_center_state_api(comment_id):
    try:
        payload = (
            request.get_json(
                silent=True
            )
            or {}
        )

        return json_utf8_response(
            {
                'ok':True,
                'comment_center':
                    _ops008_comment_center_service()
                    .set_comment_state(
                        comment_id,
                        payload.get(
                            'state'
                        ),
                    ),
            }
        )

    except ValueError as exc:
        return json_utf8_response(
            {
                'ok':False,
                'error':str(exc),
            },
            400,
        )


@app.route(
    '/api/comment-center/comments/<comment_id>/downstream-advisory',
    methods=['GET'],
)
def ops008_comment_center_downstream_advisory_api(comment_id):
    try:
        return json_utf8_response(
            {
                'ok':True,
                'comment_center':
                    _ops008_comment_center_service()
                    .downstream_advisory(
                        comment_id
                    ),
            }
        )

    except ValueError as exc:
        return json_utf8_response(
            {
                'ok':False,
                'error':str(exc),
            },
            404,
        )


# OPS-007 Feedback Loop — explicit advisory orchestration only.
def _ops007_feedback_loop_service():
    from pathlib import Path
    from feedback_loop_service import FeedbackLoopService
    from marketing_metric_store import MarketingMetricStore
    from content_performance_learning_store import (
        ContentPerformanceLearningStore,
    )
    from content_performance_learning_service import (
        ContentPerformanceLearningService,
    )

    learning_db = Path(__file__).with_name(
        'content_learning.db'
    )

    learning_service = None

    if learning_db.exists():
        learning_service = ContentPerformanceLearningService(
            ContentPerformanceLearningStore(
                learning_db
            )
        )

    return FeedbackLoopService(
        metric_store=MarketingMetricStore(memory_store),
        intelligence_service=_phase5_1_service(),
        performance_service=_phase5_2_service(),
        learning_service=learning_service,
        recommendation_service=_phase5_7_service(),
    )


@app.route(
    '/api/marketing-intelligence/campaigns/<campaign_id>/feedback-loop',
    methods=['GET'],
)
def ops007_feedback_loop_read_api(campaign_id):
    try:
        if memory_store.get_campaign(campaign_id) is None:
            raise ValueError('CAMPAIGN_NOT_FOUND')

        return json_utf8_response(
            {
                'ok':True,
                'feedback_loop':
                    _ops007_feedback_loop_service()
                    .read(campaign_id),
            }
        )

    except ValueError as exc:
        return json_utf8_response(
            {
                'ok':False,
                'error':str(exc),
            },
            404,
        )


@app.route(
    '/api/marketing-intelligence/campaigns/<campaign_id>/feedback-loop/run',
    methods=['POST'],
)
def ops007_feedback_loop_run_api(campaign_id):
    try:
        if memory_store.get_campaign(campaign_id) is None:
            raise ValueError('CAMPAIGN_NOT_FOUND')

        result = (
            _ops007_feedback_loop_service()
            .run(campaign_id)
        )

        status_code = (
            409
            if result.get('result') == 'BLOCKED'
            else 200
        )

        return json_utf8_response(
            {
                'ok':result.get('result') != 'BLOCKED',
                'feedback_loop':result,
            },
            status_code,
        )

    except ValueError as exc:
        return json_utf8_response(
            {
                'ok':False,
                'error':str(exc),
            },
            400,
        )


# Phase 5-8 Governed Optimization Loop — human approval, internal-only execution.
def _phase5_8_service():
    from recommendation_store import RecommendationStore
    from optimization_store import OptimizationStore
    from optimization_service import OptimizationService
    return OptimizationService(memory_store, OptimizationStore(memory_store), RecommendationStore(memory_store))

@app.route('/api/marketing-intelligence/campaigns/<campaign_id>/optimizations', methods=['GET'])
def phase5_8_campaign_optimizations_api(campaign_id):
    try:return json_utf8_response({'ok':True,'optimizations':_phase5_8_service().get_campaign_optimizations(campaign_id)})
    except ValueError as exc:return json_utf8_response({'ok':False,'error':str(exc)},404)

@app.route('/api/marketing-intelligence/optimizations/<optimization_id>', methods=['GET'])
def phase5_8_optimization_detail_api(optimization_id):
    try:return json_utf8_response({'ok':True,'optimization':_phase5_8_service().get_optimization_detail(optimization_id)})
    except ValueError as exc:return json_utf8_response({'ok':False,'error':str(exc)},404)

@app.route('/api/marketing-intelligence/recommendations/<recommendation_id>/optimizations', methods=['POST'])
def phase5_8_create_optimization_api(recommendation_id):
    try:
        payload=request.get_json(silent=True) or {};actor=str(payload.get('actor_id') or '').strip();role=str(payload.get('actor_role') or '').strip();
        if not actor or not role:raise ValueError('OPTIMIZATION_REQUESTER_IDENTITY_REQUIRED')
        return json_utf8_response({'ok':True,'optimization':_phase5_8_service().create_optimization_proposal(recommendation_id,requested_by=actor,requested_role=role)},201)
    except ValueError as exc:return json_utf8_response({'ok':False,'error':str(exc)},400)

@app.route('/api/marketing-intelligence/optimizations/<optimization_id>/impact-preview', methods=['POST'])
def phase5_8_impact_preview_api(optimization_id):
    try:return json_utf8_response({'ok':True,'impact_preview':_phase5_8_service().build_impact_preview(optimization_id)})
    except ValueError as exc:return json_utf8_response({'ok':False,'error':str(exc)},400)

@app.route('/api/marketing-intelligence/optimizations/<optimization_id>/request-approval', methods=['POST'])
def phase5_8_request_approval_api(optimization_id):
    try:
        payload=request.get_json(silent=True) or {};actor=str(payload.get('actor_id') or '').strip();role=str(payload.get('actor_role') or '').strip();
        if not actor or not role:raise ValueError('OPTIMIZATION_ACTOR_IDENTITY_REQUIRED')
        return json_utf8_response({'ok':True,'optimization':_phase5_8_service().request_optimization_approval(optimization_id,actor_id=actor,actor_role=role)})
    except ValueError as exc:return json_utf8_response({'ok':False,'error':str(exc)},400)

@app.route('/api/marketing-intelligence/optimizations/<optimization_id>/approve', methods=['POST'])
def phase5_8_approve_api(optimization_id):
    try:
        payload=request.get_json(silent=True) or {};aid=str(payload.get('approver_id') or '').strip();role=str(payload.get('approver_role') or '').strip();
        if not aid or not role:raise ValueError('OPTIMIZATION_APPROVER_IDENTITY_REQUIRED')
        return json_utf8_response({'ok':True,'approval':_phase5_8_service().approve_optimization(optimization_id,approver_id=aid,approver_role=role,note=str(payload.get('note') or ''))})
    except ValueError as exc:return json_utf8_response({'ok':False,'error':str(exc)},400)

@app.route('/api/marketing-intelligence/optimizations/<optimization_id>/reject', methods=['POST'])
def phase5_8_reject_api(optimization_id):
    try:
        payload=request.get_json(silent=True) or {};aid=str(payload.get('approver_id') or '').strip();role=str(payload.get('approver_role') or '').strip();
        if not aid or not role:raise ValueError('OPTIMIZATION_APPROVER_IDENTITY_REQUIRED')
        return json_utf8_response({'ok':True,'approval':_phase5_8_service().reject_optimization(optimization_id,approver_id=aid,approver_role=role,note=str(payload.get('note') or ''))})
    except ValueError as exc:return json_utf8_response({'ok':False,'error':str(exc)},400)

@app.route('/api/marketing-intelligence/optimizations/<optimization_id>/revoke-approval', methods=['POST'])
def phase5_8_revoke_api(optimization_id):
    try:
        payload=request.get_json(silent=True) or {};aid=str(payload.get('approver_id') or '').strip();role=str(payload.get('approver_role') or '').strip();
        if not aid or not role:raise ValueError('OPTIMIZATION_APPROVER_IDENTITY_REQUIRED')
        return json_utf8_response({'ok':True,'approval':_phase5_8_service().revoke_optimization_approval(optimization_id,approver_id=aid,approver_role=role,note=str(payload.get('note') or ''))})
    except ValueError as exc:return json_utf8_response({'ok':False,'error':str(exc)},400)

@app.route('/api/marketing-intelligence/optimizations/<optimization_id>/execute', methods=['POST'])
def phase5_8_execute_api(optimization_id):
    try:
        payload=request.get_json(silent=True) or {};actor=str(payload.get('actor_id') or '').strip();role=str(payload.get('actor_role') or '').strip();
        if not actor or not role:raise ValueError('OPTIMIZATION_ACTOR_IDENTITY_REQUIRED')
        return json_utf8_response({'ok':True,'execution_receipt':_phase5_8_service().execute_approved_optimization(optimization_id,actor_id=actor,actor_role=role)})
    except ValueError as exc:return json_utf8_response({'ok':False,'error':str(exc)},409)

@app.route('/api/marketing-intelligence/optimizations/<optimization_id>/verify', methods=['POST'])
def phase5_8_verify_api(optimization_id):
    try:return json_utf8_response({'ok':True,'verification':_phase5_8_service().verify_optimization_execution(optimization_id)})
    except ValueError as exc:return json_utf8_response({'ok':False,'error':str(exc)},409)

@app.route('/api/marketing-intelligence/optimizations/<optimization_id>/rollback', methods=['POST'])
def phase5_8_rollback_api(optimization_id):
    try:
        payload=request.get_json(silent=True) or {};actor=str(payload.get('actor_id') or '').strip();role=str(payload.get('actor_role') or '').strip();
        if not actor or not role:raise ValueError('OPTIMIZATION_ACTOR_IDENTITY_REQUIRED')
        return json_utf8_response({'ok':True,'rollback_receipt':_phase5_8_service().rollback_optimization(optimization_id,actor_id=actor,actor_role=role)})
    except ValueError as exc:return json_utf8_response({'ok':False,'error':str(exc)},409)

# Phase 5-9 Intelligence Dashboard — deterministic read-only executive projection.
def _phase5_9_service():
    from intelligence_dashboard_store import IntelligenceDashboardStore
    from intelligence_dashboard_service import IntelligenceDashboardService
    return IntelligenceDashboardService(memory_store, IntelligenceDashboardStore(memory_store))


# OPS-011 GOVERNANCE COORDINATION API START
def _ops011_call_canonical_get(path):
    selected = None
    for rule in app.url_map.iter_rules():
        if rule.rule == path and "GET" in (rule.methods or set()):
            selected = rule
            break

    if selected is None:
        raise RuntimeError(
            "OPS011_CANONICAL_GET_ROUTE_NOT_FOUND:" + str(path)
        )

    view = app.view_functions.get(selected.endpoint)
    if view is None:
        raise RuntimeError(
            "OPS011_CANONICAL_VIEW_NOT_FOUND:" + str(selected.endpoint)
        )

    with app.test_request_context(path, method="GET"):
        response = app.make_response(view())
        payload = response.get_json(silent=True)
        if response.status_code >= 400 or payload is None:
            raise RuntimeError(
                "OPS011_CANONICAL_GET_FAILED:"
                + str(path)
                + ":"
                + str(response.status_code)
            )
        return payload


@app.route(
    '/api/governance/decision-queue',
    methods=['GET'],
)
def ops011_governance_decision_queue_api():
    from governance_coordination_service import (
        GovernanceCoordinationService,
    )
    from src.foundations.governance_coordination_contracts import (
        CANONICAL_SOURCE_PATHS,
    )

    source_payloads = {}

    for source_name, source_path in CANONICAL_SOURCE_PATHS.items():
        try:
            source_payloads[source_name] = (
                _ops011_call_canonical_get(source_path)
            )
        except Exception as exc:
            source_payloads[source_name] = {
                "ok": False,
                "source_error": str(exc),
            }

    result = GovernanceCoordinationService().build_decision_queue(
        campaign_dashboard=source_payloads.get("CAMPAIGN_DASHBOARD"),
        optimization_dashboard=source_payloads.get("OPTIMIZATION_DASHBOARD"),
        comments=source_payloads.get("COMMENT_CENTER"),
        lead_candidates=source_payloads.get("LEAD_CANDIDATES"),
    )

    result["sources"] = {
        name: {
            "ok": bool(payload.get("ok", True))
            if isinstance(payload, dict)
            else True,
            "path": CANONICAL_SOURCE_PATHS[name],
        }
        for name, payload in source_payloads.items()
    }

    result["governance"] = {
        "domain_state_owned": False,
        "direct_db_mutation": False,
        "direct_state_mutation": False,
        "direct_connector_call": False,
        "direct_secret_access": False,
        "cross_role_authority": False,
        "human_authority_bypass": False,
        "actions_executed_by_queue": False,
    }

    return json_utf8_response(result)
# OPS-011 GOVERNANCE COORDINATION API END


@app.route('/api/marketing-intelligence/dashboard', methods=['GET'])
def phase5_9_dashboard_api():
    return json_utf8_response({'ok':True,'dashboard':_phase5_9_service().build_intelligence_dashboard()})

@app.route('/api/marketing-intelligence/dashboard/executive', methods=['GET'])
def phase5_9_dashboard_executive_api():
    d=_phase5_9_service().build_intelligence_dashboard();return json_utf8_response({'ok':True,'executive':d['executive_pulse'],'dashboard_state':d['dashboard_state']})

@app.route('/api/marketing-intelligence/dashboard/attention', methods=['GET'])
def phase5_9_dashboard_attention_api():
    d=_phase5_9_service().build_intelligence_dashboard();return json_utf8_response({'ok':True,'attention':d['attention_required']})

@app.route('/api/marketing-intelligence/dashboard/campaigns', methods=['GET'])
def phase5_9_dashboard_campaigns_api():
    d=_phase5_9_service().build_intelligence_dashboard();return json_utf8_response({'ok':True,'campaigns':d['campaigns']})

@app.route('/api/marketing-intelligence/dashboard/channels', methods=['GET'])
def phase5_9_dashboard_channels_api():
    d=_phase5_9_service().build_intelligence_dashboard();return json_utf8_response({'ok':True,'channels':d['channels']})

@app.route('/api/marketing-intelligence/dashboard/content', methods=['GET'])
def phase5_9_dashboard_content_api():
    d=_phase5_9_service().build_intelligence_dashboard();return json_utf8_response({'ok':True,'content':d['contents']})

@app.route('/api/marketing-intelligence/dashboard/funnel', methods=['GET'])
def phase5_9_dashboard_funnel_api():
    d=_phase5_9_service().build_intelligence_dashboard();return json_utf8_response({'ok':True,'funnel':d['funnels']})

@app.route('/api/marketing-intelligence/dashboard/cost-roi', methods=['GET'])
def phase5_9_dashboard_cost_roi_api():
    d=_phase5_9_service().build_intelligence_dashboard();return json_utf8_response({'ok':True,'cost_roi':d['cost_roi']})

@app.route('/api/marketing-intelligence/dashboard/recommendations', methods=['GET'])
def phase5_9_dashboard_recommendations_api():
    d=_phase5_9_service().build_intelligence_dashboard();return json_utf8_response({'ok':True,'recommendations':d['recommendations']})

@app.route('/api/marketing-intelligence/dashboard/optimizations', methods=['GET'])
def phase5_9_dashboard_optimizations_api():
    d=_phase5_9_service().build_intelligence_dashboard();return json_utf8_response({'ok':True,'optimizations':d['optimizations']})

@app.route('/api/marketing-intelligence/dashboard/data-quality', methods=['GET'])
def phase5_9_dashboard_data_quality_api():
    d=_phase5_9_service().build_intelligence_dashboard();return json_utf8_response({'ok':True,'data_quality':d['data_quality'],'freshness':d['freshness']})

@app.route('/api/marketing-intelligence/dashboard/refresh', methods=['POST'])
def phase5_9_dashboard_refresh_api():
    payload=request.get_json(silent=True) or {}
    return json_utf8_response({'ok':True,'dashboard':_phase5_9_service().refresh_intelligence_dashboard(actor=str(payload.get('actor') or 'SYSTEM'))})
from production_activation_api import register_phase6_1_routes
register_phase6_1_routes(app, request, json_utf8_response, memory_store)
