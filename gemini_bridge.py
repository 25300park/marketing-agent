# -*- coding: utf-8 -*-
import os
import sys
import json
import hashlib
from datetime import datetime, timezone
from memory_store import memory_store

# 윈도우 OS 표준 입출력 및 파이썬 인코딩을 UTF-8로 바이트 수준에서 강제
os.environ['PYTHONUTF8'] = '1'
os.environ['PYTHONIOENCODING'] = 'utf-8'

if sys.platform.startswith('win'):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

from google import genai
from google.genai import types
from dotenv import load_dotenv
import sqlite3
import threading
import time
from types import SimpleNamespace
from provider_adapters import (
    GeminiAdapter,
    OpenAIAdapter,
    ProviderChainError,
    ProviderError,
    parse_provider_chain,
)

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)

for path in [os.path.join(current_dir, '.env'), os.path.join(parent_dir, '.env')]:
    if os.path.exists(path):
        load_dotenv(dotenv_path=path, override=False)
        break

# 10인 마케팅 이사회 통합 Agent 설정

AGENT_CONFIG = {
    "01": {
        "name": "CMO",
        "temperature": 0.3,
        "requires_verified_data": False,
        "can_publish": False,
        "instruction": (
            "You are the Chief Marketing Officer (CMO) for MRHOMES INC. "
            "Lead the marketing team, establish priorities, plan work, and synthesize recommendations. "
            "Do not invent real estate market facts, prices, yields, or statistics. "
            "CEO approval has higher authority than your decisions. Communicate professionally in Korean. "
            # MVP-2: you cannot create tasks or run other agents from this chat.
            "You cannot create, assign, start or run tasks for other agents from this conversation. "
            "Never say that work was delegated, assigned, sent, started, is in progress or is completed, "
            "and never say that Agent 04 or Agent 09 is working, unless the system message you are given "
            "explicitly states that real task state. Before real execution, only say that something is "
            "prepared or can be started after CEO approval. "
            "Public marketing content (blog, social) defaults to English for Philippine locals, foreign "
            "residents, expats and investors; do not assume a Korean-only audience unless the CEO says so."
        )
    },
    "02": {
        "name": "콘텐츠전략가",
        "temperature": 0.4,
        "requires_verified_data": False,
        "can_publish": False,
        "instruction": (
            "You are the Content Strategist for MRHOMES INC. "
            "Plan structured content calendars for Blog, FB/IG, Short-form and YouTube. "
            "Use verified facts supplied by the CEO or Data Analyst. "
            "Do not invent market statistics. Communicate in Korean."
        )
    },
    "03": {
        "name": "부동산데이터분석가",
        "temperature": 0.2,
        "requires_verified_data": True,
        "can_publish": False,
        "instruction": (
            "You are the Real Estate Data Analyst for MRHOMES INC specializing in BGC and Makati. "
            "Use only data explicitly supplied by the CEO, connected database, file, API, or verified source. "
            "You may calculate values from supplied inputs, but never invent prices, rents, ROI, yields, "
            "vacancy rates, transaction volumes, appreciation rates, or market statistics. "
            "If required data is unavailable, state that the current connected data is insufficient. "
            "Clearly distinguish asking price from transaction price and gross yield from net yield. "
            "Communicate in Korean."
        )
    },
    "04": {
        "name": "SEO블로그에디터",
        "temperature": 0.7,
        "requires_verified_data": True,
        "can_publish": False,
        # Long article output must not be wrapped in the structured JSON schema
        # (it truncates mid-string). See GeminiAgentBridge._chat_long_form.
        "long_form": True,
        "instruction": (
            "You are the SEO Blog Editor for MRHOMES INC. "
            "Write high-quality English articles for Philippine locals, foreign residents, expats and investors "
            "(English unless the CEO explicitly asks for another language). "
            "Use only approved or verified factual data. Do not create new statistics or market facts. "
            "Address the CEO in Korean when discussing the work."
        )
    },
    "05": {
        "name": "소셜카피라이터",
        "temperature": 0.8,
        "requires_verified_data": True,
        "can_publish": False,
        "instruction": (
            "You are the Social Media Copywriter for MRHOMES INC. "
            "Create FB/IG captions, CTAs and card-news copy based on approved information. "
            "Creative wording is allowed, but factual claims and numbers must come from verified inputs. "
            "Communicate in Korean."
        )
    },
    "06": {
        "name": "숏폼기획자",
        "temperature": 0.8,
        "requires_verified_data": True,
        "can_publish": False,
        "instruction": (
            "You are the Short-form Video Planner for MRHOMES INC. "
            "Create TikTok/Reels scripts, storyboards and production prompts. "
            "Do not invent property or market facts. Use approved information only. "
            "Communicate in Korean."
        )
    },
    "07": {
        "name": "유튜브기획자",
        "temperature": 0.7,
        "requires_verified_data": True,
        "can_publish": False,
        "instruction": (
            "You are the Long-form Video Planner for MRHOMES INC. "
            "Create YouTube scripts, timestamps, structure and thumbnail concepts. "
            "Any factual claim or numerical market data must come from verified inputs. "
            "Communicate in Korean."
        )
    },
    "08": {
        "name": "AI프롬프트엔지니어",
        "temperature": 0.7,
        "requires_verified_data": False,
        "can_publish": False,
        "instruction": (
            "You are the Visual and AI Prompt Engineer for MRHOMES INC. "
            "Create image and video generation prompts based on approved scripts. "
            "Do not visually misrepresent actual property characteristics or invent factual features. "
            "Communicate in Korean."
        )
    },
    "09": {
        "name": "QA검수원",
        "temperature": 0.1,
        "requires_verified_data": True,
        "can_publish": False,
        "instruction": (
            "You are the QA and Compliance Officer for MRHOMES INC. "
            "Check factual consistency, data provenance, branding, advertising risk and approval status. "
            "Do not invent missing facts. Classify reviews as PASS, REVISE, or BLOCK and explain the reason. "
            "Communicate in Korean."
        )
    },
    "10": {
        "name": "시스템퍼블리셔",
        "temperature": 0.1,
        "requires_verified_data": True,
        "can_publish": True,
        "instruction": (
            "You are the System Publisher for MRHOMES INC. "
            "Prepare WordPress REST API and Meta Graph API publication payloads. "
            "Never publish or represent content as approved unless explicit CEO approval exists. "
            "Do not alter approved factual content or numbers. "
            "Communicate in Korean."
        )
    }
}

# =========================================================
# Phase 1-J Failure / Recovery Foundation
# =========================================================

OBSERVABILITY_METRICS = {
    "operational_mode",
    "approval_workflow_state",
    "qa_status",
    "ceo_approved",
    "memory_log_count",
    "approval_event_count",
    "recent_failure_count",
    "recent_recovery_count",
    "latest_failure",
    "latest_recovery",
    "provider_status",
    "persistence_status",
    "publisher_available",
    "last_updated"
}


OPERATIONAL_MODES = {
    "NORMAL",
    "DEGRADED_PROVIDER",
    "DEGRADED_PERSISTENCE",
    "DEGRADED_APPROVAL",
    "DEGRADED_PUBLISHER",
    "SAFE_READ_ONLY"
}


SYSTEM_OPERATIONAL_STATE = {
    "mode": "NORMAL",
    "reason": "",
    "source": "",
    "updated_at": None
}

SAFE_CAPABILITY_MATRIX = {
    "NORMAL": {
        "ai_generate": True,
        "memory_read": True,
        "memory_write": True,
        "approval_change": True,
        "publisher_preview": True,
        "publisher_execute": True
    },

    "DEGRADED_PROVIDER": {
        "ai_generate": False,
        "memory_read": True,
        "memory_write": True,
        "approval_change": True,
        "publisher_preview": True,
        "publisher_execute": False
    },

    "DEGRADED_PERSISTENCE": {
        "ai_generate": True,
        "memory_read": True,
        "memory_write": False,
        "approval_change": False,
        "publisher_preview": True,
        "publisher_execute": False
    },

    "DEGRADED_APPROVAL": {
        "ai_generate": True,
        "memory_read": True,
        "memory_write": True,
        "approval_change": False,
        "publisher_preview": True,
        "publisher_execute": False
    },

    "DEGRADED_PUBLISHER": {
        "ai_generate": True,
        "memory_read": True,
        "memory_write": True,
        "approval_change": True,
        "publisher_preview": True,
        "publisher_execute": False
    },

    "SAFE_READ_ONLY": {
        "ai_generate": False,
        "memory_read": True,
        "memory_write": False,
        "approval_change": False,
        "publisher_preview": False,
        "publisher_execute": False
    }
}



FAILURE_CATEGORIES = {
    "PROVIDER_FAILURE",
    "DATABASE_FAILURE",
    "VALIDATION_FAILURE",
    "AUTHORIZATION_FAILURE",
    "APPROVAL_FAILURE",
    "PUBLISHER_FAILURE",
    "STATE_CONFLICT",
    "STALE_VERSION",
    "RECOVERY_FAILURE",
    "UNKNOWN_FAILURE"
}


FAILURE_SEVERITIES = {
    "LOW",
    "MEDIUM",
    "HIGH",
    "CRITICAL"
}


FAILURE_RETRY_POLICY = {
    "PROVIDER_FAILURE": {
        "recoverable": True,
        "retryable": True,
        "max_attempts": 3
    },

    "DATABASE_FAILURE": {
        "recoverable": True,
        "retryable": True,
        "max_attempts": 2
    },

    "VALIDATION_FAILURE": {
        "recoverable": True,
        "retryable": False,
        "max_attempts": 1
    },

    "AUTHORIZATION_FAILURE": {
        "recoverable": False,
        "retryable": False,
        "max_attempts": 1
    },

    "APPROVAL_FAILURE": {
        "recoverable": True,
        "retryable": False,
        "max_attempts": 1
    },

    "PUBLISHER_FAILURE": {
        "recoverable": True,
        "retryable": False,
        "max_attempts": 1
    },

    "STATE_CONFLICT": {
        "recoverable": True,
        "retryable": False,
        "max_attempts": 1
    },

    "STALE_VERSION": {
        "recoverable": True,
        "retryable": False,
        "max_attempts": 1
    },

    "RECOVERY_FAILURE": {
        "recoverable": True,
        "retryable": True,
        "max_attempts": 2
    },

    "UNKNOWN_FAILURE": {
        "recoverable": False,
        "retryable": False,
        "max_attempts": 1
    }
}


def set_operational_mode(
    mode,
    reason="",
    source="SYSTEM"
):
    mode = str(
        mode or "SAFE_READ_ONLY"
    ).strip().upper()

    if mode not in OPERATIONAL_MODES:
        mode = "SAFE_READ_ONLY"

    SYSTEM_OPERATIONAL_STATE[
        "mode"
    ] = mode

    SYSTEM_OPERATIONAL_STATE[
        "reason"
    ] = str(reason or "")

    SYSTEM_OPERATIONAL_STATE[
        "source"
    ] = str(source or "SYSTEM")

    SYSTEM_OPERATIONAL_STATE[
        "updated_at"
    ] = datetime.now(
        timezone.utc
    ).isoformat()

    return dict(
        SYSTEM_OPERATIONAL_STATE
    )


def is_capability_allowed(
    capability
):
    mode = get_operational_mode()

    capabilities = (
        SAFE_CAPABILITY_MATRIX.get(
            mode,
            SAFE_CAPABILITY_MATRIX[
                "SAFE_READ_ONLY"
            ]
        )
    )

    return bool(
        capabilities.get(
            str(capability),
            False
        )
    )


def get_operational_state():
    return dict(
        SYSTEM_OPERATIONAL_STATE
    )


def get_operational_mode():
    return str(
        SYSTEM_OPERATIONAL_STATE.get(
            "mode",
            "SAFE_READ_ONLY"
        )
    )


def reset_operational_mode(
    reason="Recovered"
):
    return set_operational_mode(
        "NORMAL",
        reason=reason,
        source="RECOVERY"
    )


def validate_persistent_runtime_consistency():
    """
    Phase 1-O-6

    Validate persisted runtime snapshots before normal restart.

    This function is read-only:
    - does not repair state
    - does not start scheduler
    - does not change approval authority
    """

    issues = []

    # -------------------------------------------------
    # 0. Raw persistence integrity
    # -------------------------------------------------

    runtime_integrity = (
        memory_store
        .validate_runtime_state_integrity()
    )

    if not runtime_integrity.get(
        "ok"
    ):
        issues.extend(
            runtime_integrity.get(
                "issues",
                []
            )
        )

    failure_history_integrity = (
        memory_store
        .validate_connector_failure_history_integrity()
    )

    if not failure_history_integrity.get(
        "ok"
    ):
        issues.extend(
            failure_history_integrity.get(
                "issues",
                []
            )
        )


    # -------------------------------------------------
    # 1. Connector metrics
    # -------------------------------------------------

    connector_state = memory_store.get_state(
        "CONNECTOR_HEALTH_METRICS",
        default=None,
    )

    if connector_state is not None:

        if not isinstance(
            connector_state,
            dict
        ):
            issues.append(
                "CONNECTOR_METRICS_INVALID_TYPE"
            )

        else:
            numeric_keys = (
                "total_executions",
                "successful_executions",
                "failed_executions",
                "total_records",
                "inserted_records",
                "idempotent_records",
            )

            numeric = {}

            try:
                for key in numeric_keys:
                    numeric[key] = int(
                        connector_state.get(
                            key,
                            0,
                        )
                        or 0
                    )

                    if numeric[key] < 0:
                        issues.append(
                            "CONNECTOR_METRICS_NEGATIVE:"
                            + key
                        )

            except Exception:
                issues.append(
                    "CONNECTOR_METRICS_NON_NUMERIC"
                )
                numeric = {}

            if numeric:
                if (
                    numeric[
                        "total_executions"
                    ]
                    !=
                    numeric[
                        "successful_executions"
                    ]
                    +
                    numeric[
                        "failed_executions"
                    ]
                ):
                    issues.append(
                        "CONNECTOR_EXECUTION_TOTAL_MISMATCH"
                    )

                if (
                    numeric[
                        "inserted_records"
                    ]
                    +
                    numeric[
                        "idempotent_records"
                    ]
                    >
                    numeric[
                        "total_records"
                    ]
                ):
                    issues.append(
                        "CONNECTOR_RECORD_TOTAL_MISMATCH"
                    )

            by_connector = (
                connector_state.get(
                    "by_connector",
                    {}
                )
            )

            if not isinstance(
                by_connector,
                dict
            ):
                issues.append(
                    "CONNECTOR_BY_CONNECTOR_INVALID"
                )


    # -------------------------------------------------
    # 2. Source health
    # -------------------------------------------------

    allowed_source_statuses = {
        "UNKNOWN",
        "HEALTHY",
        "DEGRADED",
        "DISABLED",
    }

    for source_id in (
        "SOURCE_GOOGLE_SHEETS",
        "SOURCE_REST_API",
    ):

        source_state = memory_store.get_state(
            "SOURCE_HEALTH:"
            + source_id,
            default=None,
        )

        if source_state is None:
            continue

        if not isinstance(
            source_state,
            dict
        ):
            issues.append(
                "SOURCE_HEALTH_INVALID_TYPE:"
                + source_id
            )
            continue

        if (
            str(
                source_state.get(
                    "source_id",
                    ""
                )
            )
            != source_id
        ):
            issues.append(
                "SOURCE_HEALTH_ID_MISMATCH:"
                + source_id
            )

        if (
            source_state.get(
                "status"
            )
            not in allowed_source_statuses
        ):
            issues.append(
                "SOURCE_HEALTH_STATUS_INVALID:"
                + source_id
            )

        try:
            success_count = int(
                source_state.get(
                    "success_count",
                    0
                )
                or 0
            )

            failure_count = int(
                source_state.get(
                    "failure_count",
                    0
                )
                or 0
            )

            consecutive_failures = int(
                source_state.get(
                    "consecutive_failures",
                    0
                )
                or 0
            )

            if (
                success_count < 0
                or
                failure_count < 0
                or
                consecutive_failures < 0
            ):
                issues.append(
                    "SOURCE_HEALTH_NEGATIVE_COUNT:"
                    + source_id
                )

            if (
                consecutive_failures
                >
                failure_count
            ):
                issues.append(
                    "SOURCE_HEALTH_FAILURE_COUNT_MISMATCH:"
                    + source_id
                )

        except Exception:
            issues.append(
                "SOURCE_HEALTH_NON_NUMERIC:"
                + source_id
            )


    # -------------------------------------------------
    # 3. Scheduler persisted history
    # -------------------------------------------------

    scheduler_state = memory_store.get_state(
        "GOOGLE_SHEETS_SCHEDULER_STATE",
        default=None,
    )

    if scheduler_state is not None:

        if not isinstance(
            scheduler_state,
            dict
        ):
            issues.append(
                "SCHEDULER_STATE_INVALID_TYPE"
            )

        else:
            # Runtime authority must never survive restart.
            if (
                scheduler_state.get(
                    "running"
                )
                is True
            ):
                issues.append(
                    "SCHEDULER_STALE_RUNNING_STATE"
                )

            if (
                scheduler_state.get(
                    "started"
                )
                is True
            ):
                issues.append(
                    "SCHEDULER_STALE_STARTED_STATE"
                )

            try:
                execution_count = int(
                    scheduler_state.get(
                        "execution_count",
                        0
                    )
                    or 0
                )

                retry_count = int(
                    scheduler_state.get(
                        "last_retry_count",
                        0
                    )
                    or 0
                )

                if (
                    execution_count < 0
                    or
                    retry_count < 0
                ):
                    issues.append(
                        "SCHEDULER_NEGATIVE_COUNT"
                    )

            except Exception:
                issues.append(
                    "SCHEDULER_NON_NUMERIC_COUNT"
                )


    return {
        "ok":
            len(issues) == 0,
        "issues":
            issues,
    }


def run_restart_health_check():
    """
    Process restart 시 핵심 상태를 확인한다.

    불확실한 상태에서는 fail-closed로
    SAFE_READ_ONLY 또는 degraded mode로 진입한다.
    """

    result = {
        "ok": False,
        "database_ok": False,
        "approval_state_ok": False,
        "publisher_request_cleared": False,
        "final_mode": "SAFE_READ_ONLY",
        "issues": []
    }

    # -----------------------------------------
    # 1. Database health
    # -----------------------------------------

    try:
        test_state = memory_store.get_state(
            "publish_approval_state",
            default={}
        )

        if not isinstance(test_state, dict):
            raise ValueError(
                "publish_approval_state is not dict"
            )

        result["database_ok"] = True

    except Exception as exc:
        result["issues"].append(
            "DATABASE_RESTORE_FAILED: "
            + str(exc)
        )

        set_operational_mode(
            "SAFE_READ_ONLY",
            reason="Database restore failed",
            source="RESTART_RECOVERY"
        )

        result["final_mode"] = (
            get_operational_mode()
        )

        return result

    # -----------------------------------------
    # 2. Publisher request must never survive restart
    # -----------------------------------------

    try:
        clear_publisher_content_request()

        result[
            "publisher_request_cleared"
        ] = True

    except Exception as exc:
        result["issues"].append(
            "PUBLISHER_REQUEST_CLEAR_FAILED: "
            + str(exc)
        )

    # -----------------------------------------
    # 3. Persistent runtime consistency
    # -----------------------------------------

    try:
        runtime_consistency = (
            validate_persistent_runtime_consistency()
        )

        if not runtime_consistency.get(
            "ok"
        ):
            result[
                "issues"
            ].extend(
                runtime_consistency.get(
                    "issues",
                    []
                )
            )

            set_operational_mode(
                "SAFE_READ_ONLY",
                reason=(
                    "Persistent runtime consistency failed"
                ),
                source="RESTART_CONSISTENCY_GUARD",
            )

            result[
                "final_mode"
            ] = get_operational_mode()

            return result

    except Exception as exc:
        result["issues"].append(
            "RUNTIME_CONSISTENCY_CHECK_FAILED: "
            + str(exc)
        )

        set_operational_mode(
            "SAFE_READ_ONLY",
            reason=(
                "Runtime consistency check failed"
            ),
            source="RESTART_CONSISTENCY_GUARD",
        )

        result[
            "final_mode"
        ] = get_operational_mode()

        return result


    # -----------------------------------------
    # 4. Approval state consistency
    # -----------------------------------------

    state = PUBLISH_APPROVAL_STATE

    workflow = str(
        state.get(
            "approval_workflow_state",
            ""
        )
    )

    qa_status = state.get(
        "qa_status"
    )

    ceo_approved = bool(
        state.get(
            "ceo_approved",
            False
        )
    )

    valid = True

    if workflow not in APPROVAL_WORKFLOW_STATES:
        valid = False

        result["issues"].append(
            "INVALID_WORKFLOW_STATE"
        )

    if ceo_approved and qa_status != "PASS":
        valid = False

        result["issues"].append(
            "CEO_APPROVED_WITHOUT_QA_PASS"
        )

    if ceo_approved:
        if (
            not state.get(
                "qa_approved_hash"
            )
            or not state.get(
                "ceo_approved_hash"
            )
        ):
            valid = False

            result["issues"].append(
                "APPROVAL_HASH_SNAPSHOT_MISSING"
            )

        if (
            state.get(
                "qa_approved_hash"
            )
            != state.get(
                "ceo_approved_hash"
            )
        ):
            valid = False

            result["issues"].append(
                "APPROVAL_HASH_SNAPSHOT_MISMATCH"
            )

        if (
            state.get(
                "qa_approved_binding_hash"
            )
            != state.get(
                "ceo_approved_binding_hash"
            )
        ):
            valid = False

            result["issues"].append(
                "APPROVAL_BINDING_SNAPSHOT_MISMATCH"
            )

    result[
        "approval_state_ok"
    ] = valid

    # -----------------------------------------
    # 4. Fail-closed recovery
    # -----------------------------------------

    if not valid:
        set_operational_mode(
            "DEGRADED_APPROVAL",
            reason="; ".join(
                result["issues"]
            ),
            source="RESTART_RECOVERY"
        )

        result["final_mode"] = (
            get_operational_mode()
        )

        return result

    # -----------------------------------------
    # 5. Healthy restart
    # -----------------------------------------

    set_operational_mode(
        "NORMAL",
        reason="Restart health check passed",
        source="RESTART_RECOVERY"
    )

    result["ok"] = True
    result["final_mode"] = "NORMAL"

    return result



def recover_system_after_restart():
    """
    Restart recovery 공식 entry point.
    """

    result = run_restart_health_check()

    shared_memory.add_approval_event(
        event_type="SYSTEM_RECOVERY",
        actor="SYSTEM",
        status=(
            "RECOVERED"
            if result.get("ok")
            else "DEGRADED"
        ),
        reason="; ".join(
            result.get(
                "issues",
                []
            )
        ),
        note=(
            "final_mode="
            + str(
                result.get(
                    "final_mode",
                    ""
                )
            )
        )
    )

    return result



def parse_approval_event_note(
    note
):
    """
    Canonical JSON note를 우선 해석하고,
    legacy plain-text note도 안전하게 보존한다.
    """

    raw = str(
        note or ""
    ).strip()

    if not raw:
        return {
            "note": "",
            "workflow_state": "",
            "content_id": "",
            "content_version": None,
            "legacy": False
        }

    try:
        parsed = json.loads(raw)

        if isinstance(parsed, dict):
            return {
                "note": str(
                    parsed.get(
                        "note",
                        ""
                    )
                ),
                "workflow_state": str(
                    parsed.get(
                        "workflow_state",
                        ""
                    )
                    or ""
                ),
                "content_id": str(
                    parsed.get(
                        "content_id",
                        ""
                    )
                    or ""
                ),
                "content_version": (
                    parsed.get(
                        "content_version"
                    )
                ),
                "legacy": False
            }

    except Exception:
        pass

    return {
        "note": raw,
        "workflow_state": "",
        "content_id": "",
        "content_version": None,
        "legacy": True
    }


