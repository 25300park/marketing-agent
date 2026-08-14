"""
Phase 1-M-5
Google Sheets Scheduled Ingestion

Rules:
- Scheduler is disabled by default.
- Existing Phase 1-L atomic ingestion pipeline is reused.
- Scheduler never creates VERIFIED facts.
- Scheduler never invokes QA / CEO / Publisher authority.
- Concurrent runs are blocked in-process.
"""

import os
import threading
import time
from datetime import datetime, timezone

from memory_store import memory_store

from connectors.google_sheets_connector import (
    get_google_sheets_config,
    build_google_sheet_connector_result,
)

from googleapiclient.errors import HttpError

from gemini_bridge import (
    execute_connector_batch_safely,
    create_failure_result,
    should_retry_failure,
)


DEFAULT_CONNECTOR_ID = (
    "CONNECTOR_GOOGLE_SHEETS"
)

DEFAULT_SOURCE_ID = (
    "SOURCE_GOOGLE_SHEETS"
)

DEFAULT_INTERVAL_SECONDS = 900

_MIN_INTERVAL_SECONDS = 60


_RUN_LOCK = threading.Lock()
_STOP_EVENT = threading.Event()

_SCHEDULER_THREAD = None


SCHEDULER_STATE = {
    "started": False,
    "running": False,
    "enabled": False,
    "last_started_at": "",
    "last_finished_at": "",
    "last_ok": None,
    "last_error": "",
    "execution_count": 0,
    "last_retry_count": 0,
}


SCHEDULER_STATE_KEY = (
    "GOOGLE_SHEETS_SCHEDULER_STATE"
)


_PERSISTED_HISTORY_FIELDS = (
    "last_started_at",
    "last_finished_at",
    "last_ok",
    "last_error",
    "execution_count",
    "last_retry_count",
)


def _persist_scheduler_state():
    """
    Persist scheduler execution history.

    Runtime-only state such as thread/running authority
    is not used as restart authority.
    """

    snapshot = {
        key:
            SCHEDULER_STATE.get(
                key
            )
        for key
        in _PERSISTED_HISTORY_FIELDS
    }

    memory_store.set_state(
        SCHEDULER_STATE_KEY,
        snapshot,
    )

    return True


def _restore_scheduler_state():
    """
    Restore only historical scheduler fields.

    Never restore:
    - running
    - started
    - enabled

    Those belong to the current process / environment.
    """

    persisted = (
        memory_store.get_state(
            SCHEDULER_STATE_KEY,
            default=None,
        )
    )

    if not isinstance(
        persisted,
        dict
    ):
        return False

    try:
        execution_count = int(
            persisted.get(
                "execution_count",
                0,
            )
            or 0
        )

        last_retry_count = int(
            persisted.get(
                "last_retry_count",
                0,
            )
            or 0
        )

    except Exception:
        return False

    if (
        execution_count < 0
        or
        last_retry_count < 0
    ):
        return False

    last_ok = persisted.get(
        "last_ok"
    )

    if (
        last_ok is not None
        and
        not isinstance(
            last_ok,
            bool
        )
    ):
        return False

    SCHEDULER_STATE[
        "last_started_at"
    ] = str(
        persisted.get(
            "last_started_at",
            "",
        )
        or ""
    )

    SCHEDULER_STATE[
        "last_finished_at"
    ] = str(
        persisted.get(
            "last_finished_at",
            "",
        )
        or ""
    )

    SCHEDULER_STATE[
        "last_ok"
    ] = last_ok

    SCHEDULER_STATE[
        "last_error"
    ] = str(
        persisted.get(
            "last_error",
            "",
        )
        or ""
    )

    SCHEDULER_STATE[
        "execution_count"
    ] = execution_count

    SCHEDULER_STATE[
        "last_retry_count"
    ] = last_retry_count

    # Current-process state must always start clean.
    SCHEDULER_STATE[
        "started"
    ] = False

    SCHEDULER_STATE[
        "running"
    ] = False

    SCHEDULER_STATE[
        "enabled"
    ] = False

    return True


