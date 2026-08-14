"""
Phase 1-P-2
Multi-Source Scheduler Orchestration

Rules:
- Scheduler is disabled by default.
- Executes the canonical multi-source orchestrator.
- Does not create VERIFIED facts.
- Prevents overlapping runs inside one Python process.
- Cross-process safety belongs to Phase 1-P-3.
"""

import os
import threading
import uuid
from datetime import datetime, timezone

from memory_store import memory_store

from connectors.production_scheduling_policy import (
    get_production_schedule_policy,
)

from connectors.source_orchestrator import (
    run_multi_source_once,
)


DEFAULT_INTERVAL_SECONDS = 900
MIN_INTERVAL_SECONDS = 60

_RUN_LOCK = threading.Lock()
_STOP_EVENT = threading.Event()

_SCHEDULER_THREAD = None

PROCESS_OWNER_ID = (
    "MULTI_SOURCE:"
    + str(
        os.getpid()
    )
    + ":"
    + uuid.uuid4().hex
)

RUNTIME_LOCK_NAME = (
    "MULTI_SOURCE_INGESTION"
)

RUNTIME_LOCK_TTL_SECONDS = 600

LEADER_LOCK_NAME = (
    "MULTI_SOURCE_SCHEDULER_LEADER"
)

LEADER_LOCK_TTL_SECONDS = 120
LEADER_HEARTBEAT_SECONDS = 30


SCHEDULER_STATE = {
    "started": False,
    "running": False,
    "enabled": False,

    "execution_count": 0,

    "last_started_at": "",
    "last_finished_at": "",

    "last_ok": None,
    "last_error": "",

    "last_successful_sources": 0,
    "last_failed_sources": 0,

    "is_leader": False,
    "leader_owner_id": "",
    "leader_acquired_at": "",
    "leader_last_heartbeat_at": "",
    "leader_error": "",
}


def _now():
    return datetime.now(
        timezone.utc
    ).isoformat()


def _env_bool(
    name,
    default=False,
):
    value = str(
        os.getenv(
            name,
            ""
        )
    ).strip().lower()

    if not value:
        return bool(
            default
        )

    return value in {
        "1",
        "true",
        "yes",
        "on",
    }


def get_multi_source_scheduler_config():

    raw_interval = str(
        os.getenv(
            "MULTI_SOURCE_SCHEDULER_INTERVAL_SECONDS",
            DEFAULT_INTERVAL_SECONDS,
        )
    ).strip()

    try:
        interval = int(
            raw_interval
        )

    except Exception:
        raise ValueError(
            "MULTI_SOURCE_SCHEDULER_INTERVAL_INVALID"
        )

    if interval < MIN_INTERVAL_SECONDS:
        raise ValueError(
            "MULTI_SOURCE_SCHEDULER_INTERVAL_TOO_SHORT"
        )

    return {
        "enabled":
            _env_bool(
                "MULTI_SOURCE_SCHEDULER_ENABLED",
                False,
            ),

        "interval_seconds":
            interval,
    }