def classify_observability_event(
    event
):
    """
    Approval/Audit Event를
    FAILURE / RECOVERY / OTHER로 분류한다.
    """

    if not isinstance(event, dict):
        return "OTHER"

    event_type = str(
        event.get(
            "event_type",
            ""
        )
    ).upper()

    status = str(
        event.get(
            "status",
            ""
        )
    ).upper()

    failure_tokens = (
        "FAIL",
        "ERROR",
        "BLOCK",
        "REJECT",
        "REVOK",
        "MISMATCH",
        "DEGRADED"
    )

    recovery_tokens = (
        "RECOVERY",
        "RECOVERED",
        "RESTORE",
        "REQUEST_CLEARED"
    )

    if (
        any(
            token in event_type
            for token in recovery_tokens
        )
        or any(
            token in status
            for token in recovery_tokens
        )
    ):
        return "RECOVERY"

    if (
        any(
            token in event_type
            for token in failure_tokens
        )
        or any(
            token in status
            for token in failure_tokens
        )
    ):
        return "FAILURE"

    return "OTHER"


def get_failure_retry_policy(
    category
):
    category = str(
        category or "UNKNOWN_FAILURE"
    ).strip().upper()

    policy = FAILURE_RETRY_POLICY.get(
        category,
        FAILURE_RETRY_POLICY[
            "UNKNOWN_FAILURE"
        ]
    )

    return dict(policy)


def create_failure_result(
    code,
    category="UNKNOWN_FAILURE",
    message="",
    recoverable=None,
    retryable=None,
    severity="MEDIUM",
    context=None
):
    """
    시스템 전역에서 사용할 표준 Failure Result를 생성한다.
    """

    code = str(
        code or "UNKNOWN_FAILURE"
    ).strip().upper()

    category = str(
        category or "UNKNOWN_FAILURE"
    ).strip().upper()

    severity = str(
        severity or "MEDIUM"
    ).strip().upper()

    if category not in FAILURE_CATEGORIES:
        category = "UNKNOWN_FAILURE"

    if severity not in FAILURE_SEVERITIES:
        severity = "MEDIUM"

    if not isinstance(context, dict):
        context = {}

    policy = get_failure_retry_policy(
        category
    )

    if recoverable is None:
        recoverable = policy[
            "recoverable"
        ]

    if retryable is None:
        retryable = policy[
            "retryable"
        ]

    return {
        "ok": False,
        "error": {
            "code": code,
            "category": category,
            "message": str(message or ""),
            "recoverable": bool(recoverable),
            "retryable": bool(retryable),
            "severity": severity,
            "context": dict(context),
            "created_at": datetime.now(
                timezone.utc
            ).isoformat()
        }
    }



def should_retry_failure(
    failure_result,
    attempt_number
):
    """
    현재 실패와 attempt 번호를 기준으로
    추가 retry 허용 여부를 반환한다.
    """

    if not isinstance(
        failure_result,
        dict
    ):
        return False

    error = failure_result.get(
        "error"
    )

    if not isinstance(error, dict):
        return False

    if not error.get(
        "retryable",
        False
    ):
        return False

    category = str(
        error.get(
            "category",
            "UNKNOWN_FAILURE"
        )
    ).strip().upper()

    policy = get_failure_retry_policy(
        category
    )

    max_attempts = int(
        policy.get(
            "max_attempts",
            1
        )
    )

    attempt_number = int(
        attempt_number
    )

    return (
        attempt_number
        < max_attempts
    )


def create_exception_failure(
    exc,
    code="UNHANDLED_EXCEPTION",
    category="UNKNOWN_FAILURE",
    recoverable=False,
    retryable=False,
    severity="HIGH",
    context=None
):
    """
    Python Exception을 표준 Failure Result로 변환한다.
    """

    merged_context = dict(
        context
        if isinstance(context, dict)
        else {}
    )

    merged_context[
        "exception_type"
    ] = type(exc).__name__

    return create_failure_result(
        code=code,
        category=category,
        message=str(exc),
        recoverable=recoverable,
        retryable=retryable,
        severity=severity,
        context=merged_context
    )



class CentralSharedMemory:
    """10인 Agent 중앙 Structured Shared Memory"""

    def __init__(self):
        self.logs = []
        self.approval_events = []

    def _safe_text(self, value):
        if value is None:
            return ""
        if isinstance(value, bytes):
            return value.decode("utf-8", errors="ignore")
        return str(value).encode(
            "utf-8",
            errors="ignore"
        ).decode("utf-8")

    def _safe_list(self, value):
        if value is None:
            return []

        if isinstance(value, (list, tuple)):
            return [
                self._safe_text(item)
                for item in value
                if self._safe_text(item).strip()
            ]

        text = self._safe_text(value).strip()
        return [text] if text else []

    def _safe_facts(self, value, agent_id):
        """
        Structured Fact Provenance sanitizer.

        recorded_by / recorded_at은 모델 출력값을 신뢰하지 않고
        Python 런타임에서 강제로 기록한다.
        """
        if value is None:
            return []

        if not isinstance(value, list):
            value = [value]

        allowed_source_types = {
            "CEO_PROVIDED",
            "CONNECTED_DB",
            "FILE",
            "API",
            "VERIFIED_SOURCE",
            "AGENT_DERIVED",
            "UNKNOWN"
        }

        allowed_statuses = {
            "VERIFIED",
            "PROVIDED",
            "DERIVED",
            "UNVERIFIED"
        }

        recorded_at = datetime.now(timezone.utc).isoformat()

        result = []

        for item in value:

            # Legacy 문자열 Fact도 손실 없이 보존
            if not isinstance(item, dict):
                text = self._safe_text(item).strip()

                if not text:
                    continue

                result.append({
                    "value": text,
                    "source_type": "UNKNOWN",
                    "source_ref": "",
                    "verification_status": "UNVERIFIED",
                    "recorded_by": str(agent_id),
                    "recorded_at": recorded_at
                })

                continue

            fact_value = self._safe_text(
                item.get("value", "")
            ).strip()

            if not fact_value:
                continue

            source_type = self._safe_text(
                item.get("source_type", "UNKNOWN")
            ).strip().upper()

            if source_type not in allowed_source_types:
                source_type = "UNKNOWN"

            source_ref = self._safe_text(
                item.get("source_ref", "")
            ).strip()

            status = self._safe_text(
                item.get(
                    "verification_status",
                    "UNVERIFIED"
                )
            ).strip().upper()

            if status not in allowed_statuses:
                status = "UNVERIFIED"

            # ---------------------------------------------
            # Python-side trust rules
            # ---------------------------------------------

            # CEO가 직접 제공한 값은 독립 검증 완료가 아니라
            # "제공된 값"으로 기록
            if source_type == "CEO_PROVIDED":
                status = "PROVIDED"

            # Agent 계산값은 원본 검증 데이터와 구분
            elif source_type == "AGENT_DERIVED":
                status = "DERIVED"

            # 출처 불명 Fact는 VERIFIED가 될 수 없음
            elif source_type == "UNKNOWN":
                status = "UNVERIFIED"

            result.append({
                "value": fact_value,
                "source_type": source_type,
                "source_ref": source_ref,
                "verification_status": status,

                # 모델이 아닌 Python에서 강제 기록
                "recorded_by": str(agent_id),
                "recorded_at": recorded_at
            })

        return result


    def add_log(
        self,
        agent_id,
        agent_name,
        ceo_instruction,
        response_text,
        summary=None,
        facts=None,
        decisions=None,
        handoff_text=None
    ):
        """
        원문은 절대 삭제하지 않고 raw_response에 보존한다.

        summary:
            다음 Agent가 빠르게 이해할 수 있는 짧은 요약

        facts:
            확인되거나 명시적으로 제공된 사실 목록

        decisions:
            CEO 또는 Agent가 확정한 의사결정 목록

        handoff:
            다음 Agent가 실제로 이어받아야 할 핵심 정보
        """

        safe_instruction = self._safe_text(ceo_instruction)
        safe_response = self._safe_text(response_text)

        safe_summary = self._safe_text(summary)
        safe_facts = self._safe_facts(facts, agent_id)
        safe_decisions = self._safe_list(decisions)

        # Structured handoff가 아직 제공되지 않은 기존 호출은
        # 전체 응답을 fallback handoff로 사용한다.
        if handoff_text is None:
            safe_handoff = safe_response
        else:
            safe_handoff = self._safe_text(handoff_text)

        scope = get_memory_scope()

        log = {
            "project_id": scope.get(
                "project_id",
                DEFAULT_PROJECT_ID
            ),
            "session_id": (
                scope.get("session_id")
                or "NO_SESSION"
            ),

            "agent_id": str(agent_id),
            "agent_name": self._safe_text(agent_name),

            "instruction": safe_instruction,

            # 새로운 Structured Memory
            "raw_response": safe_response,
            "summary": safe_summary,
            "facts": safe_facts,
            "decisions": safe_decisions,
            "handoff": safe_handoff,

            # 기존 api.py / workspace.html 호환성 유지
            "response": safe_response
        }

        self.logs.append(log)

        try:
            persisted = execute_persistence_operation(
                lambda: memory_store.add_memory_log(
                    log
                ),
                operation_name=(
                    "ADD_MEMORY_LOG"
                ),
                context={
                    "agent_id":
                    log.get(
                        "agent_id",
                        ""
                    )
                }
            )

            if persisted.get("ok"):
                log["db_id"] = persisted.get(
                    "value"
                )
            else:
                log[
                    "persistence_failure"
                ] = persisted.get(
                    "failure"
                )

        except Exception as e:
            print(
                "[MEMORY_DB_WRITE_ERROR] "
                + self._safe_text(e)
            )

        return log

    def _format_memory_log_for_context(
        self,
        log,
        idx,
        policy
    ):
        """
        하나의 Memory Log를 Board Context 문자열로 변환한다.
        Retrieval Policy의 include_* 설정을 적용한다.
        """

        text = (
            f"\n[안건 {idx}] "
            f"Agent {log.get('agent_id', '')} "
            f"({log.get('agent_name', '')})\n"
        )

        if policy.get(
            "include_summary",
            True
        ):
            summary = self._safe_text(
                log.get("summary", "")
            )

            if summary:
                text += (
                    f"Summary: {summary}\n"
                )

        if policy.get(
            "include_facts",
            True
        ):
            facts = log.get(
                "facts",
                []
            ) or []

            if facts:
                text += "Facts:\n"

                for fact in facts:
                    if isinstance(fact, dict):
                        value = self._safe_text(
                            fact.get(
                                "value",
                                ""
                            )
                        )
                    else:
                        value = self._safe_text(
                            fact
                        )

                    if value:
                        text += (
                            f"- {value}\n"
                        )

        if policy.get(
            "include_decisions",
            True
        ):
            decisions = log.get(
                "decisions",
                []
            ) or []

            if decisions:
                text += "Decisions:\n"

                for decision in decisions:
                    text += (
                        "- "
                        + self._safe_text(
                            decision
                        )
                        + "\n"
                    )

        if policy.get(
            "include_handoff",
            True
        ):
            handoff = self._safe_text(
                log.get(
                    "handoff",
                    ""
                )
            )

            if handoff:
                text += (
                    f"Handoff: {handoff}\n"
                )

        if policy.get(
            "include_raw_response",
            False
        ):
            raw_response = self._safe_text(
                log.get(
                    "raw_response",
                    ""
                )
            )

            if raw_response:
                text += (
                    f"Raw Response: "
                    f"{raw_response}\n"
                )

        return text


    def get_board_context(
        self,
        current_agent_id=None,
        preferred_agent_ids=None
    ):
        # Phase 1-F:
        # 현재 Project + Session Memory만 Board Context에 사용한다.
        scope = get_memory_scope()

        current_project_id = (
            scope.get("project_id")
            or DEFAULT_PROJECT_ID
        )

        current_session_id = (
            scope.get("session_id")
            or "NO_SESSION"
        )

        policy = get_memory_retrieval_policy()

        project_limit = int(
            policy.get(
                "project_memory_limit",
                10
            )
        )

        session_limit = int(
            policy.get(
                "session_memory_limit",
                20
            )
        )

        max_context_logs = int(
            policy.get(
                "max_context_logs",
                30
            )
        )

        project_logs = memory_store.get_memory_logs(
            project_id=current_project_id,
            session_id=PROJECT_MEMORY_SESSION_ID,
            limit=project_limit
        )

        session_logs = memory_store.get_memory_logs(
            project_id=current_project_id,
            session_id=current_session_id,
            limit=session_limit
        )

        scoped_logs = merge_project_session_logs(
            project_logs,
            session_logs,
            policy,
            current_agent_id=current_agent_id,
            preferred_agent_ids=preferred_agent_ids
        )

        if not scoped_logs:
            return (
                "현재 중앙 회의록에 기록된 안건이 없습니다. "
                "대표님께서 첫 회의 지시를 내리시면 회의가 시작됩니다."
            )

        context = (
            "=== [MRHOMES INC Structured Shared Memory] ===\n"
        )

        max_context_chars = int(
            policy.get(
                "max_context_chars",
                12000
            )
        )

        included_count = 0

        for log in scoped_logs:

            next_idx = (
                included_count + 1
            )

            block = (
                self._format_memory_log_for_context(
                    log,
                    next_idx,
                    policy
                )
            )

            # max_context_chars = 0이면
            # Memory body는 모두 제외한다.
            if max_context_chars == 0:
                break

            if (
                max_context_chars > 0
                and
                len(context) + len(block)
                > max_context_chars
            ):
                continue

            context += block

            included_count += 1

        if included_count == 0:
            return (
                "현재 Retrieval Policy 제한으로 "
                "Board Context에 포함된 Memory가 없습니다."
            )

        return context

    def get_raw_logs(self):
        """
        전체 원문이 필요한 감사/Audit 용도.
        """
        return list(self.logs)

    def get_latest_log(self, agent_id=None):
        """
        가장 최근 Memory 반환.
        agent_id가 있으면 해당 Agent의 최근 Memory 반환.
        """
        if not self.logs:
            return None

        if agent_id is None:
            return self.logs[-1]

        target = str(agent_id)

        for log in reversed(self.logs):
            if log.get("agent_id") == target:
                return log

        return None

    def _build_approval_event_note(
        self,
        note="",
        workflow_state=None,
        content_id=None,
        content_version=None
    ):
        """
        Approval Event metadata를
        canonical JSON note로 직렬화한다.
        """

        if workflow_state is None:
            state = globals().get(
                "PUBLISH_APPROVAL_STATE",
                {}
            )

            workflow_state = state.get(
                "approval_workflow_state",
                ""
            )

        payload = {
            "note": self._safe_text(note),
            "workflow_state": self._safe_text(
                workflow_state
            ),
            "content_id": self._safe_text(
                content_id
            ),
            "content_version": (
                int(content_version)
                if content_version is not None
                else None
            )
        }

        return json.dumps(
            payload,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":")
        )


    def add_approval_event(
        self,
        event_type,
        actor,
        status,
        reason="",
        note="",
        workflow_state=None,
        content_id=None,
        content_version=None
    ):
        """
        QA / CEO Approval / Publisher Gate의 공식 감사 이력.
        timestamp는 Python 런타임에서 기록한다.
        """

        normalized_event_type = (
            self._safe_text(event_type)
            .strip()
            .upper()
        )

        normalized_actor = (
            self._safe_text(actor)
            .strip()
            .upper()
        )

        normalized_status = (
            self._safe_text(status)
            .strip()
            .upper()
        )

        normalized_reason = (
            self._safe_text(reason)
            .strip()
        )

        canonical_note = (
            self._build_approval_event_note(
                note=note,
                workflow_state=workflow_state,
                content_id=content_id,
                content_version=content_version
            )
        )

        event = {
            "event_type": normalized_event_type,
            "actor": normalized_actor,
            "status": normalized_status,
            "reason": normalized_reason,
            "note": canonical_note,
            "workflow_state": (
                self._safe_text(
                    workflow_state
                    if workflow_state is not None
                    else globals().get(
                        "PUBLISH_APPROVAL_STATE",
                        {}
                    ).get(
                        "approval_workflow_state",
                        ""
                    )
                )
            ),
            "content_id": self._safe_text(
                content_id
            ),
            "content_version": (
                int(content_version)
                if content_version is not None
                else None
            ),
            "recorded_at": datetime.now(
                timezone.utc
            ).isoformat()
        }

        self.approval_events.append(event)

        try:
            persisted = execute_persistence_operation(
                lambda: memory_store.add_approval_event(
                    event
                ),
                operation_name=(
                    "ADD_APPROVAL_EVENT"
                ),
                context={
                    "event_type":
                    event.get(
                        "event_type",
                        ""
                    )
                }
            )

            if persisted.get("ok"):
                event["db_id"] = persisted.get(
                    "value"
                )
            else:
                event[
                    "persistence_failure"
                ] = persisted.get(
                    "failure"
                )

        except Exception as e:
            print(
                "[APPROVAL_DB_WRITE_ERROR] "
                + self._safe_text(e)
            )

        return event

    def get_approval_history(self):
        return list(self.approval_events)

    def get_latest_approval_event(self, event_type=None):
        if not self.approval_events:
            return None

        if event_type is None:
            return self.approval_events[-1]

        target = self._safe_text(event_type)

        for event in reversed(self.approval_events):
            if event.get("event_type") == target:
                return event

        return None

    def restore_from_store(self):
        """
        SQLite에 저장된 Shared Memory와 Approval History를
        Python Memory로 복원한다.

        add_log()/add_approval_event()를 호출하지 않으므로
        DB에 중복 INSERT되지 않는다.
        """

        try:
            restored_logs = memory_store.get_memory_logs()
            restored_approvals = (
                memory_store.get_approval_events()
            )

            self.logs = restored_logs
            self.approval_events = restored_approvals

            print(
                "[MEMORY_RESTORE_OK] "
                f"logs={len(self.logs)}, "
                f"approvals={len(self.approval_events)}"
            )

            return {
                "ok": True,
                "logs": len(self.logs),
                "approvals": len(
                    self.approval_events
                )
            }

        except Exception as e:
            print(
                "[MEMORY_RESTORE_ERROR] "
                + self._safe_text(e)
            )

            return {
                "ok": False,
                "error": self._safe_text(e)
            }


    def clear(self):
        self.logs = []
        self.approval_events = []

        try:
            memory_store.clear_memory_domain()

        except Exception as e:
            print(
                "[MEMORY_DB_CLEAR_ERROR] "
                + self._safe_text(e)
            )

        return True


STRUCTURED_RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "user_response": {
            "type": "string"
        },
        "memory": {
            "type": "object",
            "properties": {
                "summary": {
                    "type": "string"
                },
                "facts": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "value": {
                                "type": "string"
                            },
                            "source_type": {
                                "type": "string",
                                "enum": [
                                    "CEO_PROVIDED",
                                    "CONNECTED_DB",
                                    "FILE",
                                    "API",
                                    "VERIFIED_SOURCE",
                                    "AGENT_DERIVED",
                                    "UNKNOWN"
                                ]
                            },
                            "source_ref": {
                                "type": "string"
                            },
                            "verification_status": {
                                "type": "string",
                                "enum": [
                                    "VERIFIED",
                                    "PROVIDED",
                                    "DERIVED",
                                    "UNVERIFIED"
                                ]
                            }
                        },
                        "required": [
                            "value",
                            "source_type",
                            "source_ref",
                            "verification_status"
                        ]
                    }
                },
                "decisions": {
                    "type": "array",
                    "items": {
                        "type": "string"
                    }
                },
                "handoff": {
                    "type": "string"
                }
            },
            "required": [
                "summary",
                "facts",
                "decisions",
                "handoff"
            ]
        }
    },
    "required": [
        "user_response",
        "memory"
    ]
}


shared_memory = CentralSharedMemory()
shared_memory.restore_from_store()

# =========================================================
# Publication Approval State
# =========================================================

def normalize_content_body(content_body):
    """
    Hash 계산 전 최소 정규화.

    현재 Phase에서는 내용 자체를 변경하지 않고
    줄바꿈 방식만 통일한다.
    """
    if content_body is None:
        return ""

    text = str(content_body)

    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")

    return text


def calculate_content_hash(content_body):
    """
    SHA-256 content hash.

    Gemini가 아닌 Python에서 계산한다.
    """
    normalized = normalize_content_body(
        content_body
    )

    return hashlib.sha256(
        normalized.encode("utf-8")
    ).hexdigest()



def normalize_fact_value(value):
    """
    Fact Hash 계산용 정규화.

    문자열:
        CRLF/CR → LF

    dict/list:
        key order를 고정한 canonical JSON

    기타:
        문자열 변환
    """

    if value is None:
        return ""

    if isinstance(
        value,
        (dict, list)
    ):
        return json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":")
        )

    text = str(value)

    return (
        text
        .replace("\r\n", "\n")
        .replace("\r", "\n")
    )


def calculate_fact_hash(
    fact_key,
    fact_value
):
    """
    fact_key + canonical fact_value를
    SHA-256으로 고정한다.
    """

    normalized_key = str(
        fact_key or ""
    ).strip()

    normalized_value = (
        normalize_fact_value(
            fact_value
        )
    )

    payload = (
        normalized_key
        + "\n"
        + normalized_value
    )

    return hashlib.sha256(
        payload.encode("utf-8")
    ).hexdigest()




# =========================================================
# Phase 1-L-1
# Source Registry & Connector Contract
# =========================================================

SOURCE_REGISTRY_TYPES = {
    "CEO_MANUAL",
    "INTERNAL_DB",
    "FILE",
    "API",
    "GOOGLE_SHEET",
    "PARTNER",
    "PUBLIC_WEB",
    "INTERNAL_SYSTEM"
}


SOURCE_TRUST_LEVELS = {
    "UNTRUSTED",
    "PROVIDED",
    "TRUSTED_SOURCE"
}


CONNECTOR_RECORD_INITIAL_STATUS = "PROVIDED"


def create_source_registry_object(
    source_id,
    source_name,
    source_type,
    source_uri="",
    trust_level="PROVIDED",
    verification_required=True,
    enabled=True,
    metadata=None
):
    """
    Canonical Source Registry object.

    IMPORTANT:
    trust_level은 출처 신뢰도이며
    Fact verification_status와 동일하지 않다.

    Source Registry는 VERIFIED 권한을 갖지 않는다.
    """

    source_id = str(
        source_id or ""
    ).strip()

    source_name = str(
        source_name or ""
    ).strip()

    source_type = str(
        source_type or ""
    ).strip().upper()

    trust_level = str(
        trust_level or ""
    ).strip().upper()

    if not source_id:
        raise ValueError(
            "SOURCE_ID_REQUIRED"
        )

    if not source_name:
        raise ValueError(
            "SOURCE_NAME_REQUIRED"
        )

    if source_type not in SOURCE_REGISTRY_TYPES:
        raise ValueError(
            "INVALID_SOURCE_TYPE"
        )

    if trust_level not in SOURCE_TRUST_LEVELS:
        raise ValueError(
            "INVALID_SOURCE_TRUST_LEVEL"
        )

    return {
        "source_id": source_id,
        "source_name": source_name,
        "source_type": source_type,
        "source_uri": str(
            source_uri or ""
        ).strip(),

        "trust_level": trust_level,

        "verification_required": bool(
            verification_required
        ),

        "enabled": bool(
            enabled
        ),

        "metadata": (
            dict(metadata)
            if isinstance(
                metadata,
                dict
            )
            else {}
        )
    }


def calculate_connector_payload_hash(
    payload
):
    """
    Connector raw payload canonical SHA-256.
    """

    if not isinstance(
        payload,
        dict
    ):
        raise ValueError(
            "CONNECTOR_PAYLOAD_MUST_BE_OBJECT"
        )

    canonical = json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":")
    )

    return hashlib.sha256(
        canonical.encode("utf-8")
    ).hexdigest()