_restore_scheduler_state()


def _now_iso():
    return datetime.now(
        timezone.utc
    ).isoformat()


def _env_bool(
    name,
    default=False
):
    value = str(
        os.getenv(
            name,
            ""
        )
    ).strip().lower()

    if not value:
        return bool(default)

    return value in {
        "1",
        "true",
        "yes",
        "on",
    }


def get_google_sheets_scheduler_config():
    interval_raw = str(
        os.getenv(
            "GOOGLE_SHEETS_INGEST_INTERVAL_SECONDS",
            DEFAULT_INTERVAL_SECONDS,
        )
    ).strip()

    try:
        interval = int(
            interval_raw
        )
    except Exception:
        raise ValueError(
            "GOOGLE_SHEETS_INTERVAL_INVALID"
        )

    if interval < _MIN_INTERVAL_SECONDS:
        raise ValueError(
            "GOOGLE_SHEETS_INTERVAL_TOO_SHORT"
        )

    return {
        "enabled":
            _env_bool(
                "GOOGLE_SHEETS_SCHEDULER_ENABLED",
                False,
            ),

        "interval_seconds":
            interval,

        "connector_id":
            str(
                os.getenv(
                    "GOOGLE_SHEETS_CONNECTOR_ID",
                    DEFAULT_CONNECTOR_ID,
                )
            ).strip(),

        "source_id":
            str(
                os.getenv(
                    "GOOGLE_SHEETS_SOURCE_ID",
                    DEFAULT_SOURCE_ID,
                )
            ).strip(),
    }



def _classify_google_sheets_exception(exc):
    """
    Convert Google/API errors to the existing Phase 1-J
    standard Failure Result.
    """

    category = "UNKNOWN_FAILURE"
    code = "GOOGLE_SHEETS_UNKNOWN_FAILURE"

    if isinstance(exc, HttpError):
        status = int(
            getattr(
                exc.resp,
                "status",
                0
            )
            or 0
        )

        if status in {
            429,
            500,
            502,
            503,
            504,
        }:
            category = "PROVIDER_FAILURE"
            code = (
                f"GOOGLE_SHEETS_HTTP_{status}"
            )

        elif status in {
            401,
            403,
        }:
            category = "AUTHORIZATION_FAILURE"
            code = (
                f"GOOGLE_SHEETS_HTTP_{status}"
            )

        elif status in {
            400,
            404,
        }:
            category = "VALIDATION_FAILURE"
            code = (
                f"GOOGLE_SHEETS_HTTP_{status}"
            )

    elif isinstance(
        exc,
        (
            TimeoutError,
            ConnectionError,
            OSError,
        )
    ):
        category = "PROVIDER_FAILURE"
        code = "GOOGLE_SHEETS_TRANSPORT_FAILURE"

    elif isinstance(
        exc,
        ValueError
    ):
        category = "VALIDATION_FAILURE"
        code = "GOOGLE_SHEETS_VALIDATION_FAILURE"

    return create_failure_result(
        code=code,
        category=category,
        message=str(exc),
        severity="MEDIUM",
        context={
            "component":
                "GOOGLE_SHEETS_CONNECTOR",
            "exception_type":
                type(exc).__name__,
        },
    )


def _build_google_sheet_result_with_retry(
    connector_id,
    source_id,
    google_config,
    builder=None,
    sleep_func=None,
):
    """
    Bounded exponential retry.

    Retry authority comes only from the existing
    Phase 1-J FAILURE_RETRY_POLICY.
    """

    if builder is None:
        builder = (
            build_google_sheet_connector_result
        )

    if sleep_func is None:
        sleep_func = time.sleep

    attempt = 1

    while True:
        try:
            result = builder(
                connector_id=
                    connector_id,
                source_id=
                    source_id,
                config=
                    google_config,
            )

            return {
                "result": result,
                "attempts": attempt,
                "retry_count":
                    attempt - 1,
            }

        except Exception as exc:
            failure = (
                _classify_google_sheets_exception(
                    exc
                )
            )

            retry = should_retry_failure(
                failure,
                attempt,
            )

            if not retry:
                raise

            delay_seconds = min(
                2 ** (attempt - 1),
                8,
            )

            sleep_func(
                delay_seconds
            )

            attempt += 1