def run_multi_source_scheduled_once():
    """
    Execute one canonical multi-source cycle.

    Protection layers:
    1. process-local threading.Lock
    2. persistent cross-process DB lease
    """

    acquired = _RUN_LOCK.acquire(
        blocking=False
    )

    if not acquired:

        return {
            "ok": False,
            "skipped": True,
            "error":
                "MULTI_SOURCE_SCHEDULER_ALREADY_RUNNING",
            "lock_scope":
                "PROCESS",
            "auto_verified":
                False,
        }


    db_lock_acquired = False

    try:

        lease = (
            memory_store
            .acquire_runtime_lock(
                RUNTIME_LOCK_NAME,
                PROCESS_OWNER_ID,
                RUNTIME_LOCK_TTL_SECONDS,
            )
        )

        if not lease.get(
            "acquired"
        ):

            return {
                "ok": False,
                "skipped": True,
                "error":
                    "MULTI_SOURCE_CROSS_PROCESS_LOCK_HELD",
                "lock_scope":
                    "DATABASE",
                "lock_owner":
                    lease.get(
                        "owner_id"
                    ),
                "auto_verified":
                    False,
            }

        db_lock_acquired = True


        SCHEDULER_STATE[
            "running"
        ] = True

        SCHEDULER_STATE[
            "last_started_at"
        ] = _now()


        try:

            result = (
                run_multi_source_once(
                    run_google=
                        get_production_schedule_policy()[
                            "google_sheets_enabled"
                        ],
                    run_rest=
                        get_production_schedule_policy()[
                            "rest_api_enabled"
                        ],
                    trigger_type=
                        "SCHEDULER",
                    owner_id=
                        PROCESS_OWNER_ID,
                )
            )

            SCHEDULER_STATE[
                "execution_count"
            ] += 1

            SCHEDULER_STATE[
                "last_ok"
            ] = bool(
                result.get(
                    "ok"
                )
            )

            SCHEDULER_STATE[
                "last_successful_sources"
            ] = int(
                result.get(
                    "successful_sources",
                    0,
                )
                or 0
            )

            SCHEDULER_STATE[
                "last_failed_sources"
            ] = int(
                result.get(
                    "failed_sources",
                    0,
                )
                or 0
            )

            SCHEDULER_STATE[
                "last_error"
            ] = (
                ""
                if result.get(
                    "ok"
                )
                else
                "MULTI_SOURCE_RUN_FAILED"
            )

            return result


        except Exception as exc:

            SCHEDULER_STATE[
                "execution_count"
            ] += 1

            SCHEDULER_STATE[
                "last_ok"
            ] = False

            SCHEDULER_STATE[
                "last_error"
            ] = str(
                exc
            )

            return {
                "ok": False,
                "error":
                    "MULTI_SOURCE_SCHEDULED_RUN_FAILED",
                "message":
                    str(exc),
                "auto_verified":
                    False,
            }


        finally:

            SCHEDULER_STATE[
                "running"
            ] = False

            SCHEDULER_STATE[
                "last_finished_at"
            ] = _now()


    finally:

        if db_lock_acquired:

            memory_store.release_runtime_lock(
                RUNTIME_LOCK_NAME,
                PROCESS_OWNER_ID,
            )

        _RUN_LOCK.release()


def acquire_scheduler_leadership():
    """
    Attempt to become the single scheduler leader.
    """

    lease = (
        memory_store
        .acquire_runtime_lock(
            LEADER_LOCK_NAME,
            PROCESS_OWNER_ID,
            LEADER_LOCK_TTL_SECONDS,
        )
    )

    acquired = bool(
        lease.get(
            "acquired"
        )
    )

    if acquired:

        SCHEDULER_STATE[
            "is_leader"
        ] = True

        SCHEDULER_STATE[
            "leader_owner_id"
        ] = PROCESS_OWNER_ID

        SCHEDULER_STATE[
            "leader_acquired_at"
        ] = _now()

        SCHEDULER_STATE[
            "leader_last_heartbeat_at"
        ] = _now()

        SCHEDULER_STATE[
            "leader_error"
        ] = ""

    else:

        SCHEDULER_STATE[
            "is_leader"
        ] = False

        SCHEDULER_STATE[
            "leader_owner_id"
        ] = str(
            lease.get(
                "owner_id"
            )
            or ""
        )

    return lease


def renew_scheduler_leadership():
    """
    Renew leadership only when this process still owns it.
    """

    result = (
        memory_store
        .renew_runtime_lock(
            LEADER_LOCK_NAME,
            PROCESS_OWNER_ID,
            LEADER_LOCK_TTL_SECONDS,
        )
    )

    if result.get(
        "renewed"
    ):

        SCHEDULER_STATE[
            "is_leader"
        ] = True

        SCHEDULER_STATE[
            "leader_last_heartbeat_at"
        ] = _now()

        SCHEDULER_STATE[
            "leader_error"
        ] = ""

    else:

        SCHEDULER_STATE[
            "is_leader"
        ] = False

        SCHEDULER_STATE[
            "leader_error"
        ] = (
            "SCHEDULER_LEADERSHIP_LOST"
        )

    return result


def release_scheduler_leadership():

    result = (
        memory_store
        .release_runtime_lock(
            LEADER_LOCK_NAME,
            PROCESS_OWNER_ID,
        )
    )

    SCHEDULER_STATE[
        "is_leader"
    ] = False

    return result