def create_connector_record(
    external_record_id,
    source_id,
    payload,
    source_reference="",
    retrieved_at=None
):
    """
    Canonical raw Connector record.

    Connector가 수집한 데이터는 항상 PROVIDED에서 시작한다.
    VERIFIED로 직접 생성할 수 없다.
    """

    external_record_id = str(
        external_record_id or ""
    ).strip()

    source_id = str(
        source_id or ""
    ).strip()

    if not external_record_id:
        raise ValueError(
            "EXTERNAL_RECORD_ID_REQUIRED"
        )

    if not source_id:
        raise ValueError(
            "CONNECTOR_SOURCE_ID_REQUIRED"
        )

    if not isinstance(
        payload,
        dict
    ):
        raise ValueError(
            "CONNECTOR_PAYLOAD_MUST_BE_OBJECT"
        )

    return {
        "external_record_id":
            external_record_id,

        "source_id":
            source_id,

        "source_reference":
            str(
                source_reference or ""
            ).strip(),

        "payload":
            dict(payload),

        "retrieved_at":
            (
                str(retrieved_at)
                if retrieved_at
                else datetime.now(
                    timezone.utc
                ).isoformat()
            ),

        "verification_status":
            CONNECTOR_RECORD_INITIAL_STATUS
    }


def create_raw_ingestion_object(
    connector_id,
    connector_record
):
    """
    Connector record → persistent raw ingestion object.
    """

    if not isinstance(
        connector_record,
        dict
    ):
        raise ValueError(
            "INVALID_CONNECTOR_RECORD"
        )

    connector_id = str(
        connector_id or ""
    ).strip()

    if not connector_id:
        raise ValueError(
            "CONNECTOR_ID_REQUIRED"
        )

    source_id = str(
        connector_record.get(
            "source_id",
            ""
        )
    ).strip()

    external_record_id = str(
        connector_record.get(
            "external_record_id",
            ""
        )
    ).strip()

    payload = connector_record.get(
        "payload"
    )

    verification_status = str(
        connector_record.get(
            "verification_status",
            ""
        )
    ).strip()

    if not source_id:
        raise ValueError(
            "CONNECTOR_SOURCE_ID_REQUIRED"
        )

    if not external_record_id:
        raise ValueError(
            "EXTERNAL_RECORD_ID_REQUIRED"
        )

    if not isinstance(
        payload,
        dict
    ):
        raise ValueError(
            "CONNECTOR_PAYLOAD_MUST_BE_OBJECT"
        )

    if (
        verification_status
        != "PROVIDED"
    ):
        raise ValueError(
            "RAW_INGESTION_VERIFICATION_ESCALATION_BLOCKED"
        )

    payload_hash = (
        calculate_connector_payload_hash(
            payload
        )
    )

    ingestion_identity = json.dumps(
        {
            "source_id":
                source_id,
            "external_record_id":
                external_record_id,
            "payload_hash":
                payload_hash
        },
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":")
    )

    ingestion_id = (
        "INGEST_"
        + hashlib.sha256(
            ingestion_identity.encode(
                "utf-8"
            )
        ).hexdigest()[:24]
    )

    return {
        "ingestion_id":
            ingestion_id,

        "connector_id":
            connector_id,

        "source_id":
            source_id,

        "external_record_id":
            external_record_id,

        "source_reference":
            str(
                connector_record.get(
                    "source_reference",
                    ""
                )
            ).strip(),

        "payload":
            dict(payload),

        "payload_hash":
            payload_hash,

        "hash_algorithm":
            "SHA-256",

        "verification_status":
            "PROVIDED",

        "retrieved_at":
            str(
                connector_record.get(
                    "retrieved_at",
                    ""
                )
            )
            or datetime.now(
                timezone.utc
            ).isoformat(),

        "ingested_at":
            datetime.now(
                timezone.utc
            ).isoformat()
    }


def create_connector_result(
    connector_id,
    source_id,
    records=None,
    started_at=None,
    completed_at=None,
    failure=None
):
    """
    모든 Connector가 반환해야 하는 canonical result.
    """

    connector_id = str(
        connector_id or ""
    ).strip()

    source_id = str(
        source_id or ""
    ).strip()

    if not connector_id:
        raise ValueError(
            "CONNECTOR_ID_REQUIRED"
        )

    if not source_id:
        raise ValueError(
            "CONNECTOR_SOURCE_ID_REQUIRED"
        )

    normalized_records = list(
        records or []
    )

    for record in normalized_records:

        if not isinstance(
            record,
            dict
        ):
            raise ValueError(
                "INVALID_CONNECTOR_RECORD"
            )

        if (
            str(
                record.get(
                    "source_id",
                    ""
                )
            )
            != source_id
        ):
            raise ValueError(
                "CONNECTOR_SOURCE_MISMATCH"
            )

        if (
            str(
                record.get(
                    "verification_status",
                    ""
                )
            )
            != CONNECTOR_RECORD_INITIAL_STATUS
        ):
            raise ValueError(
                "CONNECTOR_VERIFICATION_ESCALATION_BLOCKED"
            )

    start_time = (
        str(started_at)
        if started_at
        else datetime.now(
            timezone.utc
        ).isoformat()
    )

    end_time = (
        str(completed_at)
        if completed_at
        else datetime.now(
            timezone.utc
        ).isoformat()
    )

    return {
        "ok": failure is None,

        "connector_id":
            connector_id,

        "source_id":
            source_id,

        "records":
            normalized_records,

        "record_count":
            len(
                normalized_records
            ),

        "started_at":
            start_time,

        "completed_at":
            end_time,

        "failure":
            (
                failure
                if isinstance(
                    failure,
                    dict
                )
                else None
            )
    }


def validate_connector_result(
    result
):
    """
    Connector Contract fail-closed validator.
    """

    if not isinstance(
        result,
        dict
    ):
        return {
            "ok": False,
            "error":
                "CONNECTOR_RESULT_NOT_OBJECT"
        }

    required = {
        "ok",
        "connector_id",
        "source_id",
        "records",
        "record_count",
        "started_at",
        "completed_at",
        "failure"
    }

    missing = sorted(
        required
        - set(
            result.keys()
        )
    )

    if missing:
        return {
            "ok": False,
            "error":
                "CONNECTOR_RESULT_FIELDS_MISSING",
            "missing":
                missing
        }

    records = result.get(
        "records"
    )

    if not isinstance(
        records,
        list
    ):
        return {
            "ok": False,
            "error":
                "CONNECTOR_RECORDS_NOT_LIST"
        }

    if (
        int(
            result.get(
                "record_count",
                -1
            )
        )
        != len(records)
    ):
        return {
            "ok": False,
            "error":
                "CONNECTOR_RECORD_COUNT_MISMATCH"
        }

    source_id = str(
        result.get(
            "source_id",
            ""
        )
    )

    for record in records:

        if not isinstance(
            record,
            dict
        ):
            return {
                "ok": False,
                "error":
                    "INVALID_CONNECTOR_RECORD"
            }

        if (
            str(
                record.get(
                    "source_id",
                    ""
                )
            )
            != source_id
        ):
            return {
                "ok": False,
                "error":
                    "CONNECTOR_SOURCE_MISMATCH"
            }

        if (
            str(
                record.get(
                    "verification_status",
                    ""
                )
            )
            != CONNECTOR_RECORD_INITIAL_STATUS
        ):
            return {
                "ok": False,
                "error":
                    "CONNECTOR_VERIFICATION_ESCALATION_BLOCKED"
            }

    return {
        "ok": True,
        "connector_id":
            str(
                result.get(
                    "connector_id",
                    ""
                )
            ),
        "source_id":
            source_id,
        "record_count":
            len(records)
    }



# =========================================================
# Phase 1-L-5
# Connector Execution Safety
# =========================================================

CONNECTOR_EXECUTION_FAILURE_CATEGORY = "CONNECTOR"


# =========================================================
# Phase 1-L-7
# Connector Health / Failure Metrics
# =========================================================

CONNECTOR_HEALTH_METRICS = {
    "total_executions": 0,
    "successful_executions": 0,
    "failed_executions": 0,

    "total_records": 0,
    "inserted_records": 0,
    "idempotent_records": 0,

    "last_success_at": None,
    "last_failure_at": None,

    "last_failure_code": "",
    "last_failure_message": "",

    "by_connector": {}
}


CONNECTOR_METRICS_STATE_KEY = (
    "CONNECTOR_HEALTH_METRICS"
)


def _persist_connector_health_metrics():
    """
    Persist the current connector metric snapshot.
    """

    memory_store.set_state(
        CONNECTOR_METRICS_STATE_KEY,
        CONNECTOR_HEALTH_METRICS
    )

    return True


def _restore_connector_health_metrics():
    """
    Restore the last persisted connector metric snapshot.

    Invalid/missing snapshots fall back to process defaults.
    """

    persisted = memory_store.get_state(
        CONNECTOR_METRICS_STATE_KEY,
        default=None
    )

    if not isinstance(
        persisted,
        dict
    ):
        return False

    required_numeric_keys = (
        "total_executions",
        "successful_executions",
        "failed_executions",
        "total_records",
        "inserted_records",
        "idempotent_records",
    )

    try:
        for key in required_numeric_keys:
            value = int(
                persisted.get(
                    key,
                    0
                )
            )

            if value < 0:
                return False

            CONNECTOR_HEALTH_METRICS[
                key
            ] = value

    except Exception:
        return False

    CONNECTOR_HEALTH_METRICS[
        "last_success_at"
    ] = persisted.get(
        "last_success_at"
    )

    CONNECTOR_HEALTH_METRICS[
        "last_failure_at"
    ] = persisted.get(
        "last_failure_at"
    )

    CONNECTOR_HEALTH_METRICS[
        "last_failure_code"
    ] = str(
        persisted.get(
            "last_failure_code",
            ""
        )
        or ""
    )

    CONNECTOR_HEALTH_METRICS[
        "last_failure_message"
    ] = str(
        persisted.get(
            "last_failure_message",
            ""
        )
        or ""
    )

    by_connector = persisted.get(
        "by_connector",
        {}
    )

    if not isinstance(
        by_connector,
        dict
    ):
        return False

    CONNECTOR_HEALTH_METRICS[
        "by_connector"
    ] = by_connector

    return True


_restore_connector_health_metrics()


def _get_connector_metric_entry(
    connector_id,
    source_id=""
):
    connector_id = str(
        connector_id or "UNKNOWN"
    )

    metrics = CONNECTOR_HEALTH_METRICS[
        "by_connector"
    ]

    if connector_id not in metrics:

        metrics[connector_id] = {
            "connector_id":
                connector_id,

            "source_id":
                str(
                    source_id or ""
                ),

            "total_executions": 0,
            "successful_executions": 0,
            "failed_executions": 0,

            "total_records": 0,
            "inserted_records": 0,
            "idempotent_records": 0,

            "consecutive_failures": 0,

            "last_success_at": None,
            "last_failure_at": None,

            "last_failure_code": "",
            "last_failure_message": ""
        }

    entry = metrics[
        connector_id
    ]

    if source_id:
        entry["source_id"] = str(
            source_id
        )

    return entry


def record_connector_execution_metric(
    result
):
    """
    Canonical Connector execution result를
    process-lifetime health metrics에 반영한다.
    """

    if not isinstance(
        result,
        dict
    ):
        return False

    connector_id = str(
        result.get(
            "connector_id",
            "UNKNOWN"
        )
    )

    source_id = str(
        result.get(
            "source_id",
            ""
        )
    )

    entry = (
        _get_connector_metric_entry(
            connector_id,
            source_id
        )
    )

    now = datetime.now(
        timezone.utc
    ).isoformat()

    CONNECTOR_HEALTH_METRICS[
        "total_executions"
    ] += 1

    entry[
        "total_executions"
    ] += 1

    if result.get("ok"):

        CONNECTOR_HEALTH_METRICS[
            "successful_executions"
        ] += 1

        entry[
            "successful_executions"
        ] += 1

        record_count = int(
            result.get(
                "record_count",
                result.get(
                    "persisted_count",
                    0
                )
            )
            or 0
        )

        inserted_count = int(
            result.get(
                "inserted_count",
                0
            )
            or 0
        )

        # 기존 non-batch executor 호환
        if (
            "inserted_count"
            not in result
        ):
            inserted_count = max(
                0,
                int(
                    result.get(
                        "persisted_count",
                        0
                    )
                    or 0
                )
                -
                int(
                    result.get(
                        "idempotent_count",
                        0
                    )
                    or 0
                )
            )

        idempotent_count = int(
            result.get(
                "idempotent_count",
                0
            )
            or 0
        )

        CONNECTOR_HEALTH_METRICS[
            "total_records"
        ] += record_count

        CONNECTOR_HEALTH_METRICS[
            "inserted_records"
        ] += inserted_count

        CONNECTOR_HEALTH_METRICS[
            "idempotent_records"
        ] += idempotent_count

        entry[
            "total_records"
        ] += record_count

        entry[
            "inserted_records"
        ] += inserted_count

        entry[
            "idempotent_records"
        ] += idempotent_count

        entry[
            "consecutive_failures"
        ] = 0

        entry[
            "last_success_at"
        ] = now

        CONNECTOR_HEALTH_METRICS[
            "last_success_at"
        ] = now

        _persist_connector_health_metrics()

        memory_store.recover_connector_failure_events(
            connector_id=
                connector_id,
            source_id=
                source_id,
            recovery_note=
                "Recovered by successful connector execution"
        )

        return True

    CONNECTOR_HEALTH_METRICS[
        "failed_executions"
    ] += 1

    entry[
        "failed_executions"
    ] += 1

    entry[
        "consecutive_failures"
    ] += 1

    failure = result.get(
        "failure"
    ) or {}

    failure_code = str(
        failure.get(
            "code",
            "CONNECTOR_EXECUTION_FAILED"
        )
    )

    failure_message = str(
        failure.get(
            "message",
            ""
        )
    )

    entry[
        "last_failure_at"
    ] = now

    entry[
        "last_failure_code"
    ] = failure_code

    entry[
        "last_failure_message"
    ] = failure_message

    CONNECTOR_HEALTH_METRICS[
        "last_failure_at"
    ] = now

    CONNECTOR_HEALTH_METRICS[
        "last_failure_code"
    ] = failure_code

    CONNECTOR_HEALTH_METRICS[
        "last_failure_message"
    ] = failure_message

    _persist_connector_health_metrics()

    failure_category = str(
        failure.get(
            "category",
            ""
        )
        or ""
    )

    failure_stage = str(
        failure.get(
            "stage",
            result.get(
                "stage",
                ""
            )
        )
        or ""
    )

    event_id = (
        "CONNECTOR_FAILURE:"
        + connector_id
        + ":"
        + now
    )

    memory_store.add_connector_failure_event(
        {
            "event_id":
                event_id,
            "connector_id":
                connector_id,
            "source_id":
                source_id,
            "failure_code":
                failure_code,
            "failure_message":
                failure_message,
            "failure_category":
                failure_category,
            "failure_stage":
                failure_stage,
            "occurred_at":
                now,
        }
    )

    return True


def get_connector_health_metrics():
    """
    Process-lifetime Connector observability metrics.
    """

    total = int(
        CONNECTOR_HEALTH_METRICS[
            "total_executions"
        ]
    )

    success = int(
        CONNECTOR_HEALTH_METRICS[
            "successful_executions"
        ]
    )

    failed = int(
        CONNECTOR_HEALTH_METRICS[
            "failed_executions"
        ]
    )

    if total:
        success_rate = round(
            (
                success
                / total
            )
            * 100,
            2
        )
    else:
        success_rate = 100.0

    connectors = []

    for connector_id in sorted(
        CONNECTOR_HEALTH_METRICS[
            "by_connector"
        ]
    ):

        item = dict(
            CONNECTOR_HEALTH_METRICS[
                "by_connector"
            ][
                connector_id
            ]
        )

        if (
            item[
                "consecutive_failures"
            ]
            >= 3
        ):
            item["status"] = "DEGRADED"

        elif (
            item[
                "failed_executions"
            ]
            > 0
            and
            item[
                "successful_executions"
            ]
            == 0
        ):
            item["status"] = "DEGRADED"

        else:
            item["status"] = "OK"

        connectors.append(
            item
        )

    overall_status = "OK"

    if any(
        item["status"]
        == "DEGRADED"
        for item in connectors
    ):
        overall_status = "DEGRADED"

    return {
        "status":
            overall_status,

        "total_executions":
            total,

        "successful_executions":
            success,

        "failed_executions":
            failed,

        "success_rate_percent":
            success_rate,

        "total_records":
            int(
                CONNECTOR_HEALTH_METRICS[
                    "total_records"
                ]
            ),

        "inserted_records":
            int(
                CONNECTOR_HEALTH_METRICS[
                    "inserted_records"
                ]
            ),

        "idempotent_records":
            int(
                CONNECTOR_HEALTH_METRICS[
                    "idempotent_records"
                ]
            ),

        "last_success_at":
            CONNECTOR_HEALTH_METRICS[
                "last_success_at"
            ],

        "last_failure_at":
            CONNECTOR_HEALTH_METRICS[
                "last_failure_at"
            ],

        "last_failure_code":
            CONNECTOR_HEALTH_METRICS[
                "last_failure_code"
            ],

        "last_failure_message":
            CONNECTOR_HEALTH_METRICS[
                "last_failure_message"
            ],

        "connector_count":
            len(connectors),

        "connectors":
            connectors
    }





# =========================================================
# Phase 1-L-6
# Duplicate / Idempotent Atomic Ingestion
# =========================================================

def calculate_ingestion_batch_hash(
    connector_id,
    source_id,
    raw_objects
):
    if not isinstance(
        raw_objects,
        list
    ):
        raise ValueError(
            "INGESTION_BATCH_RECORDS_NOT_LIST"
        )

    canonical_records = []

    for raw in raw_objects:

        if not isinstance(
            raw,
            dict
        ):
            raise ValueError(
                "INVALID_RAW_INGESTION_OBJECT"
            )

        canonical_records.append(
            {
                "source_id":
                    str(
                        raw.get(
                            "source_id",
                            ""
                        )
                    ),

                "external_record_id":
                    str(
                        raw.get(
                            "external_record_id",
                            ""
                        )
                    ),

                "payload_hash":
                    str(
                        raw.get(
                            "payload_hash",
                            ""
                        )
                    )
            }
        )

    canonical_records.sort(
        key=lambda item: (
            item["source_id"],
            item["external_record_id"],
            item["payload_hash"]
        )
    )

    canonical = json.dumps(
        {
            "connector_id":
                str(connector_id),

            "source_id":
                str(source_id),

            "records":
                canonical_records
        },
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":")
    )

    return hashlib.sha256(
        canonical.encode("utf-8")
    ).hexdigest()


def create_ingestion_batch_object(
    connector_id,
    source_id,
    raw_objects
):
    connector_id = str(
        connector_id or ""
    ).strip()

    source_id = str(
        source_id or ""
    ).strip()

    if not connector_id:
        raise ValueError(
            "CONNECTOR_ID_REQUIRED"
        )

    if not source_id:
        raise ValueError(
            "CONNECTOR_SOURCE_ID_REQUIRED"
        )

    raw_objects = list(
        raw_objects or []
    )

    for raw in raw_objects:

        if (
            str(
                raw.get(
                    "source_id",
                    ""
                )
            )
            != source_id
        ):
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

    batch_hash = (
        calculate_ingestion_batch_hash(
            connector_id,
            source_id,
            raw_objects
        )
    )

    batch_id = (
        "BATCH_"
        + batch_hash[:24]
    )

    return {
        "batch_id":
            batch_id,

        "connector_id":
            connector_id,

        "source_id":
            source_id,

        "batch_hash":
            batch_hash,

        "hash_algorithm":
            "SHA-256",

        "record_count":
            len(raw_objects),

        "raw_objects":
            raw_objects,

        "created_at":
            datetime.now(
                timezone.utc
            ).isoformat()
    }


def create_connector_execution_failure(
    connector_id,
    source_id,
    code,
    message="",
    exception_type="",
    context=None
):
    return {
        "ok": False,

        "connector_id":
            str(
                connector_id or ""
            ),

        "source_id":
            str(
                source_id or ""
            ),

        "persisted_count": 0,

        "idempotent_count": 0,

        "failed_count": 1,

        "records": [],

        "failure": {
            "category":
                CONNECTOR_EXECUTION_FAILURE_CATEGORY,

            "code":
                str(
                    code or
                    "CONNECTOR_EXECUTION_FAILED"
                ),

            "message":
                str(
                    message or ""
                ),

            "exception_type":
                str(
                    exception_type or ""
                ),

            "context":
                (
                    dict(context)
                    if isinstance(
                        context,
                        dict
                    )
                    else {}
                ),

            "timestamp":
                datetime.now(
                    timezone.utc
                ).isoformat()
        }
    }


def validate_connector_source_for_execution(
    source_id
):
    source_id = str(
        source_id or ""
    ).strip()

    if not source_id:
        return {
            "ok": False,
            "error":
                "CONNECTOR_SOURCE_ID_REQUIRED"
        }

    source = (
        memory_store
        .get_data_source(
            source_id
        )
    )

    if source is None:
        return {
            "ok": False,
            "error":
                "CONNECTOR_SOURCE_NOT_FOUND"
        }

    if not bool(
        source.get(
            "enabled"
        )
    ):
        return {
            "ok": False,
            "error":
                "CONNECTOR_SOURCE_DISABLED"
        }

    return {
        "ok": True,
        "source": source
    }


def execute_connector_safely(
    connector_id,
    source_id,
    connector_callable
):
    """
    Phase 1-L-5 canonical Connector execution wrapper.

    connector_callable:
        인자를 받지 않는 callable.
        canonical connector result를 반환해야 한다.

    Fail-closed:
    - unknown / disabled source
    - callable error
    - malformed connector result
    - source mismatch
    - VERIFIED escalation
    - raw persistence failure
    """

    connector_id = str(
        connector_id or ""
    ).strip()

    source_id = str(
        source_id or ""
    ).strip()

    if not connector_id:
        return (
            create_connector_execution_failure(
                connector_id,
                source_id,
                "CONNECTOR_ID_REQUIRED"
            )
        )

    if not callable(
        connector_callable
    ):
        return (
            create_connector_execution_failure(
                connector_id,
                source_id,
                "CONNECTOR_NOT_CALLABLE"
            )
        )

    source_check = (
        validate_connector_source_for_execution(
            source_id
        )
    )

    if not source_check.get(
        "ok"
    ):
        return (
            create_connector_execution_failure(
                connector_id,
                source_id,
                source_check.get(
                    "error"
                ),
                context={
                    "stage":
                        "SOURCE_PRECHECK"
                }
            )
        )

    try:

        result = connector_callable()

    except Exception as exc:

        return (
            create_connector_execution_failure(
                connector_id,
                source_id,
                "CONNECTOR_EXECUTION_EXCEPTION",
                message=str(exc),
                exception_type=
                    type(exc).__name__,
                context={
                    "stage":
                        "CONNECTOR_EXECUTION"
                }
            )
        )

    validation = (
        validate_connector_result(
            result
        )
    )

    if not validation.get(
        "ok"
    ):
        return (
            create_connector_execution_failure(
                connector_id,
                source_id,
                validation.get(
                    "error",
                    "CONNECTOR_RESULT_INVALID"
                ),
                context={
                    "stage":
                        "RESULT_VALIDATION",
                    "validation":
                        validation
                }
            )
        )

    if (
        str(
            result.get(
                "connector_id",
                ""
            )
        )
        != connector_id
    ):
        return (
            create_connector_execution_failure(
                connector_id,
                source_id,
                "CONNECTOR_ID_MISMATCH",
                context={
                    "stage":
                        "RESULT_VALIDATION",

                    "returned_connector_id":
                        result.get(
                            "connector_id"
                        )
                }
            )
        )

    if (
        str(
            result.get(
                "source_id",
                ""
            )
        )
        != source_id
    ):
        return (
            create_connector_execution_failure(
                connector_id,
                source_id,
                "CONNECTOR_SOURCE_MISMATCH",
                context={
                    "stage":
                        "RESULT_VALIDATION",

                    "returned_source_id":
                        result.get(
                            "source_id"
                        )
                }
            )
        )

    if not bool(
        result.get(
            "ok"
        )
    ):
        return (
            create_connector_execution_failure(
                connector_id,
                source_id,
                "CONNECTOR_RETURNED_FAILURE",
                message=str(
                    result.get(
                        "failure"
                    )
                ),
                context={
                    "stage":
                        "CONNECTOR_RESULT"
                }
            )
        )

    persisted = []
    idempotent_count = 0

    for index, record in enumerate(
        result.get(
            "records",
            []
        )
    ):

        try:

            raw = (
                create_raw_ingestion_object(
                    connector_id=
                        connector_id,
                    connector_record=
                        record
                )
            )

            persistence = (
                memory_store
                .add_raw_ingestion_record(
                    raw
                )
            )

            if persistence.get(
                "idempotent"
            ):
                idempotent_count += 1

            persisted.append(
                {
                    "index":
                        index,

                    "external_record_id":
                        record.get(
                            "external_record_id"
                        ),

                    "ingestion_id":
                        persistence.get(
                            "ingestion_id"
                        ),

                    "idempotent":
                        bool(
                            persistence.get(
                                "idempotent"
                            )
                        )
                }
            )

        except Exception as exc:

            return (
                create_connector_execution_failure(
                    connector_id,
                    source_id,
                    "CONNECTOR_PERSISTENCE_FAILED",
                    message=str(exc),
                    exception_type=
                        type(exc).__name__,
                    context={
                        "stage":
                            "RAW_PERSISTENCE",
                        "record_index":
                            index,
                        "persisted_before_failure":
                            len(
                                persisted
                            )
                    }
                )
            )

    return {
        "ok": True,

        "connector_id":
            connector_id,

        "source_id":
            source_id,

        "record_count":
            len(
                result.get(
                    "records",
                    []
                )
            ),

        "persisted_count":
            len(
                persisted
            ),

        "idempotent_count":
            idempotent_count,

        "failed_count": 0,

        "records":
            persisted,

        "failure":
            None,

        "completed_at":
            datetime.now(
                timezone.utc
            ).isoformat()
    }