def run_google_sheets_ingestion_once():
    """
    Execute one real Google Sheets ingestion cycle.

    Concurrency:
    - Non-blocking lock.
    - A second overlapping execution is rejected.
    """

    acquired = _RUN_LOCK.acquire(
        blocking=False
    )

    if not acquired:
        return {
            "ok": False,
            "error":
                "GOOGLE_SHEETS_INGESTION_ALREADY_RUNNING",
            "skipped": True,
        }

    SCHEDULER_STATE[
        "running"
    ] = True

    SCHEDULER_STATE[
        "last_started_at"
    ] = _now_iso()

    try:
        scheduler_config = (
            get_google_sheets_scheduler_config()
        )

        connector_id = (
            scheduler_config[
                "connector_id"
            ]
        )

        source_id = (
            scheduler_config[
                "source_id"
            ]
        )

        if not connector_id:
            raise ValueError(
                "GOOGLE_SHEETS_CONNECTOR_ID_REQUIRED"
            )

        if not source_id:
            raise ValueError(
                "GOOGLE_SHEETS_SOURCE_ID_REQUIRED"
            )

        google_config = (
            get_google_sheets_config()
        )

        def connector_callable():
            retry_result = (
                _build_google_sheet_result_with_retry(
                    connector_id=
                        connector_id,
                    source_id=
                        source_id,
                    google_config=
                        google_config,
                )
            )

            SCHEDULER_STATE[
                "last_retry_count"
            ] = retry_result[
                "retry_count"
            ]

            return retry_result[
                "result"
            ]

        result = (
            execute_connector_batch_safely(
                connector_id=
                    connector_id,
                source_id=
                    source_id,
                connector_callable=
                    connector_callable,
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
            "last_error"
        ] = str(
            result.get(
                "error",
                ""
            )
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
        ] = str(exc)

        return {
            "ok": False,
            "error":
                "GOOGLE_SHEETS_SCHEDULED_INGESTION_FAILED",
            "message":
                str(exc),
        }

    finally:
        SCHEDULER_STATE[
            "running"
        ] = False

        SCHEDULER_STATE[
            "last_finished_at"
        ] = _now_iso()

        _persist_scheduler_state()

        _RUN_LOCK.release()


def _scheduler_loop(
    interval_seconds
):
    while not _STOP_EVENT.is_set():

        run_google_sheets_ingestion_once()

        if _STOP_EVENT.wait(
            interval_seconds
        ):
            break


def start_google_sheets_scheduler():
    """
    Start background scheduler only when explicitly enabled.

    Idempotent:
    repeated start attempts do not create another thread.
    """

    global _SCHEDULER_THREAD

    config = (
        get_google_sheets_scheduler_config()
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
                "GOOGLE_SHEETS_SCHEDULER_DISABLED",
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
                "GOOGLE_SHEETS_SCHEDULER_ALREADY_RUNNING",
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
                "google-sheets-ingestion",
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


def stop_google_sheets_scheduler():
    _STOP_EVENT.set()

    return {
        "ok": True,
        "stop_requested": True,
    }


def get_google_sheets_scheduler_state():
    config = (
        get_google_sheets_scheduler_config()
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
        "connector_id"
    ] = config[
        "connector_id"
    ]

    state[
        "source_id"
    ] = config[
        "source_id"
    ]

    state[
        "thread_alive"
    ] = bool(
        _SCHEDULER_THREAD
        and
        _SCHEDULER_THREAD.is_alive()
    )

    return state