def _scheduler_loop(
    interval_seconds,
):
    """
    Only the elected leader executes scheduled ingestion.
    """

    try:

        while not _STOP_EVENT.is_set():

            leadership = (
                acquire_scheduler_leadership()
            )

            if leadership.get(
                "acquired"
            ):

                run_multi_source_scheduled_once()

                elapsed = 0

                while (
                    elapsed
                    <
                    interval_seconds
                    and
                    not _STOP_EVENT.is_set()
                ):

                    wait_seconds = min(
                        LEADER_HEARTBEAT_SECONDS,
                        interval_seconds
                        - elapsed,
                    )

                    if wait_seconds <= 0:
                        break

                    if _STOP_EVENT.wait(
                        wait_seconds
                    ):
                        break

                    elapsed += (
                        wait_seconds
                    )

                    renewed = (
                        renew_scheduler_leadership()
                    )

                    if not renewed.get(
                        "renewed"
                    ):
                        break

            else:

                # Another worker is leader.
                # Wait briefly and retry election.
                if _STOP_EVENT.wait(
                    LEADER_HEARTBEAT_SECONDS
                ):
                    break

    finally:

        release_scheduler_leadership()


def start_multi_source_scheduler():
    """
    Start scheduler only when explicitly enabled.
    """

    global _SCHEDULER_THREAD

    config = (
        get_multi_source_scheduler_config()
    )

    SCHEDULER_STATE[
        "enabled"
    ] = bool(
        config["enabled"]
    )

    if not config[
        "enabled"
    ]:

        return {
            "ok": True,
            "started": False,
            "enabled": False,
            "reason":
                "MULTI_SOURCE_SCHEDULER_DISABLED",
        }

    if (
        _SCHEDULER_THREAD
        is not None
        and
        _SCHEDULER_THREAD.is_alive()
    ):

        return {
            "ok": True,
            "started": False,
            "enabled": True,
            "reason":
                "MULTI_SOURCE_SCHEDULER_ALREADY_RUNNING",
        }

    _STOP_EVENT.clear()

    _SCHEDULER_THREAD = (
        threading.Thread(
            target=
                _scheduler_loop,

            args=(
                config[
                    "interval_seconds"
                ],
            ),

            name=
                "multi-source-ingestion",

            daemon=True,
        )
    )

    _SCHEDULER_THREAD.start()

    SCHEDULER_STATE[
        "started"
    ] = True

    return {
        "ok": True,
        "started": True,
        "enabled": True,
        "interval_seconds":
            config[
                "interval_seconds"
            ],
    }


def stop_multi_source_scheduler(
    join_timeout_seconds=10,
):
    """
    Graceful scheduler shutdown.

    Order:
    1. request loop stop
    2. wait for scheduler thread
    3. release leadership only after thread stops
    4. ingestion execution lease is released by the
       execution function's own finally block
    """

    global _SCHEDULER_THREAD

    _STOP_EVENT.set()

    thread = _SCHEDULER_THREAD

    joined = True

    if (
        thread is not None
        and
        thread.is_alive()
        and
        thread
        is not threading.current_thread()
    ):

        thread.join(
            timeout=float(
                join_timeout_seconds
            )
        )

        joined = (
            not thread.is_alive()
        )

    if joined:
        release_scheduler_leadership()

        SCHEDULER_STATE[
            "started"
        ] = False

        SCHEDULER_STATE[
            "running"
        ] = False

    return {
        "ok":
            joined,

        "stop_requested":
            True,

        "thread_joined":
            joined,

        "leadership_released":
            joined,
    }


def get_multi_source_scheduler_state():

    config = (
        get_multi_source_scheduler_config()
    )

    state = dict(
        SCHEDULER_STATE
    )

    state[
        "enabled"
    ] = config[
        "enabled"
    ]

    state[
        "interval_seconds"
    ] = config[
        "interval_seconds"
    ]

    state[
        "thread_alive"
    ] = bool(
        _SCHEDULER_THREAD
        and
        _SCHEDULER_THREAD.is_alive()
    )

    return state