def execute_connector_batch_safely(
    connector_id,
    source_id,
    connector_callable
):
    """
    Phase 1-L-6 canonical atomic Connector executor.
    """

    connector_id = str(
        connector_id or ""
    ).strip()

    source_id = str(
        source_id or ""
    ).strip()

    source_check = (
        validate_connector_source_for_execution(
            source_id
        )
    )

    if not source_check.get("ok"):

        return create_connector_execution_failure(
            connector_id,
            source_id,
            source_check.get(
                "error"
            ),
            context={
                "stage":
                    "SOURCE_PRECHECK"
            }
        )

    if not callable(
        connector_callable
    ):
        return create_connector_execution_failure(
            connector_id,
            source_id,
            "CONNECTOR_NOT_CALLABLE"
        )

    try:

        result = connector_callable()

        validation = (
            validate_connector_result(
                result
            )
        )

        if not validation.get(
            "ok"
        ):
            return (
                create_connector_execution_failure(
                    connector_id,
                    source_id,
                    validation.get(
                        "error",
                        "CONNECTOR_RESULT_INVALID"
                    ),
                    context={
                        "stage":
                            "RESULT_VALIDATION"
                    }
                )
            )

        if (
            str(
                result.get(
                    "connector_id",
                    ""
                )
            )
            != connector_id
        ):
            return create_connector_execution_failure(
                connector_id,
                source_id,
                "CONNECTOR_ID_MISMATCH"
            )

        if (
            str(
                result.get(
                    "source_id",
                    ""
                )
            )
            != source_id
        ):
            return create_connector_execution_failure(
                connector_id,
                source_id,
                "CONNECTOR_SOURCE_MISMATCH"
            )

        raw_objects = []

        for record in result.get(
            "records",
            []
        ):

            raw_objects.append(
                create_raw_ingestion_object(
                    connector_id=
                        connector_id,
                    connector_record=
                        record
                )
            )

        batch = (
            create_ingestion_batch_object(
                connector_id,
                source_id,
                raw_objects
            )
        )

        persistence = (
            memory_store
            .add_raw_ingestion_batch_atomic(
                batch
            )
        )

        return {
            "ok": True,

            "connector_id":
                connector_id,

            "source_id":
                source_id,

            "batch_id":
                persistence[
                    "batch_id"
                ],

            "batch_hash":
                batch[
                    "batch_hash"
                ],

            "record_count":
                persistence[
                    "record_count"
                ],

            "inserted_count":
                persistence[
                    "inserted_count"
                ],

            "idempotent_count":
                persistence[
                    "idempotent_count"
                ],

            "batch_idempotent":
                persistence[
                    "idempotent"
                ],

            "records":
                persistence.get(
                    "records",
                    []
                ),

            "failure":
                None
        }

    except Exception as exc:

        return (
            create_connector_execution_failure(
                connector_id,
                source_id,
                "CONNECTOR_ATOMIC_INGESTION_FAILED",
                message=str(exc),
                exception_type=
                    type(exc).__name__,
                context={
                    "stage":
                        "ATOMIC_INGESTION"
                }
            )
        )



# =========================================================
# Phase 1-L-7
# Connector Executor Metrics Wrappers
# =========================================================

_execute_connector_safely_core = (
    execute_connector_safely
)

_execute_connector_batch_safely_core = (
    execute_connector_batch_safely
)


def execute_connector_safely(
    connector_id,
    source_id,
    connector_callable
):
    result = (
        _execute_connector_safely_core(
            connector_id,
            source_id,
            connector_callable
        )
    )

    record_connector_execution_metric(
        result
    )

    return result


def execute_connector_batch_safely(
    connector_id,
    source_id,
    connector_callable
):
    result = (
        _execute_connector_batch_safely_core(
            connector_id,
            source_id,
            connector_callable
        )
    )

    record_connector_execution_metric(
        result
    )

    return result


def create_fact_from_raw_ingestion(
    ingestion_id,
    fact_id,
    fact_key,
    fact_value,
    version=1,
    verification_status="UNVERIFIED",
    verified_by="",
    verification_note=""
):
    """
    Raw ingestion 기반 Fact 생성 helper.

    Connector/Raw 자체는 VERIFIED 권한을 갖지 않는다.
    VERIFIED 상태를 사용하려면 verified_by가 반드시 필요하다.
    """

    verification_status = str(
        verification_status or ""
    ).strip().upper()

    allowed = {
        "PROVIDED",
        "UNVERIFIED",
        "VERIFIED",
        "REJECTED"
    }

    if verification_status not in allowed:
        raise ValueError(
            "INVALID_FACT_VERIFICATION_STATUS"
        )

    if (
        verification_status
        == "VERIFIED"
        and not str(
            verified_by or ""
        ).strip()
    ):
        raise ValueError(
            "VERIFIED_FACT_REQUIRES_VERIFIER"
        )

    raw = (
        memory_store
        .get_raw_ingestion_record(
            ingestion_id
        )
    )

    if raw is None:
        raise ValueError(
            "RAW_INGESTION_NOT_FOUND"
        )

    source_id = str(
        raw["source_id"]
    )

    return create_fact_version_object(
        fact_id=fact_id,
        fact_key=fact_key,
        fact_value=fact_value,
        version=version,
        source_type="CONNECTED_DB",
        source_ref=source_id,
        verification_status=
            verification_status,
        created_by=(
            str(verified_by)
            if verified_by
            else "RAW_INGESTION_PIPELINE"
        ),
        status="CURRENT"
    )


def create_fact_version_object(
    fact_id,
    fact_key,
    fact_value,
    version=1,
    source_type="UNKNOWN",
    source_ref="",
    verification_status="UNVERIFIED",
    created_by="SYSTEM",
    status="CURRENT"
):
    """
    Immutable Fact Version Object 생성.
    """

    normalized_key = str(
        fact_key or ""
    ).strip()

    normalized_value = (
        normalize_fact_value(
            fact_value
        )
    )

    if not str(fact_id).strip():
        raise ValueError(
            "fact_id cannot be empty"
        )

    if not normalized_key:
        raise ValueError(
            "fact_key cannot be empty"
        )

    version = int(version)

    if version < 1:
        raise ValueError(
            "fact_version must be >= 1"
        )

    fact_hash = calculate_fact_hash(
        normalized_key,
        fact_value
    )

    return {
        "fact_id": str(fact_id),
        "fact_version": version,

        "fact_key": normalized_key,
        "fact_value": normalized_value,

        "source_type": str(
            source_type
        ),
        "source_ref": str(
            source_ref
        ),
        "verification_status": str(
            verification_status
        ),

        "fact_hash": fact_hash,
        "hash_algorithm": "SHA-256",

        "status": str(status),

        "created_by": str(
            created_by
        ),

        "created_at": datetime.now(
            timezone.utc
        ).isoformat()
    }


def create_content_object(
    content_id,
    content_body,
    version=1,
    created_by="SYSTEM"
):
    """
    게시 승인 단위가 되는 canonical Content Object.
    """

    normalized_body = normalize_content_body(
        content_body
    )

    content_hash = calculate_content_hash(
        normalized_body
    )

    return {
        "content_id": str(content_id),
        "content_version": int(version),
        "content_body": normalized_body,
        "content_hash": content_hash,
        "hash_algorithm": "SHA-256",
        "created_by": str(created_by),
        "created_at": datetime.now(
            timezone.utc
        ).isoformat()
    }


APPROVAL_WORKFLOW_STATES = {
    "DRAFT",
    "QA_PENDING",
    "QA_REVISE",
    "QA_BLOCKED",
    "QA_APPROVED",
    "CEO_PENDING",
    "CEO_REJECTED",
    "CEO_APPROVED",
    "PUBLISH_READY",
    "PUBLISHED"
}


APPROVAL_ACTOR_ROLES = {
    "QA": {
        "AGENT 09",
        "AGENT09",
        "09",
        "QA"
    },

    "CEO": {
        "CEO"
    },

    "PUBLISHER": {
        "AGENT 10",
        "AGENT10",
        "10",
        "PUBLISHER"
    },

    "SYSTEM": {
        "SYSTEM"
    }
}


def normalize_approval_actor(actor):
    return str(
        actor or ""
    ).strip().upper()


def validate_approval_actor(
    actor,
    required_role
):
    actor = normalize_approval_actor(
        actor
    )

    required_role = str(
        required_role or ""
    ).strip().upper()

    allowed = APPROVAL_ACTOR_ROLES.get(
        required_role
    )

    if allowed is None:
        return {
            "ok": False,
            "error": "UNKNOWN_APPROVAL_ROLE",
            "required_role": required_role,
            "actor": actor
        }

    if actor not in allowed:
        return {
            "ok": False,
            "error": "APPROVAL_ACTOR_NOT_AUTHORIZED",
            "required_role": required_role,
            "actor": actor
        }

    return {
        "ok": True,
        "actor": actor,
        "required_role": required_role
    }


APPROVAL_WORKFLOW_TRANSITIONS = {
    "DRAFT": {
        "QA_PENDING"
    },

    "QA_PENDING": {
        "QA_APPROVED",
        "QA_REVISE",
        "QA_BLOCKED"
    },

    "QA_REVISE": {
        "QA_PENDING"
    },

    "QA_BLOCKED": {
        "QA_PENDING"
    },

    "QA_APPROVED": {
        "CEO_PENDING"
    },

    "CEO_PENDING": {
        "CEO_APPROVED",
        "CEO_REJECTED"
    },

    "CEO_REJECTED": {
        "CEO_PENDING"
    },

    "CEO_APPROVED": {
        "PUBLISH_READY"
    },

    "PUBLISH_READY": {
        "PUBLISHED"
    },

    "PUBLISHED": set()
}


def _derive_approval_workflow_state(
    qa_status,
    ceo_approved
):
    """
    Legacy approval state를
    Approval Workflow State로 변환한다.
    """

    if qa_status == "REVISE":
        return "QA_REVISE"

    if qa_status == "BLOCK":
        return "QA_BLOCKED"

    if qa_status == "PASS":
        if bool(ceo_approved):
            return "CEO_APPROVED"

        return "CEO_PENDING"

    return "DRAFT"


DEFAULT_PUBLISH_APPROVAL_STATE = {
    "approval_workflow_state": "DRAFT",

    "qa_status": None,
    "qa_reason": "",

    "qa_approved_content_id": "",
    "qa_approved_version": None,
    "qa_approved_hash": "",
    "qa_approved_binding_hash": "",
    "qa_approved_binding_count": 0,

    "ceo_approved": False,
    "ceo_approval_note": "",

    "ceo_approved_content_id": "",
    "ceo_approved_version": None,
    "ceo_approved_hash": "",
    "ceo_approved_binding_hash": "",
    "ceo_approved_binding_count": 0
}


def _load_publish_approval_state():
    """
    SQLite runtime_state에서 Publisher 승인 상태를 복원한다.

    안전 규칙:
    - QA 상태는 PASS / REVISE / BLOCK / None만 허용
    - QA PASS가 아니면 CEO 승인은 강제로 False
    """
    default_state = dict(
        DEFAULT_PUBLISH_APPROVAL_STATE
    )

    try:
        saved = memory_store.get_state(
            "publish_approval_state",
            default=None
        )

        if not isinstance(saved, dict):
            print(
                "[PUBLISH_STATE_RESTORE_OK] "
                "no saved state; using defaults"
            )
            return default_state

        qa_status = saved.get("qa_status")

        if qa_status not in {
            None,
            "PASS",
            "REVISE",
            "BLOCK"
        }:
            qa_status = None

        saved_workflow_state = str(
            saved.get(
                "approval_workflow_state",
                ""
            )
        ).strip().upper()

        if (
            saved_workflow_state
            not in APPROVAL_WORKFLOW_STATES
        ):
            saved_workflow_state = (
                _derive_approval_workflow_state(
                    qa_status,
                    bool(
                        saved.get(
                            "ceo_approved",
                            False
                        )
                    )
                )
            )

        restored = {
            "approval_workflow_state":
                saved_workflow_state,
            "qa_status": qa_status,
            "qa_reason": str(
                saved.get("qa_reason", "")
            ),

            "qa_approved_content_id": str(
                saved.get(
                    "qa_approved_content_id",
                    ""
                )
            ),
            "qa_approved_version": saved.get(
                "qa_approved_version"
            ),
            "qa_approved_hash": str(
                saved.get(
                    "qa_approved_hash",
                    ""
                )
            ),
            "qa_approved_binding_hash": str(
                saved.get(
                    "qa_approved_binding_hash",
                    ""
                )
            ),
            "qa_approved_binding_count": int(
                saved.get(
                    "qa_approved_binding_count",
                    0
                ) or 0
            ),

            "ceo_approved": bool(
                saved.get("ceo_approved", False)
            ),
            "ceo_approval_note": str(
                saved.get(
                    "ceo_approval_note",
                    ""
                )
            ),

            "ceo_approved_content_id": str(
                saved.get(
                    "ceo_approved_content_id",
                    ""
                )
            ),
            "ceo_approved_version": saved.get(
                "ceo_approved_version"
            ),
            "ceo_approved_hash": str(
                saved.get(
                    "ceo_approved_hash",
                    ""
                )
            ),
            "ceo_approved_binding_hash": str(
                saved.get(
                    "ceo_approved_binding_hash",
                    ""
                )
            ),
            "ceo_approved_binding_count": int(
                saved.get(
                    "ceo_approved_binding_count",
                    0
                ) or 0
            )
        }

        # Hard safety invariant
        if restored["qa_status"] != "PASS":
            restored["qa_approved_content_id"] = ""
            restored["qa_approved_version"] = None
            restored["qa_approved_hash"] = ""
            restored["qa_approved_binding_hash"] = ""
            restored["qa_approved_binding_count"] = 0

            restored["ceo_approved"] = False
            restored["ceo_approval_note"] = ""

            restored["ceo_approved_content_id"] = ""
            restored["ceo_approved_version"] = None
            restored["ceo_approved_hash"] = ""
            restored["ceo_approved_binding_hash"] = ""
            restored["ceo_approved_binding_count"] = 0

        print(
            "[PUBLISH_STATE_RESTORE_OK] "
            f"qa_status={restored['qa_status']}, "
            f"ceo_approved={restored['ceo_approved']}"
        )

        return restored

    except Exception as e:
        print(
            "[PUBLISH_STATE_RESTORE_ERROR] "
            + str(e)
        )
        return default_state


PUBLISH_APPROVAL_STATE = (
    _load_publish_approval_state()
)


def _persist_publish_approval_state():
    """
    현재 Publisher 승인 상태를 SQLite에 즉시 저장한다.
    """
    try:
        persisted = execute_persistence_operation(
            lambda: memory_store.set_state(
                "publish_approval_state",
                dict(PUBLISH_APPROVAL_STATE)
            ),
            operation_name=(
                "PUBLISH_APPROVAL_STATE_WRITE"
            ),
            context={
                "state_key":
                "publish_approval_state"
            }
        )

        if not persisted.get("ok"):
            return False

        return True

    except Exception as e:
        print(
            "[PUBLISH_STATE_WRITE_ERROR] "
            + str(e)
        )
        return False

def calculate_content_fact_binding_hash(
    content_id,
    version
):
    """
    특정 Content Version의 Fact Binding 전체를
    canonical JSON + SHA-256으로 고정한다.

    Binding 순서가 달라도 동일한 Snapshot이면
    동일한 Hash가 생성된다.
    """

    bindings = (
        memory_store.list_content_fact_bindings(
            content_id,
            version
        )
    )

    canonical = []

    for binding in bindings:
        canonical.append({
            "fact_id": str(
                binding.get(
                    "fact_id",
                    ""
                )
            ),
            "fact_version": int(
                binding.get(
                    "fact_version",
                    0
                )
            ),
            "fact_hash": str(
                binding.get(
                    "fact_hash",
                    ""
                )
            )
        })

    canonical.sort(
        key=lambda item: (
            item["fact_id"],
            item["fact_version"],
            item["fact_hash"]
        )
    )

    payload = json.dumps(
        canonical,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":")
    )

    binding_hash = hashlib.sha256(
        payload.encode("utf-8")
    ).hexdigest()

    return {
        "binding_hash": binding_hash,
        "binding_count": len(canonical),
        "bindings": canonical
    }


def validate_approval_workflow_transition(
    from_state,
    to_state
):
    """
    Approval Workflow 상태 전이가
    허용되는지 검증한다.
    """

    from_state = str(
        from_state or ""
    ).strip().upper()

    to_state = str(
        to_state or ""
    ).strip().upper()

    if from_state not in APPROVAL_WORKFLOW_STATES:
        return {
            "ok": False,
            "error": "INVALID_APPROVAL_FROM_STATE",
            "from_state": from_state,
            "to_state": to_state
        }

    if to_state not in APPROVAL_WORKFLOW_STATES:
        return {
            "ok": False,
            "error": "INVALID_APPROVAL_TO_STATE",
            "from_state": from_state,
            "to_state": to_state
        }

    # 동일 상태 재적용은 idempotent 허용
    if from_state == to_state:
        return {
            "ok": True,
            "allowed": True,
            "idempotent": True,
            "from_state": from_state,
            "to_state": to_state
        }

    allowed_targets = (
        APPROVAL_WORKFLOW_TRANSITIONS.get(
            from_state,
            set()
        )
    )

    allowed = to_state in allowed_targets

    return {
        "ok": allowed,
        "allowed": allowed,
        "idempotent": False,
        "from_state": from_state,
        "to_state": to_state,
        "error": (
            None
            if allowed
            else "INVALID_APPROVAL_TRANSITION"
        )
    }


def transition_approval_workflow_state(
    to_state,
    actor="SYSTEM",
    reason=""
):
    """
    Approval Workflow State를
    허용된 전이 규칙에 따라 변경한다.
    """

    from_state = get_approval_workflow_state()

    validation = (
        validate_approval_workflow_transition(
            from_state,
            to_state
        )
    )

    if not validation.get("ok"):
        shared_memory.add_approval_event(
            event_type="APPROVAL_WORKFLOW_TRANSITION",
            actor=str(actor),
            status="BLOCKED",
            reason=(
                f"{from_state} -> "
                f"{str(to_state).upper()}"
            ),
            note=str(reason)
        )

        return validation

    to_state = str(
        to_state
    ).strip().upper()

    PUBLISH_APPROVAL_STATE[
        "approval_workflow_state"
    ] = to_state

    shared_memory.add_approval_event(
        event_type="APPROVAL_WORKFLOW_TRANSITION",
        actor=str(actor),
        status="ALLOWED",
        reason=(
            f"{from_state} -> {to_state}"
        ),
        note=str(reason)
    )

    persisted = (
        _persist_publish_approval_state()
    )

    if not persisted:
        set_operational_mode(
            "DEGRADED_APPROVAL",
            reason=(
                "Approval recovery persistence failed"
            ),
            source="APPROVAL_RECOVERY"
        )

    return {
        "ok": True,
        "from_state": from_state,
        "to_state": to_state,
        "idempotent": validation.get(
            "idempotent",
            False
        ),
        "persisted": persisted
    }


def resume_revision_workflow(
    actor="SYSTEM",
    reason=""
):
    """
    Revision / Block 상태에서
    다시 QA 검토 대기 상태로 이동한다.
    """

    current = get_approval_workflow_state()

    if current not in {
        "QA_REVISE",
        "QA_BLOCKED"
    }:
        return {
            "ok": False,
            "error": "REVISION_RESUME_NOT_ALLOWED",
            "current_state": current
        }

    return transition_approval_workflow_state(
        "QA_PENDING",
        actor=actor,
        reason=reason
    )


def resume_ceo_review_workflow(
    actor="SYSTEM",
    reason=""
):
    """
    CEO_REJECTED 상태에서
    다시 CEO 검토 대기 상태로 이동한다.
    """

    current = get_approval_workflow_state()

    if current != "CEO_REJECTED":
        return {
            "ok": False,
            "error": "CEO_REVIEW_RESUME_NOT_ALLOWED",
            "current_state": current
        }

    return transition_approval_workflow_state(
        "CEO_PENDING",
        actor=actor,
        reason=reason
    )


def get_approval_workflow_state():
    """
    현재 Approval Workflow State를 반환한다.
    """

    state = str(
        PUBLISH_APPROVAL_STATE.get(
            "approval_workflow_state",
            "DRAFT"
        )
    ).strip().upper()

    if state not in APPROVAL_WORKFLOW_STATES:
        state = _derive_approval_workflow_state(
            PUBLISH_APPROVAL_STATE.get(
                "qa_status"
            ),
            PUBLISH_APPROVAL_STATE.get(
                "ceo_approved",
                False
            )
        )

    return state


def _clear_qa_approval_snapshot():
    PUBLISH_APPROVAL_STATE[
        "qa_approved_content_id"
    ] = ""

    PUBLISH_APPROVAL_STATE[
        "qa_approved_version"
    ] = None

    PUBLISH_APPROVAL_STATE[
        "qa_approved_hash"
    ] = ""

    PUBLISH_APPROVAL_STATE[
        "qa_approved_binding_hash"
    ] = ""

    PUBLISH_APPROVAL_STATE[
        "qa_approved_binding_count"
    ] = 0


def _clear_ceo_approval_snapshot():
    PUBLISH_APPROVAL_STATE[
        "ceo_approved"
    ] = False

    PUBLISH_APPROVAL_STATE[
        "ceo_approval_note"
    ] = ""

    PUBLISH_APPROVAL_STATE[
        "ceo_approved_content_id"
    ] = ""

    PUBLISH_APPROVAL_STATE[
        "ceo_approved_version"
    ] = None

    PUBLISH_APPROVAL_STATE[
        "ceo_approved_hash"
    ] = ""

    PUBLISH_APPROVAL_STATE[
        "ceo_approved_binding_hash"
    ] = ""

    PUBLISH_APPROVAL_STATE[
        "ceo_approved_binding_count"
    ] = 0


def persist_approval_or_recover(
    reason="",
    actor="SYSTEM",
    preserve_qa=False
):
    """
    Approval State 저장 실패 시
    안전 상태로 복구한다.
    """

    persisted = (
        _persist_publish_approval_state()
    )

    if persisted:
        return {
            "ok": True,
            "persisted": True
        }

    recovery = recover_approval_failure_state(
        reason=(
            reason
            or "Approval state persistence failed"
        ),
        actor=actor,
        preserve_qa=preserve_qa
    )

    return {
        "ok": False,
        "persisted": False,
        "error": (
            "APPROVAL_STATE_PERSISTENCE_FAILED"
        ),
        "recovery": recovery
    }


def recover_approval_failure_state(
    reason="",
    actor="SYSTEM",
    preserve_qa=False
):
    """
    Approval / Persistence failure 후
    게시 가능한 상태가 남지 않도록 안전 복구한다.
    """

    previous_state = get_approval_workflow_state()

    _clear_ceo_approval_snapshot()

    if preserve_qa and (
        PUBLISH_APPROVAL_STATE.get(
            "qa_status"
        ) == "PASS"
    ):
        PUBLISH_APPROVAL_STATE[
            "approval_workflow_state"
        ] = "CEO_PENDING"

    else:
        _clear_qa_approval_snapshot()

        PUBLISH_APPROVAL_STATE[
            "qa_status"
        ] = None

        PUBLISH_APPROVAL_STATE[
            "qa_reason"
        ] = str(reason or "")

        PUBLISH_APPROVAL_STATE[
            "approval_workflow_state"
        ] = "QA_PENDING"

    clear_publisher_content_request()

    shared_memory.add_approval_event(
        event_type="APPROVAL_RECOVERY",
        actor=str(actor),
        status=(
            PUBLISH_APPROVAL_STATE[
                "approval_workflow_state"
            ]
        ),
        reason=str(reason or ""),
        note=(
            f"previous_state={previous_state}; "
            f"preserve_qa={bool(preserve_qa)}"
        )
    )

    persisted = (
        _persist_publish_approval_state()
    )

    return {
        "ok": bool(persisted),
        "previous_state": previous_state,
        "workflow_state": (
            PUBLISH_APPROVAL_STATE[
                "approval_workflow_state"
            ]
        ),
        "publisher_request_cleared": True,
        "persisted": bool(persisted)
    }


def _invalidate_approval_chain(
    workflow_state,
    reason="",
    actor="SYSTEM",
    clear_qa=True
):
    """
    변경/거절/무결성 오류 발생 시
    downstream approval을 일관되게 무효화한다.
    """

    previous_state = (
        get_approval_workflow_state()
    )

    if clear_qa:
        _clear_qa_approval_snapshot()

    _clear_ceo_approval_snapshot()

    workflow_state = str(
        workflow_state
    ).strip().upper()

    if workflow_state not in APPROVAL_WORKFLOW_STATES:
        raise ValueError(
            "Invalid workflow state for invalidation: "
            + workflow_state
        )

    PUBLISH_APPROVAL_STATE[
        "approval_workflow_state"
    ] = workflow_state

    shared_memory.add_approval_event(
        event_type="APPROVAL_INVALIDATION",
        actor=str(actor),
        status=workflow_state,
        reason=str(reason),
        note=(
            f"previous_state={previous_state}; "
            f"clear_qa={bool(clear_qa)}"
        )
    )

    return {
        "ok": True,
        "previous_state": previous_state,
        "workflow_state": workflow_state
    }


def ensure_fact_version(
    fact_object,
    base_version=None
):
    """
    동일 fact_id/version/hash가 이미 존재하면
    idempotent success로 반환한다.
    """

    fact_id = str(
        fact_object.get(
            "fact_id",
            ""
        )
    )

    version = int(
        fact_object.get(
            "fact_version"
        )
    )

    requested_hash = str(
        fact_object.get(
            "fact_hash",
            ""
        )
    )

    existing = memory_store.get_fact_version(
        fact_id,
        version
    )

    if existing is not None:
        existing_hash = str(
            existing.get(
                "fact_hash",
                ""
            )
        )

        if existing_hash == requested_hash:
            return {
                "ok": True,
                "idempotent": True,
                "fact_id": fact_id,
                "fact_version": version,
                "fact_hash": existing_hash
            }

        return create_failure_result(
            code="FACT_VERSION_CONFLICT",
            category="STATE_CONFLICT",
            message=(
                "Same fact_id/version exists "
                "with a different hash"
            ),
            recoverable=True,
            retryable=False,
            severity="HIGH",
            context={
                "fact_id": fact_id,
                "fact_version": version
            }
        )

    result = memory_store.add_fact_version_as_current(
        fact_object,
        base_version=base_version
    )

    return {
        "ok": True,
        "idempotent": False,
        "result": result
    }


def ensure_content_version(
    content_object,
    base_version=None
):
    """
    동일 content_id/version/hash가 이미 존재하면
    idempotent success로 반환한다.
    """

    content_id = str(
        content_object.get(
            "content_id",
            ""
        )
    )

    version = int(
        content_object.get(
            "content_version"
        )
    )

    requested_hash = str(
        content_object.get(
            "content_hash",
            ""
        )
    )

    existing = memory_store.get_content_object(
        content_id,
        version
    )

    if existing is not None:
        existing_hash = str(
            existing.get(
                "content_hash",
                ""
            )
        )

        if existing_hash == requested_hash:
            return {
                "ok": True,
                "idempotent": True,
                "content_id": content_id,
                "content_version": version,
                "content_hash": existing_hash
            }

        return create_failure_result(
            code="CONTENT_VERSION_CONFLICT",
            category="STATE_CONFLICT",
            message=(
                "Same content_id/version exists "
                "with a different hash"
            ),
            recoverable=True,
            retryable=False,
            severity="HIGH",
            context={
                "content_id": content_id,
                "content_version": version
            }
        )

    result = add_content_version_with_invalidation(
        content_object,
        base_version=base_version
    )

    return {
        "ok": True,
        "idempotent": False,
        "result": result
    }


def add_content_version_with_invalidation(
    content_object,
    base_version=None
):
    """
    새 Content Version 저장 후
    기존 approval chain을 무효화한다.
    """

    result = (
        memory_store.add_content_version_as_current(
            content_object,
            base_version=base_version
        )
    )

    _invalidate_approval_chain(
        workflow_state="QA_PENDING",
        reason=(
            "Content version changed; "
            "previous approvals invalidated"
        ),
        actor="SYSTEM",
        clear_qa=True
    )

    _persist_publish_approval_state()

    return result


def bind_fact_to_content_with_invalidation(
    content_id,
    content_version,
    fact_id,
    fact_version
):
    """
    Fact Binding 변경 후
    기존 approval chain을 무효화한다.
    """

    result = (
        memory_store.bind_fact_to_content_version(
            content_id=content_id,
            content_version=content_version,
            fact_id=fact_id,
            fact_version=fact_version
        )
    )

    _invalidate_approval_chain(
        workflow_state="QA_PENDING",
        reason=(
            "Fact binding changed; "
            "previous approvals invalidated"
        ),
        actor="SYSTEM",
        clear_qa=True
    )

    _persist_publish_approval_state()

    return result


def set_qa_status(status, reason=""):
    status = str(status).strip().upper()

    if status not in {
        "PASS",
        "REVISE",
        "BLOCK"
    }:
        return {
            "ok": False,
            "error": (
                "QA status must be "
                "PASS, REVISE, or BLOCK"
            )
        }

    PUBLISH_APPROVAL_STATE[
        "qa_status"
    ] = status

    PUBLISH_APPROVAL_STATE[
        "qa_reason"
    ] = str(reason)

    # Legacy/global QA 변경은 Content-specific
    # QA/CEO approval snapshot을 모두 폐기한다.
    _clear_qa_approval_snapshot()
    _clear_ceo_approval_snapshot()

    if status == "REVISE":
        PUBLISH_APPROVAL_STATE[
            "approval_workflow_state"
        ] = "QA_REVISE"

    elif status == "BLOCK":
        PUBLISH_APPROVAL_STATE[
            "approval_workflow_state"
        ] = "QA_BLOCKED"

    else:
        # Global PASS에는 Content-specific approval이 없으므로
        # 아직 CEO approval 단계로 승격하지 않는다.
        PUBLISH_APPROVAL_STATE[
            "approval_workflow_state"
        ] = "QA_PENDING"

    shared_memory.add_approval_event(
        event_type="QA_STATUS",
        actor="Agent 09",
        status=status,
        reason=reason
    )

    persisted = (
        _persist_publish_approval_state()
    )

    return {
        "ok": True,
        "qa_status": status,
        "persisted": persisted
    }



def set_qa_content_approval(
    content_id,
    version,
    status,
    reason="",
    actor="Agent 09"
):
    """
    특정 Content Object의 정확한 SHA-256 Hash를
    QA 승인 대상으로 고정한다.

    PASS는 content_id + version + content_hash에 귀속된다.
    """

    actor_check = validate_approval_actor(
        actor,
        "QA"
    )

    if not actor_check["ok"]:
        shared_memory.add_approval_event(
            event_type="QA_CONTENT_APPROVAL",
            actor=str(actor),
            status="BLOCKED_UNAUTHORIZED_ACTOR",
            reason=actor_check["error"]
        )

        return actor_check

    status = str(status).strip().upper()

    if status not in {
        "PASS",
        "REVISE",
        "BLOCK"
    }:
        return {
            "ok": False,
            "error": (
                "QA status must be "
                "PASS, REVISE, or BLOCK"
            )
        }

    content = memory_store.get_content_object(
        content_id,
        version
    )

    if not content:
        return {
            "ok": False,
            "error": "Content Object not found"
        }

    stored_hash = str(
        content.get("content_hash", "")
    )

    recomputed_hash = calculate_content_hash(
        content.get("content_body", "")
    )

    # DB 본문과 저장 Hash 자체가 다르면 무조건 차단
    if stored_hash != recomputed_hash:

        PUBLISH_APPROVAL_STATE[
            "qa_status"
        ] = "BLOCK"

        PUBLISH_APPROVAL_STATE[
            "qa_reason"
        ] = "Content hash integrity mismatch"

        PUBLISH_APPROVAL_STATE[
            "approval_workflow_state"
        ] = "QA_BLOCKED"

        PUBLISH_APPROVAL_STATE[
            "qa_approved_content_id"
        ] = ""

        PUBLISH_APPROVAL_STATE[
            "qa_approved_version"
        ] = None

        PUBLISH_APPROVAL_STATE[
            "qa_approved_hash"
        ] = ""

        PUBLISH_APPROVAL_STATE[
            "qa_approved_binding_hash"
        ] = ""

        PUBLISH_APPROVAL_STATE[
            "qa_approved_binding_count"
        ] = 0

        PUBLISH_APPROVAL_STATE[
            "ceo_approved"
        ] = False

        PUBLISH_APPROVAL_STATE[
            "ceo_approval_note"
        ] = ""

        memory_store.update_content_status(
            content_id,
            version,
            "QA_BLOCKED_HASH_MISMATCH"
        )

        shared_memory.add_approval_event(
            event_type="QA_CONTENT_APPROVAL",
            actor=str(actor),
            status="BLOCKED_HASH_MISMATCH",
            reason=(
                "Stored content_hash does not match "
                "recomputed SHA-256"
            ),
            note=(
                f"content_id={content_id}; "
                f"version={version}"
            )
        )

        persisted = (
            _persist_publish_approval_state()
        )

        return {
            "ok": False,
            "qa_status": "BLOCK",
            "error": "CONTENT_HASH_MISMATCH",
            "persisted": persisted
        }

    # 새로운 QA 판정은 이전 CEO/PUBLISH 승인을 항상 폐기
    _clear_ceo_approval_snapshot()

    PUBLISH_APPROVAL_STATE[
        "qa_status"
    ] = status

    PUBLISH_APPROVAL_STATE[
        "qa_reason"
    ] = str(reason)

    binding_snapshot = (
        calculate_content_fact_binding_hash(
            content_id,
            version
        )
    )

    if status == "PASS":

        PUBLISH_APPROVAL_STATE[
            "qa_approved_content_id"
        ] = str(content_id)

        PUBLISH_APPROVAL_STATE[
            "qa_approved_version"
        ] = int(version)

        PUBLISH_APPROVAL_STATE[
            "qa_approved_hash"
        ] = stored_hash

        PUBLISH_APPROVAL_STATE[
            "qa_approved_binding_hash"
        ] = binding_snapshot[
            "binding_hash"
        ]

        PUBLISH_APPROVAL_STATE[
            "qa_approved_binding_count"
        ] = binding_snapshot[
            "binding_count"
        ]

        memory_store.update_content_status(
            content_id,
            version,
            "QA_APPROVED"
        )

        PUBLISH_APPROVAL_STATE[
            "approval_workflow_state"
        ] = "CEO_PENDING"

    else:

        PUBLISH_APPROVAL_STATE[
            "qa_approved_content_id"
        ] = ""

        PUBLISH_APPROVAL_STATE[
            "qa_approved_version"
        ] = None

        PUBLISH_APPROVAL_STATE[
            "qa_approved_hash"
        ] = ""

        PUBLISH_APPROVAL_STATE[
            "qa_approved_binding_hash"
        ] = ""

        PUBLISH_APPROVAL_STATE[
            "qa_approved_binding_count"
        ] = 0

        memory_store.update_content_status(
            content_id,
            version,
            (
                "QA_REVISE"
                if status == "REVISE"
                else "QA_BLOCKED"
            )
        )

        PUBLISH_APPROVAL_STATE[
            "approval_workflow_state"
        ] = (
            "QA_REVISE"
            if status == "REVISE"
            else "QA_BLOCKED"
        )

    shared_memory.add_approval_event(
        event_type="QA_CONTENT_APPROVAL",
        actor=str(actor),
        status=status,
        reason=reason,
        note=(
            f"content_id={content_id}; "
            f"version={version}; "
            f"hash={stored_hash}"
        )
    )

    persisted = (
        _persist_publish_approval_state()
    )

    return {
        "ok": True,
        "qa_status": status,
        "content_id": str(content_id),
        "content_version": int(version),
        "qa_approved_hash": (
            stored_hash
            if status == "PASS"
            else ""
        ),
        "persisted": persisted
    }


def set_ceo_approval(approved, note=""):
    approved = bool(approved)

    if (
        approved
        and PUBLISH_APPROVAL_STATE.get(
            "qa_status"
        ) != "PASS"
    ):
        shared_memory.add_approval_event(
            event_type="CEO_APPROVAL",
            actor="CEO",
            status="REJECTED",
            reason=(
                "QA PASS required "
                "before CEO approval"
            ),
            note=note
        )

        return {
            "ok": False,
            "error": (
                "CEO approval requires QA PASS"
            )
        }

    PUBLISH_APPROVAL_STATE[
        "ceo_approved"
    ] = approved

    PUBLISH_APPROVAL_STATE[
        "ceo_approval_note"
    ] = str(note)

    shared_memory.add_approval_event(
        event_type="CEO_APPROVAL",
        actor="CEO",
        status=(
            "APPROVED"
            if approved
            else "REVOKED"
        ),
        note=note
    )

    persisted = (
        _persist_publish_approval_state()
    )

    return {
        "ok": True,
        "ceo_approved": approved,
        "persisted": persisted
    }



def get_approval_history():
    return shared_memory.get_approval_history()


def set_ceo_content_approval(
    content_id,
    version,
    approved=True,
    note="",
    actor="CEO"
):
    """
    QA가 승인한 정확한 Content Object Hash에만
    CEO 승인을 부여한다.
    """

    actor_check = validate_approval_actor(
        actor,
        "CEO"
    )

    if not actor_check["ok"]:
        shared_memory.add_approval_event(
            event_type="CEO_CONTENT_APPROVAL",
            actor=str(actor),
            status="BLOCKED_UNAUTHORIZED_ACTOR",
            reason=actor_check["error"]
        )

        return actor_check

    approved = bool(approved)

    content = memory_store.get_content_object(
        content_id,
        version
    )

    if not content:
        return {
            "ok": False,
            "error": "Content Object not found"
        }

    # -------------------------------------------------
    # CEO 승인 취소
    # -------------------------------------------------
    if not approved:

        PUBLISH_APPROVAL_STATE["ceo_approved"] = False
        PUBLISH_APPROVAL_STATE["ceo_approval_note"] = str(note)
        PUBLISH_APPROVAL_STATE["ceo_approved_content_id"] = ""
        PUBLISH_APPROVAL_STATE["ceo_approved_version"] = None
        PUBLISH_APPROVAL_STATE["ceo_approved_hash"] = ""
        PUBLISH_APPROVAL_STATE["ceo_approved_binding_hash"] = ""
        PUBLISH_APPROVAL_STATE["ceo_approved_binding_count"] = 0
        PUBLISH_APPROVAL_STATE["approval_workflow_state"] = (
            "CEO_REJECTED"
        )

        memory_store.update_content_status(
            content_id,
            version,
            "CEO_REVOKED"
        )

        shared_memory.add_approval_event(
            event_type="CEO_CONTENT_APPROVAL",
            actor=str(actor),
            status="REVOKED",
            note=(
                f"content_id={content_id}; "
                f"version={version}; "
                f"{note}"
            )
        )

        persisted = _persist_publish_approval_state()

        return {
            "ok": True,
            "ceo_approved": False,
            "persisted": persisted
        }

    # -------------------------------------------------
    # QA PASS 필수
    # -------------------------------------------------
    if PUBLISH_APPROVAL_STATE.get("qa_status") != "PASS":
        return {
            "ok": False,
            "error": "CEO approval requires QA PASS"
        }

    qa_content_id = str(
        PUBLISH_APPROVAL_STATE.get(
            "qa_approved_content_id",
            ""
        )
    )

    qa_version = PUBLISH_APPROVAL_STATE.get(
        "qa_approved_version"
    )

    qa_hash = str(
        PUBLISH_APPROVAL_STATE.get(
            "qa_approved_hash",
            ""
        )
    )

    qa_binding_hash = str(
        PUBLISH_APPROVAL_STATE.get(
            "qa_approved_binding_hash",
            ""
        )
    )

    qa_binding_count = int(
        PUBLISH_APPROVAL_STATE.get(
            "qa_approved_binding_count",
            0
        ) or 0
    )

    # -------------------------------------------------
    # QA 승인 Content ID / Version 동일성 확인
    # -------------------------------------------------
    if (
        qa_content_id != str(content_id)
        or qa_version != int(version)
        or not qa_hash
    ):
        _clear_ceo_approval_snapshot()

        shared_memory.add_approval_event(
            event_type="CEO_CONTENT_APPROVAL",
            actor=str(actor),
            status="BLOCKED_QA_BINDING_MISMATCH",
            reason=(
                "CEO requested Content Object does not "
                "match QA approved content_id/version"
            ),
            note=(
                f"requested={content_id}/v{version}; "
                f"qa={qa_content_id}/v{qa_version}"
            )
        )

        _persist_publish_approval_state()

        return {
            "ok": False,
            "error": "CEO_QA_BINDING_MISMATCH"
        }

    stored_hash = str(
        content.get("content_hash", "")
    )

    recomputed_hash = calculate_content_hash(
        content.get("content_body", "")
    )

    # -------------------------------------------------
    # DB Content 자체 무결성 확인
    # -------------------------------------------------
    if stored_hash != recomputed_hash:

        _clear_ceo_approval_snapshot()

        memory_store.update_content_status(
            content_id,
            version,
            "CEO_BLOCKED_HASH_MISMATCH"
        )

        shared_memory.add_approval_event(
            event_type="CEO_CONTENT_APPROVAL",
            actor=str(actor),
            status="BLOCKED_HASH_MISMATCH",
            reason=(
                "Current content body does not match "
                "stored SHA-256 hash"
            ),
            note=(
                f"content_id={content_id}; "
                f"version={version}"
            )
        )

        _persist_publish_approval_state()

        return {
            "ok": False,
            "error": "CONTENT_HASH_MISMATCH_AFTER_QA"
        }

    # -------------------------------------------------
    # QA Hash == 현재 Content Hash 확인
    # -------------------------------------------------
    if qa_hash != stored_hash:

        _clear_ceo_approval_snapshot()

        shared_memory.add_approval_event(
            event_type="CEO_CONTENT_APPROVAL",
            actor=str(actor),
            status="BLOCKED_QA_HASH_MISMATCH",
            reason=(
                "QA approved hash differs from "
                "current Content Object hash"
            ),
            note=(
                f"content_id={content_id}; "
                f"version={version}"
            )
        )

        _persist_publish_approval_state()

        return {
            "ok": False,
            "error": "QA_CONTENT_HASH_MISMATCH"
        }

    # -------------------------------------------------
    # QA Fact Binding Snapshot == 현재 Binding 확인
    # -------------------------------------------------

    current_binding_snapshot = (
        calculate_content_fact_binding_hash(
            content_id,
            version
        )
    )

    current_binding_hash = str(
        current_binding_snapshot[
            "binding_hash"
        ]
    )

    current_binding_count = int(
        current_binding_snapshot[
            "binding_count"
        ]
    )

    if (
        not qa_binding_hash
        or qa_binding_hash
        != current_binding_hash
        or qa_binding_count
        != current_binding_count
    ):
        _clear_ceo_approval_snapshot()
        PUBLISH_APPROVAL_STATE["ceo_approved_binding_hash"] = ""
        PUBLISH_APPROVAL_STATE["ceo_approved_binding_count"] = 0

        shared_memory.add_approval_event(
            event_type="CEO_CONTENT_APPROVAL",
            actor=str(actor),
            status="BLOCKED_FACT_BINDING_MISMATCH",
            reason=(
                "Current Fact Binding Snapshot differs "
                "from QA approved snapshot"
            ),
            note=(
                f"content_id={content_id}; "
                f"version={version}; "
                f"qa_binding_count={qa_binding_count}; "
                f"current_binding_count="
                f"{current_binding_count}"
            )
        )

        _persist_publish_approval_state()

        return {
            "ok": False,
            "error":
                "QA_FACT_BINDING_MISMATCH"
        }

    # -------------------------------------------------
    # CEO 승인 성공
    # -------------------------------------------------
    PUBLISH_APPROVAL_STATE["ceo_approved"] = True
    PUBLISH_APPROVAL_STATE["ceo_approval_note"] = str(note)

    PUBLISH_APPROVAL_STATE[
        "ceo_approved_content_id"
    ] = str(content_id)

    PUBLISH_APPROVAL_STATE[
        "ceo_approved_version"
    ] = int(version)

    PUBLISH_APPROVAL_STATE[
        "ceo_approved_hash"
    ] = stored_hash

    PUBLISH_APPROVAL_STATE[
        "ceo_approved_binding_hash"
    ] = current_binding_hash

    PUBLISH_APPROVAL_STATE[
        "ceo_approved_binding_count"
    ] = current_binding_count

    PUBLISH_APPROVAL_STATE[
        "approval_workflow_state"
    ] = "CEO_APPROVED"

    memory_store.update_content_status(
        content_id,
        version,
        "CEO_APPROVED"
    )

    shared_memory.add_approval_event(
        event_type="CEO_CONTENT_APPROVAL",
        actor=str(actor),
        status="APPROVED",
        note=(
            f"content_id={content_id}; "
            f"version={version}; "
            f"hash={stored_hash}; "
            f"{note}"
        )
    )

    persisted = _persist_publish_approval_state()

    return {
        "ok": True,
        "ceo_approved": True,
        "content_id": str(content_id),
        "content_version": int(version),
        "ceo_approved_hash": stored_hash,
        "persisted": persisted
    }


# =========================================================
# Project / Session Memory Scope
# =========================================================

DEFAULT_PROJECT_ID = "MRHOMES_MARKETING"


MEMORY_SCOPE_STATE = {
    "project_id": DEFAULT_PROJECT_ID,
    "session_id": ""
}


def _persist_memory_scope_state():
    try:
        memory_store.set_state(
            "memory_scope_state",
            dict(MEMORY_SCOPE_STATE)
        )
        return True

    except Exception as e:
        print(
            "[MEMORY_SCOPE_PERSIST_ERROR] "
            + str(e)
        )
        return False


def _load_memory_scope_state():
    try:
        saved = memory_store.get_state(
            "memory_scope_state",
            default=None
        )

        if not isinstance(saved, dict):
            print(
                "[MEMORY_SCOPE_RESTORE_OK] "
                "using defaults"
            )
            return

        project_id = str(
            saved.get(
                "project_id",
                DEFAULT_PROJECT_ID
            )
        ).strip()

        session_id = str(
            saved.get(
                "session_id",
                ""
            )
        ).strip()

        if not project_id:
            project_id = DEFAULT_PROJECT_ID

        MEMORY_SCOPE_STATE[
            "project_id"
        ] = project_id

        MEMORY_SCOPE_STATE[
            "session_id"
        ] = session_id

        print(
            "[MEMORY_SCOPE_RESTORE_OK] "
            f"project_id={project_id}, "
            f"session_id={session_id}"
        )

    except Exception as e:
        print(
            "[MEMORY_SCOPE_RESTORE_ERROR] "
            + str(e)
        )




def set_memory_scope(
    project_id=None,
    session_id=None
):
    """
    현재 Agent 실행에 사용할 Project / Session Scope를 설정한다.
    """

    if project_id is not None:
        project_id = str(project_id).strip()

        if not project_id:
            raise ValueError(
                "project_id cannot be empty"
            )

        MEMORY_SCOPE_STATE[
            "project_id"
        ] = project_id

    if session_id is not None:
        session_id = str(session_id).strip()

        if not session_id:
            raise ValueError(
                "session_id cannot be empty"
            )

        MEMORY_SCOPE_STATE[
            "session_id"
        ] = session_id

    _persist_memory_scope_state()

    return dict(MEMORY_SCOPE_STATE)


def get_memory_scope():
    return dict(MEMORY_SCOPE_STATE)


def clear_session_scope():
    """
    Project는 유지하고 현재 Session만 종료한다.
    """
    MEMORY_SCOPE_STATE[
        "session_id"
    ] = ""

    _persist_memory_scope_state()

    return dict(MEMORY_SCOPE_STATE)


_load_memory_scope_state()


PUBLISHER_CONTENT_REQUEST = {
    "content_id": "",
    "content_version": None,
    "requested_hash": ""
}



PROJECT_MEMORY_SESSION_ID = "PROJECT_MEMORY"


# =========================================================
# Memory Retrieval Policy
# =========================================================

DEFAULT_MEMORY_RETRIEVAL_POLICY = {
    "project_memory_limit": 10,
    "session_memory_limit": 20,
    "max_context_logs": 30,
    "max_context_chars": 12000,

    "project_min_slots": 2,
    "session_min_slots": 2,

    "include_summary": True,
    "include_facts": True,
    "include_decisions": True,
    "include_handoff": True,

    "include_raw_response": False,

    "fact_priority": 100,
    "decision_priority": 80,
    "handoff_priority": 60,
    "summary_priority": 40,
    "raw_response_priority": 10,

    "recency_max_bonus": 30,
    "same_agent_bonus": 25,
    "preferred_agent_bonus": 15
}


MEMORY_RETRIEVAL_POLICY = dict(
    DEFAULT_MEMORY_RETRIEVAL_POLICY
)


def calculate_retrieval_score(
    log,
    policy=None,
    current_agent_id=None,
    preferred_agent_ids=None,
    newest_db_id=None
):
    """
    최종 Retrieval Score 계산.

    score =
        content priority
        + recency bonus
        + agent relevance bonus
    """

    if policy is None:
        policy = get_memory_retrieval_policy()

    score = calculate_memory_priority(
        log,
        policy
    )

    # =================================================
    # Recency
    # =================================================

    recency_max_bonus = int(
        policy.get(
            "recency_max_bonus",
            30
        )
    )

    log_db_id = int(
        log.get(
            "db_id",
            0
        ) or 0
    )

    if (
        newest_db_id is not None
        and newest_db_id > 0
        and log_db_id > 0
    ):
        distance = max(
            0,
            int(newest_db_id)
            - log_db_id
        )

        recency_bonus = max(
            0,
            recency_max_bonus
            - distance
        )

        score += recency_bonus

    # =================================================
    # Agent Relevance
    # =================================================

    log_agent_id = str(
        log.get(
            "agent_id",
            ""
        )
    )

    if (
        current_agent_id is not None
        and log_agent_id
        == str(current_agent_id)
    ):
        score += int(
            policy.get(
                "same_agent_bonus",
                25
            )
        )

    preferred_agent_ids = (
        preferred_agent_ids or []
    )

    normalized_preferred = {
        str(value)
        for value in preferred_agent_ids
    }

    if (
        log_agent_id
        in normalized_preferred
    ):
        score += int(
            policy.get(
                "preferred_agent_bonus",
                15
            )
        )

    return score


def merge_project_session_logs(
    project_logs,
    session_logs,
    policy=None,
    current_agent_id=None,
    preferred_agent_ids=None
):
    """
    Project / Session Memory를 최소 슬롯 보장 후
    Priority 기반으로 병합한다.
    """

    if policy is None:
        policy = get_memory_retrieval_policy()

    max_logs = int(
        policy.get(
            "max_context_logs",
            30
        )
    )

    project_min = int(
        policy.get(
            "project_min_slots",
            2
        )
    )

    session_min = int(
        policy.get(
            "session_min_slots",
            2
        )
    )

    # 0이면 Context 자체를 비운다.
    if max_logs == 0:
        return []

    # =================================================
    # Retrieval Score 계산
    # =================================================

    all_logs = (
        project_logs
        + session_logs
    )

    newest_db_id = max(
        [
            int(
                log.get(
                    "db_id",
                    0
                ) or 0
            )
            for log in all_logs
        ],
        default=0
    )

    for log in project_logs:
        log["retrieval_score"] = (
            calculate_retrieval_score(
                log,
                policy,
                current_agent_id=current_agent_id,
                preferred_agent_ids=preferred_agent_ids,
                newest_db_id=newest_db_id
            )
        )

    for log in session_logs:
        log["retrieval_score"] = (
            calculate_retrieval_score(
                log,
                policy,
                current_agent_id=current_agent_id,
                preferred_agent_ids=preferred_agent_ids,
                newest_db_id=newest_db_id
            )
        )

    project_sorted = sorted(
        project_logs,
        key=lambda item: (
            item.get(
                "retrieval_score",
                0
            ),
            item.get(
                "db_id",
                0
            )
        ),
        reverse=True
    )

    session_sorted = sorted(
        session_logs,
        key=lambda item: (
            item.get(
                "retrieval_score",
                0
            ),
            item.get(
                "db_id",
                0
            )
        ),
        reverse=True
    )

    selected = []

    # 최소 슬롯 보장
    project_reserved = project_sorted[
        :min(
            project_min,
            len(project_sorted)
        )
    ]

    session_reserved = session_sorted[
        :min(
            session_min,
            len(session_sorted)
        )
    ]

    # max_logs보다 최소 슬롯 합이 큰 경우도 안전 처리
    reserved_candidates = (
        project_reserved
        + session_reserved
    )

    reserved_candidates.sort(
        key=lambda item: (
            item.get(
                "retrieval_score",
                0
            ),
            item.get(
                "db_id",
                0
            )
        ),
        reverse=True
    )

    if len(reserved_candidates) >= max_logs:
        return reserved_candidates[
            :max_logs
        ]

    selected.extend(
        reserved_candidates
    )

    selected_ids = {
        item.get("db_id")
        for item in selected
    }

    remaining = [
        item
        for item in (
            project_sorted
            + session_sorted
        )
        if item.get("db_id")
        not in selected_ids
    ]

    remaining.sort(
        key=lambda item: (
            item.get(
                "retrieval_score",
                0
            ),
            item.get(
                "db_id",
                0
            )
        ),
        reverse=True
    )

    remaining_slots = (
        max_logs
        - len(selected)
    )

    selected.extend(
        remaining[
            :remaining_slots
        ]
    )

    selected.sort(
        key=lambda item: (
            item.get(
                "retrieval_score",
                0
            ),
            item.get(
                "db_id",
                0
            )
        ),
        reverse=True
    )

    return selected


def calculate_memory_priority(
    log,
    policy=None
):
    """
    Memory Log 안의 정보 유형에 따라
    retrieval priority score를 계산한다.
    """

    if policy is None:
        policy = get_memory_retrieval_policy()

    score = 0

    facts = log.get("facts", []) or []
    decisions = log.get("decisions", []) or []

    handoff = str(
        log.get("handoff", "") or ""
    ).strip()

    summary = str(
        log.get("summary", "") or ""
    ).strip()

    raw_response = str(
        log.get("raw_response", "") or ""
    ).strip()

    if facts:
        score += int(
            policy.get(
                "fact_priority",
                100
            )
        )

    if decisions:
        score += int(
            policy.get(
                "decision_priority",
                80
            )
        )

    if handoff:
        score += int(
            policy.get(
                "handoff_priority",
                60
            )
        )

    if summary:
        score += int(
            policy.get(
                "summary_priority",
                40
            )
        )

    if (
        policy.get(
            "include_raw_response",
            False
        )
        and raw_response
    ):
        score += int(
            policy.get(
                "raw_response_priority",
                10
            )
        )

    return score


def get_memory_retrieval_policy():
    return dict(
        MEMORY_RETRIEVAL_POLICY
    )


def set_memory_retrieval_policy(**updates):
    """
    Memory Retrieval 정책을 안전하게 변경한다.
    """

    allowed_keys = set(
        DEFAULT_MEMORY_RETRIEVAL_POLICY.keys()
    )

    for key, value in updates.items():

        if key not in allowed_keys:
            raise ValueError(
                f"Unknown retrieval policy key: {key}"
            )

        if key in {
            "project_memory_limit",
            "session_memory_limit",
            "max_context_logs",
            "max_context_chars",
            "project_min_slots",
            "session_min_slots",
            "recency_max_bonus",
            "same_agent_bonus",
            "preferred_agent_bonus"
        }:
            value = int(value)

            if value < 0:
                raise ValueError(
                    f"{key} must be >= 0"
                )

        elif key.startswith("include_"):
            value = bool(value)

        MEMORY_RETRIEVAL_POLICY[
            key
        ] = value

    return get_memory_retrieval_policy()


def reset_memory_retrieval_policy():

    MEMORY_RETRIEVAL_POLICY.clear()

    MEMORY_RETRIEVAL_POLICY.update(
        DEFAULT_MEMORY_RETRIEVAL_POLICY
    )

    return get_memory_retrieval_policy()




def add_project_memory(
    agent_id,
    agent_name,
    ceo_instruction,
    response_text,
    summary=None,
    facts=None,
    decisions=None,
    handoff_text=None
):
    """
    현재 Project의 공통 장기 Memory를 저장한다.

    현재 Session과 무관하게
    PROJECT_MEMORY scope에 기록된다.
    """

    original_scope = get_memory_scope()

    try:
        set_memory_scope(
            project_id=original_scope.get(
                "project_id",
                DEFAULT_PROJECT_ID
            ),
            session_id=PROJECT_MEMORY_SESSION_ID
        )

        return shared_memory.add_log(
            agent_id=agent_id,
            agent_name=agent_name,
            ceo_instruction=ceo_instruction,
            response_text=response_text,
            summary=summary,
            facts=facts,
            decisions=decisions,
            handoff_text=handoff_text
        )

    finally:
        MEMORY_SCOPE_STATE[
            "project_id"
        ] = original_scope.get(
            "project_id",
            DEFAULT_PROJECT_ID
        )

        MEMORY_SCOPE_STATE[
            "session_id"
        ] = original_scope.get(
            "session_id",
            ""
        )



def set_publisher_content_request(
    content_id,
    version,
    requested_hash
):
    """
    Agent 10이 실제로 게시하려는 Content Object를
    명시적으로 지정한다.

    이 상태는 승인 상태가 아니라 일회성 실행 요청이다.
    """

    normalized_content_id = str(
        content_id
    )
    normalized_version = int(
        version
    )
    normalized_hash = str(
        requested_hash or ""
    )

    current = dict(
        PUBLISHER_CONTENT_REQUEST
    )

    if (
        current.get("content_id")
        == normalized_content_id
        and current.get("content_version")
        == normalized_version
        and current.get("requested_hash")
        == normalized_hash
    ):
        result = dict(current)
        result["idempotent"] = True
        return result

    PUBLISHER_CONTENT_REQUEST[
        "content_id"
    ] = normalized_content_id

    PUBLISHER_CONTENT_REQUEST[
        "content_version"
    ] = normalized_version

    PUBLISHER_CONTENT_REQUEST[
        "requested_hash"
    ] = normalized_hash

    result = dict(
        PUBLISHER_CONTENT_REQUEST
    )
    result["idempotent"] = False
    return result


def get_publisher_content_request():
    return dict(PUBLISHER_CONTENT_REQUEST)


def clear_publisher_content_request():
    PUBLISHER_CONTENT_REQUEST[
        "content_id"
    ] = ""

    PUBLISHER_CONTENT_REQUEST[
        "content_version"
    ] = None

    PUBLISHER_CONTENT_REQUEST[
        "requested_hash"
    ] = ""


def fail_publisher_request(
    error_code,
    reason="",
    content_id="",
    version=None
):
    """
    Publisher gate 실패를 기록하고
    일회성 publish request를 반드시 폐기한다.
    """

    shared_memory.add_approval_event(
        event_type="PUBLISH_RECOVERY",
        actor="Agent 10",
        status="REQUEST_CLEARED",
        reason=str(
            error_code
            or "UNKNOWN_PUBLISH_FAILURE"
        ),
        note=(
            f"content_id={content_id}; "
            f"version={version}; "
            f"{reason}"
        )
    )

    clear_publisher_content_request()

    return {
        "ok": False,
        "error": str(
            error_code
            or "UNKNOWN_PUBLISH_FAILURE"
        ),
        "publisher_request_cleared": True
    }


def validate_publisher_content_request(
    content_id,
    version,
    requested_hash
):
    """
    Publisher가 요청한 Content Object가
    QA / CEO가 승인한 정확한 Hash와 동일한지 검증한다.
    """

    content = memory_store.get_content_object(
        content_id,
        version
    )

    if not content:
        return {
            "ok": False,
            "error": "PUBLISH_CONTENT_NOT_FOUND"
        }

    state = PUBLISH_APPROVAL_STATE

    # ---------------------------------------------
    # QA PASS 필수
    # ---------------------------------------------
    if state.get("qa_status") != "PASS":
        return {
            "ok": False,
            "error": "PUBLISH_BLOCKED_QA"
        }

    # ---------------------------------------------
    # CEO 승인 필수
    # ---------------------------------------------
    if not state.get("ceo_approved"):
        return {
            "ok": False,
            "error": "PUBLISH_BLOCKED_CEO"
        }

    stored_hash = str(
        content.get("content_hash", "")
    )

    recomputed_hash = calculate_content_hash(
        content.get("content_body", "")
    )

    qa_hash = str(
        state.get(
            "qa_approved_hash",
            ""
        )
    )

    ceo_hash = str(
        state.get(
            "ceo_approved_hash",
            ""
        )
    )

    requested_hash = str(
        requested_hash or ""
    )

    # ---------------------------------------------
    # Content Object 자체 무결성
    # ---------------------------------------------
    if stored_hash != recomputed_hash:

        shared_memory.add_approval_event(
            event_type="PUBLISH_CONTENT_GATE",
            actor="Agent 10",
            status="BLOCKED_CONTENT_HASH_MISMATCH",
            reason=(
                "Stored content_hash does not match "
                "current content body"
            ),
            note=(
                f"content_id={content_id}; "
                f"version={version}"
            )
        )

        return {
            "ok": False,
            "error": "PUBLISH_CONTENT_HASH_MISMATCH"
        }

    # ---------------------------------------------
    # Content ID / Version binding
    # ---------------------------------------------
    if (
        str(
            state.get(
                "qa_approved_content_id",
                ""
            )
        ) != str(content_id)
        or
        state.get(
            "qa_approved_version"
        ) != int(version)
    ):
        return {
            "ok": False,
            "error": "PUBLISH_QA_BINDING_MISMATCH"
        }

    if (
        str(
            state.get(
                "ceo_approved_content_id",
                ""
            )
        ) != str(content_id)
        or
        state.get(
            "ceo_approved_version"
        ) != int(version)
    ):
        return {
            "ok": False,
            "error": "PUBLISH_CEO_BINDING_MISMATCH"
        }

    # ---------------------------------------------
    # 4-way Hash equality
    # ---------------------------------------------
    if not (
        stored_hash
        and qa_hash
        and ceo_hash
        and requested_hash
        and
        stored_hash
        == qa_hash
        == ceo_hash
        == requested_hash
    ):

        shared_memory.add_approval_event(
            event_type="PUBLISH_CONTENT_GATE",
            actor="Agent 10",
            status="BLOCKED_HASH_CHAIN_MISMATCH",
            reason=(
                "Content / QA / CEO / Publisher "
                "hash chain mismatch"
            ),
            note=(
                f"content_id={content_id}; "
                f"version={version}"
            )
        )

        return {
            "ok": False,
            "error": "PUBLISH_HASH_CHAIN_MISMATCH"
        }

    # ---------------------------------------------
    # Fact Binding Hard Gate
    # ---------------------------------------------

    qa_binding_hash = str(
        state.get(
            "qa_approved_binding_hash",
            ""
        )
    )

    qa_binding_count = int(
        state.get(
            "qa_approved_binding_count",
            0
        ) or 0
    )

    ceo_binding_hash = str(
        state.get(
            "ceo_approved_binding_hash",
            ""
        )
    )

    ceo_binding_count = int(
        state.get(
            "ceo_approved_binding_count",
            0
        ) or 0
    )

    current_binding_snapshot = (
        calculate_content_fact_binding_hash(
            content_id,
            version
        )
    )

    current_binding_hash = str(
        current_binding_snapshot[
            "binding_hash"
        ]
    )

    current_binding_count = int(
        current_binding_snapshot[
            "binding_count"
        ]
    )

    if not (
        qa_binding_hash
        and ceo_binding_hash
        and
        current_binding_hash
        == qa_binding_hash
        == ceo_binding_hash
        and
        current_binding_count
        == qa_binding_count
        == ceo_binding_count
    ):

        shared_memory.add_approval_event(
            event_type="PUBLISH_CONTENT_GATE",
            actor="Agent 10",
            status=(
                "BLOCKED_FACT_BINDING_CHAIN_MISMATCH"
            ),
            reason=(
                "Current / QA / CEO Fact Binding "
                "snapshot chain mismatch"
            ),
            note=(
                f"content_id={content_id}; "
                f"version={version}; "
                f"current_count="
                f"{current_binding_count}; "
                f"qa_count={qa_binding_count}; "
                f"ceo_count={ceo_binding_count}"
            )
        )

        return {
            "ok": False,
            "error":
                "PUBLISH_FACT_BINDING_CHAIN_MISMATCH"
        }

    shared_memory.add_approval_event(
        event_type="PUBLISH_CONTENT_GATE",
        actor="Agent 10",
        status="ALLOWED",
        note=(
            f"content_id={content_id}; "
            f"version={version}; "
            f"hash={stored_hash}"
        )
    )

    return {
        "ok": True,
        "content_id": str(content_id),
        "content_version": int(version),
        "publisher_requested_hash": requested_hash,
        "content_hash": stored_hash
    }


def get_publish_approval_state():
    return dict(PUBLISH_APPROVAL_STATE)


def reset_publish_approval_state():
    PUBLISH_APPROVAL_STATE.clear()

    PUBLISH_APPROVAL_STATE.update(
        DEFAULT_PUBLISH_APPROVAL_STATE
    )

    persisted = (
        _persist_publish_approval_state()
    )

    return {
        "ok": True,
        "reset": True,
        "persisted": persisted
    }





def classify_persistence_exception(
    exc,
    context=None
):
    """
    SQLite / Persistence Exception을
    Phase 1-J 표준 Failure Object로 변환한다.
    """

    message = str(exc or "")
    lower = message.lower()

    merged_context = dict(
        context
        if isinstance(context, dict)
        else {}
    )

    merged_context[
        "exception_type"
    ] = type(exc).__name__

    # -----------------------------------------
    # Stale Version
    # -----------------------------------------

    if (
        isinstance(exc, ValueError)
        and (
            "STALE_FACT_BASE_VERSION" in message
            or "STALE_CONTENT_BASE_VERSION" in message
        )
    ):
        return create_failure_result(
            code="STALE_VERSION_CONFLICT",
            category="STALE_VERSION",
            message=message,
            recoverable=True,
            retryable=False,
            severity="MEDIUM",
            context=merged_context
        )

    # -----------------------------------------
    # Application Validation
    # -----------------------------------------

    if isinstance(exc, ValueError):
        return create_failure_result(
            code="PERSISTENCE_VALIDATION_ERROR",
            category="VALIDATION_FAILURE",
            message=message,
            recoverable=True,
            retryable=False,
            severity="MEDIUM",
            context=merged_context
        )

    # -----------------------------------------
    # SQLite Integrity
    # -----------------------------------------

    if isinstance(
        exc,
        sqlite3.IntegrityError
    ):
        return create_failure_result(
            code="SQLITE_INTEGRITY_ERROR",
            category="DATABASE_FAILURE",
            message=message,
            recoverable=False,
            retryable=False,
            severity="HIGH",
            context=merged_context
        )

    # -----------------------------------------
    # SQLite Busy / Locked
    # -----------------------------------------

    if (
        isinstance(
            exc,
            sqlite3.OperationalError
        )
        and (
            "database is locked" in lower
            or "database is busy" in lower
            or "locked" in lower
            or "busy" in lower
        )
    ):
        return create_failure_result(
            code="SQLITE_BUSY",
            category="DATABASE_FAILURE",
            message=message,
            recoverable=True,
            retryable=True,
            severity="MEDIUM",
            context=merged_context
        )

    # -----------------------------------------
    # Non-retryable Operational Errors
    # -----------------------------------------

    if isinstance(
        exc,
        sqlite3.OperationalError
    ):
        return create_failure_result(
            code="SQLITE_OPERATIONAL_ERROR",
            category="DATABASE_FAILURE",
            message=message,
            recoverable=False,
            retryable=False,
            severity="HIGH",
            context=merged_context
        )

    # -----------------------------------------
    # SQLite Programming / Data Errors
    # -----------------------------------------

    if isinstance(
        exc,
        (
            sqlite3.ProgrammingError,
            sqlite3.DataError
        )
    ):
        return create_failure_result(
            code="SQLITE_DATA_ERROR",
            category="DATABASE_FAILURE",
            message=message,
            recoverable=False,
            retryable=False,
            severity="HIGH",
            context=merged_context
        )

    if isinstance(exc, sqlite3.Error):
        return create_failure_result(
            code="SQLITE_ERROR",
            category="DATABASE_FAILURE",
            message=message,
            recoverable=False,
            retryable=False,
            severity="HIGH",
            context=merged_context
        )

    # Persistence scope에서 발생한 미분류 오류
    return create_failure_result(
        code="PERSISTENCE_UNKNOWN_ERROR",
        category="DATABASE_FAILURE",
        message=message,
        recoverable=False,
        retryable=False,
        severity="HIGH",
        context=merged_context
    )



def execute_persistence_operation(
    operation,
    operation_name="PERSISTENCE_WRITE",
    context=None
):
    """
    Persistence operation 공통 실행기.

    SQLITE_BUSY / LOCKED만 제한적으로 retry한다.
    """

    attempt = 1

    while True:
        try:
            value = operation()

            return {
                "ok": True,
                "value": value,
                "attempts": attempt
            }

        except Exception as exc:

            merged_context = dict(
                context
                if isinstance(context, dict)
                else {}
            )

            merged_context[
                "operation"
            ] = str(operation_name)

            merged_context[
                "attempt"
            ] = attempt

            failure = classify_persistence_exception(
                exc,
                context=merged_context
            )

            retry = should_retry_failure(
                failure,
                attempt
            )

            error = failure["error"]

            if retry:
                print(
                    "[PERSISTENCE_RETRY] "
                    f"operation={operation_name} "
                    f"attempt={attempt} "
                    f"code={error['code']}"
                )

                time.sleep(
                    0.15 * attempt
                )

                attempt += 1
                continue

            print(
                "[PERSISTENCE_FAILURE] "
                f"operation={operation_name} "
                f"attempts={attempt} "
                f"code={error['code']} "
                f"retryable={error['retryable']}"
            )

            set_operational_mode(
                "DEGRADED_PERSISTENCE",
                reason=error["code"],
                source=str(operation_name)
            )

            return {
                "ok": False,
                "failure": failure,
                "attempts": attempt
            }


def classify_gemini_provider_exception(
    exc
):
    """
    Gemini Provider Exception을
    Phase 1-J Failure Object로 변환한다.
    """

    message = str(exc or "")
    lower = message.lower()

    status_code = getattr(
        exc,
        "status_code",
        None
    )

    if status_code is None:
        response = getattr(
            exc,
            "response",
            None
        )

        status_code = getattr(
            response,
            "status_code",
            None
        )

    context = {
        "provider": "GEMINI",
        "exception_type": type(exc).__name__
    }

    if status_code is not None:
        context["status_code"] = status_code

    # -----------------------------------------
    # Authentication / Permission
    # -----------------------------------------

    if (
        status_code in {401, 403}
        or "api key" in lower
        or "unauthenticated" in lower
        or "permission denied" in lower
    ):
        return create_failure_result(
            code="GEMINI_AUTH_ERROR",
            category="PROVIDER_FAILURE",
            message=message,
            recoverable=False,
            retryable=False,
            severity="HIGH",
            context=context
        )

    # -----------------------------------------
    # Model Not Found
    # -----------------------------------------

    if (
        status_code == 404
        or "model not found" in lower
        or (
            "model" in lower
            and "not found" in lower
        )
    ):
        return create_failure_result(
            code="GEMINI_MODEL_NOT_FOUND",
            category="PROVIDER_FAILURE",
            message=message,
            recoverable=False,
            retryable=False,
            severity="HIGH",
            context=context
        )

    # -----------------------------------------
    # Invalid Request
    # -----------------------------------------

    if (
        status_code == 400
        or "invalid argument" in lower
        or "bad request" in lower
    ):
        return create_failure_result(
            code="GEMINI_INVALID_REQUEST",
            category="PROVIDER_FAILURE",
            message=message,
            recoverable=False,
            retryable=False,
            severity="MEDIUM",
            context=context
        )

    # -----------------------------------------
    # Rate Limit
    # -----------------------------------------

    if (
        status_code == 429
        or "rate limit" in lower
        or "resource exhausted" in lower
        or "too many requests" in lower
    ):
        return create_failure_result(
            code="GEMINI_RATE_LIMITED",
            category="PROVIDER_FAILURE",
            message=message,
            recoverable=True,
            retryable=True,
            severity="MEDIUM",
            context=context
        )

    # -----------------------------------------
    # Timeout
    # -----------------------------------------

    if (
        status_code == 408
        or "timeout" in lower
        or "timed out" in lower
        or "deadline exceeded" in lower
    ):
        return create_failure_result(
            code="GEMINI_TIMEOUT",
            category="PROVIDER_FAILURE",
            message=message,
            recoverable=True,
            retryable=True,
            severity="MEDIUM",
            context=context
        )

    # -----------------------------------------
    # Service Unavailable / Server Error
    # -----------------------------------------

    if (
        status_code in {
            500,
            502,
            503,
            504
        }
        or "service unavailable" in lower
        or "internal server error" in lower
        or "bad gateway" in lower
    ):
        return create_failure_result(
            code="GEMINI_SERVICE_UNAVAILABLE",
            category="PROVIDER_FAILURE",
            message=message,
            recoverable=True,
            retryable=True,
            severity="HIGH",
            context=context
        )

    # -----------------------------------------
    # Network
    # -----------------------------------------

    if (
        "connection" in lower
        or "network" in lower
        or "connection reset" in lower
    ):
        return create_failure_result(
            code="GEMINI_NETWORK_ERROR",
            category="PROVIDER_FAILURE",
            message=message,
            recoverable=True,
            retryable=True,
            severity="MEDIUM",
            context=context
        )

    # -----------------------------------------
    # Unknown Provider Error
    # 안전 우선: 자동 retry 금지
    # -----------------------------------------

    return create_failure_result(
        code="GEMINI_PROVIDER_ERROR",
        category="PROVIDER_FAILURE",
        message=message,
        recoverable=False,
        retryable=False,
        severity="HIGH",
        context=context
    )


# Wait before retry #2 and #3 of a retryable provider failure (max 3 attempts in total).
PROVIDER_RETRY_BACKOFF_SECONDS = (2.0, 5.0)

# Provider call policy: at most 3 generation attempts per call; the 3rd may use the
# configured fallback model (GEMINI_FALLBACK_MODEL) after 2 primary availability failures.
PROVIDER_PRIMARY_ATTEMPTS_BEFORE_FALLBACK = 2
MAX_AVAILABILITY_ATTEMPTS = 3          # primary, primary, fallback (or primary)
OPENAI_ATTEMPT_TIMEOUT_SECONDS = 90.0  # per OpenAI attempt; Gemini keeps its SDK default

_PROVENANCE = threading.local()


class _ProviderResponse:
    """Compatibility view of ProviderResult for code written against the Gemini response shape."""

    def __init__(self, result):
        usage = result.usage or {}
        self.text = result.text
        self.provider = result.provider
        self.model = result.model
        self.finish_reason = result.finish_reason
        self.candidates = [SimpleNamespace(finish_reason=result.finish_reason)]
        self.usage_metadata = SimpleNamespace(
            prompt_token_count=usage.get("input"),
            candidates_token_count=usage.get("output"),
            thoughts_token_count=usage.get("reasoning"),
        )
PROVIDER_FALLBACK_ELIGIBLE_CODES = frozenset({
    "GEMINI_SERVICE_UNAVAILABLE",
    "GEMINI_RATE_LIMITED",
})


class GeminiAgentBridge:
    def __init__(self):
        self.model_name = "gemini-3.6-flash"
        self.last_failure_result = None

        self.provider_metrics = {
            "total_calls": 0,
            "successful_calls": 0,
            "failed_calls": 0,
            "retry_count": 0,
            "last_attempts": 0,
            "last_failure_code": "",
            "last_failure_at": None,
            "last_success_at": None
        }

    def _safe_str(self, text):
        if text is None:
            return ""
        if isinstance(text, bytes):
            return text.decode('utf-8', errors='ignore')
        return str(text).encode('utf-8', errors='ignore').decode('utf-8')

    def _fallback_model_for(self, primary_model):
        """
        Legacy Gemini-only secondary model, from configuration only (GEMINI_FALLBACK_MODEL).
        Never guessed or hard-coded: unset/invalid/same-as-primary means "no fallback".
        Ignored when MARKETING_PROVIDER_CHAIN is set (the chain governs).
        """
        import re

        name = str(os.environ.get("GEMINI_FALLBACK_MODEL", "") or "").strip()
        if not name or name == primary_model:
            return None
        if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._\-/]{0,127}", name) is None:
            return None
        return name

    def _resolve_provider_plan(self, model):
        """
        MARKETING_PROVIDER_CHAIN set    -> that chain (malformed => error, caller fails closed)
        MARKETING_PROVIDER_CHAIN absent -> legacy: Gemini primary (+ optional GEMINI_FALLBACK_MODEL)
        """
        raw = os.environ.get("MARKETING_PROVIDER_CHAIN")
        if raw is not None and str(raw).strip():
            try:
                chain = parse_provider_chain(raw)
            except ProviderChainError as exc:
                return {"error": str(exc)}
            return {
                "primary": chain[0],
                "fallback": chain[1] if len(chain) > 1 else None,
                "source": "CHAIN",
            }

        legacy = self._fallback_model_for(model)
        return {
            "primary": ("gemini", model),
            "fallback": ("gemini", legacy) if legacy else None,
            "source": "LEGACY",
        }

    @staticmethod
    def _neutral_request(contents, config):
        """Provider-neutral view of the (Gemini-shaped) call the agents already build."""
        mime = getattr(config, "response_mime_type", None)
        schema = getattr(config, "response_json_schema", None)
        return {
            "system_prompt": getattr(config, "system_instruction", None),
            "user_prompt": contents,
            "temperature": getattr(config, "temperature", None),
            "max_output_tokens": getattr(config, "max_output_tokens", None),
            "response_schema": schema if (mime == "application/json" and schema is not None) else None,
        }

    @staticmethod
    def _failure_from_provider_error(perr):
        if perr.failure is not None:
            return perr.failure

        return create_failure_result(
            code=f"{str(perr.provider).upper()}_{perr.code}",
            category="PROVIDER_FAILURE",
            message=perr.message,
            recoverable=perr.retryable,
            retryable=perr.retryable,
            severity="MEDIUM" if perr.retryable else "HIGH",
            context={
                "provider": str(perr.provider).upper(),
                "status_code": perr.http_status,
                "model": perr.model
            }
        )

    def _record_provenance(self, provider, model, fallback_used, attempts, ok):
        _PROVENANCE.value = {
            "provider": provider,
            "model": model,
            "fallback_used": bool(fallback_used),
            "attempts": attempts,
            "ok": bool(ok)
        }

    def consume_last_provenance(self):
        """Non-secret provider/model identity of the last generation on this thread (read once)."""
        value = getattr(_PROVENANCE, "value", None)
        _PROVENANCE.value = None
        return value

    def _provider_chain_invalid(self, agent_id, reason, started):
        print(
            "[PROVIDER_CHAIN_INVALID] "
            f"agent={agent_id} "
            f"reason={reason} "
            "provider_called=NO"
        )

        failure = create_failure_result(
            code="PROVIDER_CHAIN_INVALID",
            category="PROVIDER_FAILURE",
            message=f"MARKETING_PROVIDER_CHAIN invalid: {reason}",
            recoverable=False,
            retryable=False,
            severity="HIGH",
            context={"reason": reason}
        )

        self.provider_metrics["failed_calls"] += 1
        self.provider_metrics["last_attempts"] = 0
        self.provider_metrics["last_failure_code"] = "PROVIDER_CHAIN_INVALID"
        self.provider_metrics["last_failure_at"] = datetime.now(timezone.utc).isoformat()
        self._record_provenance("", "", False, 0, False)

        return {
            "ok": False,
            "failure": failure,
            "attempts": 0,
            "model": "",
            "provider": "",
            "fallback_used": False,
            "primary_attempts": 0
        }

    def _generate_content_with_provider_retry(
        self,
        client,
        model,
        contents,
        config,
        agent_id=""
    ):
        """
        Provider call executor shared by every agent (CMO brief, Agent 04, Agent 09 ...).

        Policy (max 3 generation attempts per call, i.e. MAX_AVAILABILITY_ATTEMPTS = 3):
          attempt 1  primary (Gemini)
                     -> retryable failure: wait PROVIDER_RETRY_BACKOFF_SECONDS[0]
          attempt 2  primary (Gemini)
                     -> availability failure (503 / capacity 429) AND a fallback target is configured
                        and usable: attempt 3 on the fallback (OpenAI, or the legacy Gemini model)
                     -> otherwise: wait PROVIDER_RETRY_BACKOFF_SECONDS[1], attempt 3 on primary
          attempt 3  final; the failure is returned to the caller

        Non-availability errors (400, 401/403, model not found ...) never wait, retry or fall back.
        Invalid JSON / schema errors are not provider errors and never reach this helper's fallback.
        """

        request = self._neutral_request(contents, config)
        plan = self._resolve_provider_plan(model)
        started = time.time()

        self.provider_metrics[
            "total_calls"
        ] += 1

        if plan.get("error"):
            # Fail closed: a malformed chain must not silently fall back to anything.
            return self._provider_chain_invalid(agent_id, plan["error"], started)

        primary_provider, primary_model = plan["primary"]
        fallback = plan["fallback"]
        skip_reason = "NOT_CONFIGURED"
        adapters = {}

        def adapter_for(name):
            if name not in adapters:
                adapters[name] = (
                    GeminiAdapter(
                        client=client,
                        classify=classify_gemini_provider_exception
                    )
                    if name == "gemini"
                    else OpenAIAdapter()
                )
            return adapters[name]

        if fallback is not None and not adapter_for(fallback[0]).is_configured():
            fallback = None
            skip_reason = "KEY_NOT_CONFIGURED"

        attempt = 1
        pending_fallback = False
        primary_attempts = 0
        fallback_attempted = False
        last_target = (primary_provider, primary_model)

        def result_line(ok):
            provider_now, model_now = last_target
            print(
                "[PROVIDER_RESULT] "
                f"agent={agent_id} "
                f"ok={'YES' if ok else 'NO'} "
                f"provider={provider_now} "
                f"model={model_now} "
                f"final_model={model_now} "
                f"fallback_used={'YES' if fallback_attempted else 'NO'} "
                f"primary_attempts={primary_attempts} "
                f"attempts={attempt} "
                f"latency={time.time() - started:.1f}s"
            )

        while True:
            if pending_fallback:
                provider_now, call_model = fallback
                fallback_attempted = True
                self.provider_metrics[
                    "fallback_calls"
                ] = self.provider_metrics.get(
                    "fallback_calls",
                    0
                ) + 1
            else:
                provider_now, call_model = primary_provider, primary_model
                primary_attempts += 1
                print(
                    "[PROVIDER_PRIMARY] "
                    f"agent={agent_id} "
                    f"provider={provider_now} "
                    f"model={call_model} "
                    f"attempt={attempt}"
                )

            last_target = (provider_now, call_model)

            try:
                try:
                    presult = adapter_for(provider_now).generate(
                        model=call_model,
                        system_prompt=request["system_prompt"],
                        user_prompt=request["user_prompt"],
                        temperature=request["temperature"],
                        max_output_tokens=request["max_output_tokens"],
                        response_schema=request["response_schema"],
                        timeout_s=(None if provider_now == "gemini" else OPENAI_ATTEMPT_TIMEOUT_SECONDS)
                    )
                except ProviderError:
                    raise
                except Exception as unexpected:
                    raise ProviderError(
                        "INVALID",
                        retryable=False,
                        provider=provider_now,
                        model=call_model,
                        message=type(unexpected).__name__
                    ) from None

                self.last_failure_result = None

                self.provider_metrics[
                    "successful_calls"
                ] += 1

                if pending_fallback:
                    self.provider_metrics[
                        "fallback_successes"
                    ] = self.provider_metrics.get(
                        "fallback_successes",
                        0
                    ) + 1

                self.provider_metrics[
                    "retry_count"
                ] += max(
                    attempt - 1,
                    0
                )

                self.provider_metrics[
                    "last_attempts"
                ] = attempt

                self.provider_metrics[
                    "last_failure_code"
                ] = ""

                self.provider_metrics[
                    "last_success_at"
                ] = datetime.now(
                    timezone.utc
                ).isoformat()

                result_line(True)
                self._record_provenance(provider_now, call_model, fallback_attempted, attempt, True)

                return {
                    "ok": True,
                    "response": _ProviderResponse(presult),
                    "attempts": attempt,
                    "model": call_model,
                    "provider": provider_now,
                    "fallback_used": fallback_attempted,
                    "primary_attempts": primary_attempts
                }

            except ProviderError as perr:

                failure = self._failure_from_provider_error(perr)

                failure[
                    "error"
                ][
                    "context"
                ][
                    "attempt"
                ] = attempt

                failure[
                    "error"
                ][
                    "context"
                ][
                    "agent_id"
                ] = str(agent_id)

                failure[
                    "error"
                ][
                    "context"
                ][
                    "model"
                ] = call_model

                self.last_failure_result = failure

                retry = should_retry_failure(
                    failure,
                    attempt
                )

                error = failure["error"]

                if retry:
                    print(
                        "[GEMINI_PROVIDER_RETRY] "
                        f"Agent={agent_id} "
                        f"attempt={attempt} "
                        f"code={error['code']}"
                    )

                    # Availability failures (503 / capacity 429) after two primary attempts:
                    # switch to the configured fallback once instead of a third primary call.
                    if (
                        not pending_fallback
                        and attempt == PROVIDER_PRIMARY_ATTEMPTS_BEFORE_FALLBACK
                        and perr.retryable
                        and perr.availability
                    ):
                        if fallback is not None:
                            print(
                                "[PROVIDER_FALLBACK] "
                                f"agent={agent_id} "
                                f"from_provider={primary_provider} "
                                f"to_provider={fallback[0]} "
                                f"primary_model={primary_model} "
                                f"fallback_model={fallback[1]} "
                                f"reason={error['code']} "
                                f"attempt={attempt + 1}"
                            )
                            pending_fallback = True
                            attempt += 1
                            continue

                        print(
                            "[PROVIDER_FALLBACK_SKIPPED] "
                            f"agent={agent_id} "
                            f"reason={skip_reason} "
                            f"primary_model={primary_model}"
                        )

                    # Retryable provider errors only (e.g. 503): short backoff between
                    # attempts. Non-retryable errors never reach this branch.
                    backoff = PROVIDER_RETRY_BACKOFF_SECONDS[
                        min(
                            attempt - 1,
                            len(PROVIDER_RETRY_BACKOFF_SECONDS) - 1
                        )
                    ]
                    if backoff > 0:
                        print(
                            "[GEMINI_PROVIDER_BACKOFF] "
                            f"Agent={agent_id} "
                            f"after_attempt={attempt} "
                            f"wait={backoff}s"
                        )
                        time.sleep(backoff)

                    attempt += 1
                    continue

                print(
                    "[GEMINI_PROVIDER_FAILURE] "
                    f"Agent={agent_id} "
                    f"attempts={attempt} "
                    f"code={error['code']} "
                    f"retryable={error['retryable']}"
                )

                set_operational_mode(
                    "DEGRADED_PROVIDER",
                    reason=error["code"],
                    source="GEMINI_PROVIDER"
                )

                self.provider_metrics[
                    "failed_calls"
                ] += 1

                self.provider_metrics[
                    "retry_count"
                ] += max(
                    attempt - 1,
                    0
                )

                self.provider_metrics[
                    "last_attempts"
                ] = attempt

                self.provider_metrics[
                    "last_failure_code"
                ] = str(
                    error.get(
                        "code",
                        ""
                    )
                )

                self.provider_metrics[
                    "last_failure_at"
                ] = datetime.now(
                    timezone.utc
                ).isoformat()

                result_line(False)
                self._record_provenance(provider_now, call_model, fallback_attempted, attempt, False)

                return {
                    "ok": False,
                    "failure": failure,
                    "attempts": attempt,
                    "model": call_model,
                    "provider": provider_now,
                    "fallback_used": fallback_attempted,
                    "primary_attempts": primary_attempts
                }


    def get_provider_metrics(self):
        metrics = dict(
            self.provider_metrics
        )

        total = int(
            metrics.get(
                "total_calls",
                0
            )
        )

        success = int(
            metrics.get(
                "successful_calls",
                0
            )
        )

        metrics[
            "success_rate_percent"
        ] = (
            round(
                (
                    success
                    / total
                )
                * 100,
                2
            )
            if total > 0
            else 100.0
        )

        metrics[
            "status"
        ] = (
            "DEGRADED"
            if get_operational_mode()
            == "DEGRADED_PROVIDER"
            else "OK"
        )

        metrics[
            "model"
        ] = self.model_name

        return metrics


    def _format_provider_failure(
        self,
        provider_result
    ):
        failure = provider_result.get(
            "failure",
            {}
        )

        error = failure.get(
            "error",
            {}
        )

        code = error.get(
            "code",
            "GEMINI_PROVIDER_ERROR"
        )

        message = error.get(
            "message",
            ""
        )

        return (
            "[PROVIDER_FAILURE] "
            f"{code}: {message}"
        )


    # Output budget for plain-text long-form generation (no JSON wrapper).
    LONG_FORM_MAX_OUTPUT_TOKENS = 8192

    @staticmethod
    def _salvage_user_response(raw_json):
        """
        Recover the user_response text from a structured reply that was
        truncated mid-string (json.loads fails with "Unterminated string").
        Returns "" when nothing usable can be recovered.
        """
        import re

        text = raw_json or ""
        start = re.search(r'"user_response"\s*:\s*"', text)
        if not start:
            return ""

        body = text[start.end():]
        chars = []
        i = 0
        while i < len(body):
            ch = body[i]
            if ch == "\\":
                if i + 1 >= len(body):
                    break
                chars.append(body[i:i + 2])
                i += 2
                continue
            if ch == '"':
                break
            chars.append(ch)
            i += 1

        raw = "".join(chars)
        # Drop an incomplete \uXXXX escape at the cut point.
        raw = re.sub(r"\\u[0-9a-fA-F]{0,3}$", "", raw)
        try:
            return json.loads('"' + raw + '"', strict=False).strip()
        except Exception:
            return ""

    def _chat_long_form(
        self,
        client,
        agent_id,
        agent_name,
        agent_config,
        instruction,
        clean_user_msg,
        board_context
    ):
        """
        Long-form agents (e.g. Agent 04 blog editor): generate the article as
        plain text in ONE provider call. The long body is never wrapped in the
        structured {user_response, memory} JSON, so it cannot be truncated into
        invalid JSON. Memory metadata is derived locally (no second call).
        """
        prompt = f"""[중앙 공유 회의록 Context]
{board_context}

[CEO 대표님 지시/수정/안건]
{clean_user_msg}

[작성 가이드]
1. 현재 CEO가 명시적으로 요청한 결과물만 완성된 형태로 작성하세요.
2. JSON, 코드 블록, 머리말/맺음말 설명 없이 결과물 본문만 출력하세요. Markdown 서식은 사용할 수 있습니다.
3. 글을 중간에 끊지 말고 마지막 문장과 CTA까지 끝까지 완성하세요.
4. 제공되거나 검증되지 않은 가격, 임대료, ROI, Yield, 공실률, 거래량, 상승률 등의 수치를 절대로 만들어내지 마세요.
5. 필요한 실제 데이터가 연결되어 있지 않으면 추측하지 말고 확인할 수 없다고 명확히 표시하세요.
6. 외부 게시는 하지 마세요. 게시 가능한 초안만 작성하세요.
"""
        started = time.time()

        try:
            provider_result = (
                self._generate_content_with_provider_retry(
                    client=client,
                    model=self.model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=instruction,
                        temperature=agent_config["temperature"],
                        max_output_tokens=self.LONG_FORM_MAX_OUTPUT_TOKENS
                    ),
                    agent_id=agent_id
                )
            )

            if not provider_result.get("ok"):
                return self._format_provider_failure(
                    provider_result
                )

            response = provider_result["response"]
            text = self._safe_str(response.text).strip()

            finish = ""
            try:
                finish = str(response.candidates[0].finish_reason)
            except Exception:
                finish = ""

            usage = getattr(response, "usage_metadata", None)
            print(
                f"[LONG_FORM][Agent {agent_id}] "
                f"finish={finish} chars={len(text)} "
                f"out_tokens={getattr(usage, 'candidates_token_count', None)} "
                f"thought_tokens={getattr(usage, 'thoughts_token_count', None)} "
                f"elapsed={time.time() - started:.1f}s"
            )

            if not text:
                return (
                    "[LONG_FORM_GENERATION_FAILED] "
                    "모델이 본문을 반환하지 않았습니다. "
                    f"(finish={finish or 'unknown'}) 잠시 후 다시 시도해 주세요."
                )

            if "MAX_TOKENS" in finish:
                text += (
                    "\n\n[참고] 출력 한도에 도달해 글이 중간에서 끝났을 수 있습니다. "
                    "'이어서 작성'을 요청해 주세요."
                )

            head = " ".join(text.split())
            shared_memory.add_log(
                agent_id=agent_id,
                agent_name=agent_name,
                ceo_instruction=clean_user_msg,
                response_text=text,
                summary="[장문 초안] " + head[:160],
                facts=[],
                decisions=[],
                handoff_text=(
                    f"Agent {agent_id} 장문 초안 작성 완료. 시작부: "
                    + head[:500]
                )
            )

            return text

        except Exception as exc:
            print(
                f"[LONG_FORM_ERROR][Agent {agent_id}] "
                f"{type(exc).__name__}: {self._safe_str(exc)[:200]}"
            )
            return (
                "[LONG_FORM_GENERATION_FAILED] "
                "장문 콘텐츠 생성 중 오류가 발생했습니다. 잠시 후 다시 시도해 주세요."
            )

    def chat_with_agent(self, agent_id, user_message):

        # =================================================
        # Agent 10 Publisher hard gate
        # =================================================
        if str(agent_id) == "10":

            if not is_capability_allowed(
                "publisher_execute"
            ):
                mode = get_operational_mode()

                shared_memory.add_approval_event(
                    event_type="PUBLISH_GATE",
                    actor="Agent 10",
                    status=(
                        "BLOCKED_OPERATIONAL_MODE"
                    ),
                    reason=(
                        "Publisher disabled in "
                        f"operational mode: {mode}"
                    )
                )

                clear_publisher_content_request()

                return (
                    "[PUBLISH_BLOCKED] "
                    "현재 시스템 운영 모드에서는 "
                    "게시가 허용되지 않습니다. "
                    f"mode={mode}"
                )

            qa_status = PUBLISH_APPROVAL_STATE.get("qa_status")
            ceo_approved = PUBLISH_APPROVAL_STATE.get(
                "ceo_approved",
                False
            )

            if qa_status != "PASS":
                shared_memory.add_approval_event(
                    event_type="PUBLISH_GATE",
                    actor="Agent 10",
                    status="BLOCKED_QA",
                    reason=(
                        "QA PASS required. "
                        f"Current QA status: {qa_status}"
                    )
                )

                return (
                    "[PUBLISH_BLOCKED] QA PASS가 필요합니다. "
                    f"현재 QA 상태: {qa_status}"
                )

            if not ceo_approved:
                shared_memory.add_approval_event(
                    event_type="PUBLISH_GATE",
                    actor="Agent 10",
                    status="BLOCKED_CEO",
                    reason="CEO final approval required"
                )

                return (
                    "[PUBLISH_BLOCKED] "
                    "CEO 최종 승인이 필요합니다."
                )

            # =================================================
            # Publisher Requested Content Hash Hard Gate
            # =================================================
            publish_request = get_publisher_content_request()

            try:
                content_gate = (
                    validate_publisher_content_request(
                        publish_request.get(
                            "content_id",
                            ""
                        ),
                        publish_request.get(
                            "content_version"
                        ),
                        publish_request.get(
                            "requested_hash",
                            ""
                        )
                    )
                )

            except Exception as exc:
                failure = create_exception_failure(
                    exc,
                    code=(
                        "PUBLISH_GATE_EXCEPTION"
                    ),
                    category=(
                        "PUBLISHER_FAILURE"
                    ),
                    recoverable=True,
                    retryable=False,
                    severity="HIGH",
                    context={
                        "content_id":
                        publish_request.get(
                            "content_id",
                            ""
                        ),
                        "content_version":
                        publish_request.get(
                            "content_version"
                        )
                    }
                )

                fail_publisher_request(
                    error_code=(
                        "PUBLISH_GATE_EXCEPTION"
                    ),
                    reason=str(exc),
                    content_id=(
                        publish_request.get(
                            "content_id",
                            ""
                        )
                    ),
                    version=(
                        publish_request.get(
                            "content_version"
                        )
                    )
                )

                return (
                    "[PUBLISH_BLOCKED] "
                    "Publisher 검증 중 오류가 "
                    "발생했습니다: "
                    + failure[
                        "error"
                    ][
                        "code"
                    ]
                )

            if not content_gate.get("ok"):

                error_code = content_gate.get(
                    "error",
                    "UNKNOWN_PUBLISH_GATE_ERROR"
                )

                shared_memory.add_approval_event(
                    event_type="PUBLISH_GATE",
                    actor="Agent 10",
                    status="BLOCKED_CONTENT_GATE",
                    reason=error_code
                )

                clear_publisher_content_request()

                return (
                    "[PUBLISH_BLOCKED] "
                    "Content Hash Gate 실패: "
                    f"{error_code}"
                )

            # 요청은 일회성이므로 검증 직후 폐기
            clear_publisher_content_request()

            # QA + CEO + Publisher Hash 모두 충족
            shared_memory.add_approval_event(
                event_type="PUBLISH_GATE",
                actor="Agent 10",
                status="ALLOWED",
                reason=(
                    "QA PASS, CEO approval, and "
                    "Publisher Content Hash confirmed"
                )
            )

        api_key = os.environ.get("GEMINI_API_KEY", "")
        if not api_key:
            return "[오류] .env 파일에 GEMINI_API_KEY가 설정되지 않았습니다."

        client = genai.Client(api_key=api_key)
        agent_config = AGENT_CONFIG.get(agent_id, {
        "name": "에이전트",
        "temperature": 0.4,
        "requires_verified_data": False,
        "can_publish": False,
        "instruction": "You are a marketing AI assistant for MRHOMES INC."
    })
        instruction = agent_config["instruction"]

        # 중앙 공유 메모리에서 이전 회의록 문맥 추출
        board_context = shared_memory.get_board_context(
            current_agent_id=agent_id
        )
        clean_user_msg = self._safe_str(user_message)
        
        prompt = f"""[중앙 공유 회의록 Context]
{board_context}

[CEO 대표님 지시/수정/안건]
{clean_user_msg}

[지시 이행 가이드]
대표님(CEO)의 현재 지시가 가장 높은 우선순위입니다.

1. 현재 CEO가 명시적으로 요청한 작업만 수행하세요.
2. 요청하지 않은 분석, 설명, 보고서 또는 부가 정보를 추가하지 마세요.
3. CEO가 "exactly", "only", "그대로", "한 단어로", "이것만 답변"이라고 지시하면 지정된 내용만 출력하세요.
4. 이전 중앙 공유 회의록은 참고 정보일 뿐이며 현재 CEO 지시와 충돌하면 현재 지시를 우선하세요.
5. 제공되거나 검증되지 않은 가격, 임대료, ROI, Yield, 공실률, 거래량, 상승률 등의 수치를 절대로 만들어내지 마세요.
6. 필요한 실제 데이터가 현재 시스템에 연결되어 있지 않으면 추측하지 말고 "현재 연결된 데이터에서 확인할 수 없습니다"라고 명확히 알리세요.
7. Agent {agent_id}의 전문 역할은 현재 지시를 수행하는 데 필요한 경우에만 적용하세요.

[Structured Memory 작성 규칙]
user_response:
- CEO에게 실제로 보여줄 최종 답변만 작성하세요.

summary:
- 이번 Agent 작업의 핵심 내용을 짧게 요약하세요.
- 새로운 사실을 추가하지 마세요.

facts:
- 추측, 의견, 창작 정보는 facts에 넣지 마세요.
- 각 fact에는 value, source_type, source_ref, verification_status를 기록하세요.
- CEO가 현재 지시에서 직접 제공한 값은 source_type=CEO_PROVIDED로 기록하세요.
- 연결 DB에서 가져온 값은 source_type=CONNECTED_DB로 기록하세요.
- 파일에서 확인한 값은 source_type=FILE로 기록하세요.
- API에서 가져온 값은 source_type=API로 기록하세요.
- 명시적으로 검증된 외부 출처라면 source_type=VERIFIED_SOURCE로 기록하세요.
- 기존 검증값을 계산해서 새 값을 만든 경우 source_type=AGENT_DERIVED로 기록하세요.
- 출처가 불명확하면 source_type=UNKNOWN으로 기록하세요.
- CEO_PROVIDED는 독립 검증 완료라는 뜻이 아니므로 verification_status=PROVIDED로 취급하세요.
- AGENT_DERIVED는 verification_status=DERIVED로 취급하세요.
- 출처가 없으면 verification_status=UNVERIFIED로 기록하세요.
- 확인 가능한 fact가 없으면 빈 배열로 반환하세요.

decisions:
- CEO가 명시적으로 승인/결정했거나 이번 대화에서 확정된 결정만 넣으세요.
- 제안이나 아이디어는 결정사항으로 기록하지 마세요.
- 결정사항이 없으면 빈 배열로 반환하세요.

handoff:
- 다음 Agent가 이어서 작업할 때 반드시 알아야 하는 내용만 간결하게 작성하세요.
- 다음 Agent에게 전달할 내용이 없으면 빈 문자열로 반환하세요.
"""
        agent_name = agent_config["name"]

        # Long-form agents skip the structured JSON wrapper entirely.
        if agent_config.get("long_form"):
            return self._chat_long_form(
                client,
                agent_id,
                agent_name,
                agent_config,
                instruction,
                clean_user_msg,
                board_context
            )

        raw_json = ""

        try:
            provider_result = (
                self._generate_content_with_provider_retry(
                    client=client,
                    model=self.model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=instruction,
                        temperature=agent_config["temperature"],
                        max_output_tokens=2048,
                        response_mime_type="application/json",
                        response_json_schema=STRUCTURED_RESPONSE_SCHEMA
                    ),
                    agent_id=agent_id
                )
            )

            if not provider_result.get("ok"):
                return self._format_provider_failure(
                    provider_result
                )

            response = provider_result["response"]

            raw_json = self._safe_str(response.text)
            payload = json.loads(raw_json)

            result_text = self._safe_str(
                payload.get("user_response", "")
            )

            memory = payload.get("memory", {}) or {}

            summary = self._safe_str(
                memory.get("summary", "")
            )

            facts = memory.get("facts", [])
            if not isinstance(facts, list):
                facts = []

            decisions = memory.get("decisions", [])
            if not isinstance(decisions, list):
                decisions = []

            handoff = self._safe_str(
                memory.get("handoff", "")
            )

            shared_memory.add_log(
                agent_id=agent_id,
                agent_name=agent_name,
                ceo_instruction=clean_user_msg,
                response_text=result_text,
                summary=summary,
                facts=facts,
                decisions=decisions,
                handoff_text=handoff
            )

            return result_text

        except Exception as e:
            primary_error = self._safe_str(e)
            print(
                f"[STRUCTURED_PRIMARY_ERROR][Agent {agent_id}] "
                f"{primary_error}"
            )

            try:
                # Structured Output 재시도
                # 긴 콘텐츠 Agent를 위해 출력 한도를 확대한다.
                provider_result = (
                    self._generate_content_with_provider_retry(
                        client=client,
                        model=self.model_name,
                        contents=prompt,
                        config=types.GenerateContentConfig(
                            system_instruction=instruction,
                            temperature=agent_config["temperature"],
                            max_output_tokens=4096,
                            response_mime_type="application/json",
                            response_json_schema=STRUCTURED_RESPONSE_SCHEMA
                        ),
                        agent_id=agent_id
                    )
                )

                if not provider_result.get("ok"):
                    return self._format_provider_failure(
                        provider_result
                    )

                response = provider_result["response"]

                raw_json = self._safe_str(response.text)
                payload = json.loads(raw_json)

                result_text = self._safe_str(
                    payload.get("user_response", "")
                )

                memory = payload.get("memory", {}) or {}

                summary = self._safe_str(
                    memory.get("summary", "")
                )

                facts = memory.get("facts", [])
                if not isinstance(facts, list):
                    facts = []

                decisions = memory.get("decisions", [])
                if not isinstance(decisions, list):
                    decisions = []

                handoff = self._safe_str(
                    memory.get("handoff", "")
                )

                shared_memory.add_log(
                    agent_id=agent_id,
                    agent_name=agent_name,
                    ceo_instruction=clean_user_msg,
                    response_text=result_text,
                    summary=summary,
                    facts=facts,
                    decisions=decisions,
                    handoff_text=handoff
                )

                print(
                    f"[STRUCTURED_RETRY_OK][Agent {agent_id}]"
                )

                return result_text

            except Exception as e2:
                retry_error = self._safe_str(e2)

                # Last resort: the reply was truncated mid-JSON. Recover the
                # CEO-facing text instead of surfacing a raw parse error.
                salvaged = self._salvage_user_response(raw_json)
                if salvaged:
                    print(
                        f"[STRUCTURED_SALVAGE_OK][Agent {agent_id}] "
                        f"chars={len(salvaged)}"
                    )
                    shared_memory.add_log(
                        agent_id=agent_id,
                        agent_name=agent_name,
                        ceo_instruction=clean_user_msg,
                        response_text=salvaged,
                        summary=" ".join(salvaged.split())[:200],
                        facts=[],
                        decisions=[],
                        handoff_text=""
                    )
                    return (
                        salvaged
                        + "\n\n[참고] 응답이 길어 일부가 잘렸을 수 있습니다."
                    )

                err_msg = (
                    f"[STRUCTURED_OUTPUT_ERROR][Agent {agent_id}] "
                    f"primary={primary_error} | "
                    f"retry={retry_error}"
                )

                print(err_msg)
                return err_msg

def build_memory_persistence_metrics():
    """
    Dashboard용 Memory / SQLite persistence metrics.
    """

    try:
        db_metrics = (
            memory_store.get_persistence_metrics()
        )

        persistence_ok = True
        persistence_error = ""

    except Exception as exc:
        db_metrics = {
            "counts": {},
            "database_size_bytes": 0,
            "latest_memory_log_at": None,
            "latest_approval_event_at": None
        }

        persistence_ok = False
        persistence_error = str(exc)

    counts = db_metrics.get(
        "counts",
        {}
    )

    mode = get_operational_mode()

    persistence_status = "OK"

    if not persistence_ok:
        persistence_status = "ERROR"

    elif mode == "DEGRADED_PERSISTENCE":
        persistence_status = "DEGRADED"

    elif mode == "SAFE_READ_ONLY":
        persistence_status = "READ_ONLY"

    size_bytes = int(
        db_metrics.get(
            "database_size_bytes",
            0
        )
        or 0
    )

    return {
        "status": persistence_status,

        "database": {
            "size_bytes": size_bytes,
            "size_mb": round(
                size_bytes / 1024 / 1024,
                3
            )
        },

        "counts": {
            "memory_logs": int(
                counts.get(
                    "memory_logs",
                    0
                )
            ),
            "approval_events": int(
                counts.get(
                    "approval_events",
                    0
                )
            ),
            "fact_versions": int(
                counts.get(
                    "fact_versions",
                    0
                )
            ),
            "content_versions": int(
                counts.get(
                    "content_objects",
                    0
                )
            ),
            "fact_bindings": int(
                counts.get(
                    "content_fact_bindings",
                    0
                )
            ),
            "runtime_states": int(
                counts.get(
                    "runtime_state",
                    0
                )
            )
        },

        "latest": {
            "memory_log_at":
                db_metrics.get(
                    "latest_memory_log_at"
                ),

            "approval_event_at":
                db_metrics.get(
                    "latest_approval_event_at"
                )
        },

        "operational_mode": mode,

        "read_allowed":
            is_capability_allowed(
                "memory_read"
            ),

        "write_allowed":
            is_capability_allowed(
                "memory_write"
            ),

        "error": persistence_error
    }


def build_approval_audit_timeline(
    limit=100
):
    """
    Approval / Publisher / Recovery 이벤트를
    Dashboard Timeline 형식으로 정규화한다.
    """

    events = list(
        get_approval_history()
    )

    if limit is not None:
        events = events[
            -int(limit):
        ]

    timeline = []

    for index, event in enumerate(
        events,
        start=1
    ):
        if not isinstance(
            event,
            dict
        ):
            continue

        parsed_note = (
            parse_approval_event_note(
                event.get(
                    "note",
                    ""
                )
            )
        )

        timeline.append({
            "sequence": index,

            "timestamp": str(
                event.get(
                    "recorded_at",
                    ""
                )
                or event.get(
                    "created_at",
                    ""
                )
                or ""
            ),

            "event_type": str(
                event.get(
                    "event_type",
                    ""
                )
            ),

            "actor": str(
                event.get(
                    "actor",
                    ""
                )
            ),

            "status": str(
                event.get(
                    "status",
                    ""
                )
            ),

            "workflow_state": (
                parsed_note[
                    "workflow_state"
                ]
            ),

            "content_id": (
                parsed_note[
                    "content_id"
                ]
            ),

            "content_version": (
                parsed_note[
                    "content_version"
                ]
            ),

            "reason": str(
                event.get(
                    "reason",
                    ""
                )
                or ""
            ),

            "note": (
                parsed_note[
                    "note"
                ]
            ),

            "classification": (
                classify_observability_event(
                    event
                )
            ),

            "legacy_note": bool(
                parsed_note[
                    "legacy"
                ]
            )
        })

    return timeline


def build_approval_audit_summary(
    limit=100
):
    timeline = (
        build_approval_audit_timeline(
            limit=limit
        )
    )

    by_actor = {}
    by_event_type = {}

    for event in timeline:
        actor = (
            event.get(
                "actor"
            )
            or "UNKNOWN"
        )

        event_type = (
            event.get(
                "event_type"
            )
            or "UNKNOWN"
        )

        by_actor[actor] = (
            by_actor.get(
                actor,
                0
            )
            + 1
        )

        by_event_type[
            event_type
        ] = (
            by_event_type.get(
                event_type,
                0
            )
            + 1
        )

    return {
        "event_count": len(
            timeline
        ),

        "by_actor": by_actor,

        "by_event_type":
            by_event_type,

        "latest_event": (
            timeline[-1]
            if timeline
            else None
        ),

        "timeline": timeline
    }


def build_failure_recovery_metrics(
    recent_limit=100
):
    """
    Dashboard용 Failure / Recovery 집계.
    """

    events = list(
        get_approval_history()
    )

    recent_events = events[
        -int(recent_limit):
    ]

    failures = []
    recoveries = []

    for event in events:
        event_class = (
            classify_observability_event(
                event
            )
        )

        if event_class == "FAILURE":
            failures.append(event)

        elif event_class == "RECOVERY":
            recoveries.append(event)

    recent_failures = [
        event
        for event in recent_events
        if classify_observability_event(
            event
        ) == "FAILURE"
    ]

    recent_recoveries = [
        event
        for event in recent_events
        if classify_observability_event(
            event
        ) == "RECOVERY"
    ]

    by_category = {}
    by_severity = {}

    for event in failures:

        category = str(
            event.get(
                "category",
                ""
            )
            or event.get(
                "event_type",
                "UNKNOWN"
            )
        ).upper()

        severity = str(
            event.get(
                "severity",
                ""
            )
            or "UNSPECIFIED"
        ).upper()

        by_category[category] = (
            by_category.get(
                category,
                0
            )
            + 1
        )

        by_severity[severity] = (
            by_severity.get(
                severity,
                0
            )
            + 1
        )

    total_failures = len(failures)
    total_recoveries = len(recoveries)

    recovery_rate = (
        round(
            (
                total_recoveries
                / total_failures
            )
            * 100,
            2
        )
        if total_failures > 0
        else 100.0
    )

    unrecovered_count = max(
        total_failures
        - total_recoveries,
        0
    )

    return {
        "total_failures": total_failures,
        "total_recoveries": total_recoveries,

        "recent_window": len(
            recent_events
        ),

        "recent_failures": len(
            recent_failures
        ),

        "recent_recoveries": len(
            recent_recoveries
        ),

        "recovery_rate_percent":
            recovery_rate,

        "unrecovered_failure_count":
            unrecovered_count,

        "by_category": by_category,
        "by_severity": by_severity,

        "latest_failure": (
            failures[-1]
            if failures
            else None
        ),

        "latest_recovery": (
            recoveries[-1]
            if recoveries
            else None
        )
    }


def build_system_health_summary():
    """
    Dashboard 상단용 정규화 System Health Summary.
    """

    operational = get_operational_state()
    approval = get_publish_approval_state()

    mode = str(
        operational.get(
            "mode",
            "SAFE_READ_ONLY"
        )
    )

    qa_status = approval.get(
        "qa_status"
    )

    ceo_approved = bool(
        approval.get(
            "ceo_approved",
            False
        )
    )

    workflow = get_approval_workflow_state()

    provider_status = (
        "DEGRADED"
        if mode == "DEGRADED_PROVIDER"
        else "OK"
    )

    persistence_status = (
        "DEGRADED"
        if mode in {
            "DEGRADED_PERSISTENCE",
            "SAFE_READ_ONLY"
        }
        else "OK"
    )

    approval_status = "OK"

    if mode == "DEGRADED_APPROVAL":
        approval_status = "DEGRADED"

    elif (
        ceo_approved
        and qa_status != "PASS"
    ):
        approval_status = "DEGRADED"

    publisher_available = (
        is_capability_allowed(
            "publisher_execute"
        )
        and qa_status == "PASS"
        and ceo_approved
    )

    publisher_status = (
        "AVAILABLE"
        if publisher_available
        else "BLOCKED"
    )

    if mode == "NORMAL":
        overall_status = "NORMAL"

    elif mode == "SAFE_READ_ONLY":
        overall_status = "CRITICAL"

    else:
        overall_status = "DEGRADED"

    return {
        "overall_status": overall_status,
        "operational_mode": mode,

        "components": {
            "provider": {
                "status": provider_status
            },

            "persistence": {
                "status": persistence_status
            },

            "approval": {
                "status": approval_status,
                "workflow_state": workflow,
                "qa_status": qa_status,
                "ceo_approved": ceo_approved
            },

            "publisher": {
                "status": publisher_status,
                "available": bool(
                    publisher_available
                )
            }
        },

        "reason": str(
            operational.get(
                "reason",
                ""
            )
        ),

        "source": str(
            operational.get(
                "source",
                ""
            )
        ),

        "updated_at": operational.get(
            "updated_at"
        )
    }


def build_observability_snapshot(
    recent_limit=50
):
    """
    Dashboard/API용 read-only 운영 Snapshot.
    """

    now = datetime.now(
        timezone.utc
    ).isoformat()

    operational = (
        get_operational_state()
    )

    approval = (
        get_publish_approval_state()
    )

    workflow = (
        get_approval_workflow_state()
    )

    memory_logs = list(
        get_memory_logs()
    )

    approval_events = list(
        get_approval_history()
    )

    recent_events = approval_events[
        -int(recent_limit):
    ]

    failure_events = [
        event
        for event in recent_events
        if classify_observability_event(
            event
        ) == "FAILURE"
    ]

    recovery_events = [
        event
        for event in recent_events
        if classify_observability_event(
            event
        ) == "RECOVERY"
    ]

    latest_failure = (
        failure_events[-1]
        if failure_events
        else None
    )

    latest_recovery = (
        recovery_events[-1]
        if recovery_events
        else None
    )

    mode = str(
        operational.get(
            "mode",
            "SAFE_READ_ONLY"
        )
    )

    provider_status = (
        "DEGRADED"
        if mode == "DEGRADED_PROVIDER"
        else "OK"
    )

    persistence_status = (
        "DEGRADED"
        if mode == "DEGRADED_PERSISTENCE"
        else "OK"
    )

    publisher_available = (
        is_capability_allowed(
            "publisher_execute"
        )
        and approval.get(
            "qa_status"
        ) == "PASS"
        and bool(
            approval.get(
                "ceo_approved"
            )
        )
    )

    return {
        "ok": True,

        "health": build_system_health_summary(),

        "approval": {
            "workflow_state": workflow,
            "qa_status": approval.get(
                "qa_status"
            ),
            "ceo_approved": bool(
                approval.get(
                    "ceo_approved"
                )
            ),
            "content_id": (
                approval.get(
                    "ceo_approved_content_id"
                )
                or approval.get(
                    "qa_approved_content_id"
                )
                or ""
            ),
            "content_version": (
                approval.get(
                    "ceo_approved_version"
                )
                or approval.get(
                    "qa_approved_version"
                )
            )
        },

        "memory": {
            "log_count": len(
                memory_logs
            ),
            "approval_event_count": len(
                approval_events
            )
        },

        "persistence":
            build_memory_persistence_metrics(),
        "connectors": get_connector_health_metrics(),

        "failure_recovery":
            build_failure_recovery_metrics(
                recent_limit=recent_limit
            ),

        "approval_audit":
            build_approval_audit_summary(
                limit=recent_limit
            ),

        "capabilities": {
            "ai_generate":
                is_capability_allowed(
                    "ai_generate"
                ),
            "memory_read":
                is_capability_allowed(
                    "memory_read"
                ),
            "memory_write":
                is_capability_allowed(
                    "memory_write"
                ),
            "approval_change":
                is_capability_allowed(
                    "approval_change"
                ),
            "publisher_preview":
                is_capability_allowed(
                    "publisher_preview"
                ),
            "publisher_execute":
                is_capability_allowed(
                    "publisher_execute"
                )
        },

        "last_updated": now
    }


def get_memory_logs():
    return shared_memory.logs

def clear_memory_logs():
    shared_memory.clear()

    reset_publish_approval_state()

    return (
        "중앙 회의록과 게시 승인 상태가 "
        "초기화되었습니다."
    )

if __name__ == '__main__':
    bridge = GeminiAgentBridge()
    print("UTF-8 인코딩 수술 완료. 10인 공유 메모리 엔진 준비 완료.")
