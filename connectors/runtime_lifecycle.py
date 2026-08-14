"""
Phase 1-P-8
Production Runtime Startup / Shutdown Lifecycle

Startup:
ENV
 -> restart recovery
 -> consistency guard
 -> multi-source scheduler policy
 -> persistent lifecycle state

Shutdown:
stop request
 -> scheduler thread join
 -> leadership release
 -> persistent lifecycle state
"""

import atexit
import os
import threading
from datetime import datetime, timezone

from memory_store import memory_store


RUNTIME_LIFECYCLE_STATE_KEY = (
    "PRODUCTION_RUNTIME_LIFECYCLE"
)

_LOCK = threading.RLock()

_STARTED = False
_SHUTDOWN_REGISTERED = False


def _now():
    return datetime.now(
        timezone.utc
    ).isoformat()


def get_runtime_lifecycle_state():
    return memory_store.get_state(
        RUNTIME_LIFECYCLE_STATE_KEY,
        default={},
    )


def _save_state(state):
    memory_store.set_state(
        RUNTIME_LIFECYCLE_STATE_KEY,
        state,
    )


def startup_runtime():
    """
    Idempotent startup for one Python process.
    """

    global _STARTED
    global _SHUTDOWN_REGISTERED

    with _LOCK:

        if _STARTED:

            state = (
                get_runtime_lifecycle_state()
            )

            return {
                "ok": True,
                "started": False,
                "already_started": True,
                "state": state,
            }

        from gemini_bridge import (
            recover_system_after_restart,
            get_operational_mode,
        )

        recovery = (
            recover_system_after_restart()
        )

        state = {
            "process_id":
                os.getpid(),

            "startup_at":
                _now(),

            "shutdown_at":
                None,

            "restart_recovery_ok":
                bool(
                    recovery.get(
                        "ok"
                    )
                ),

            "operational_mode":
                get_operational_mode(),

            "scheduler_start":
                None,

            "scheduler_stop":
                None,

            "status":
                "STARTING",
        }

        if not recovery.get(
            "ok"
        ):

            state[
                "status"
            ] = "BLOCKED_RECOVERY"

            _save_state(
                state
            )

            return {
                "ok": False,
                "started": False,
                "reason":
                    "RESTART_RECOVERY_FAILED",
                "recovery":
                    recovery,
                "state":
                    state,
            }

        from connectors.multi_source_scheduler import (
            start_multi_source_scheduler,
        )

        scheduler_start = (
            start_multi_source_scheduler()
        )

        state[
            "scheduler_start"
        ] = scheduler_start

        if not scheduler_start.get(
            "ok"
        ):

            state[
                "status"
            ] = "BLOCKED_SCHEDULER"

            _save_state(
                state
            )

            return {
                "ok": False,
                "started": False,
                "reason":
                    "MULTI_SOURCE_SCHEDULER_START_FAILED",
                "scheduler":
                    scheduler_start,
                "state":
                    state,
            }

        state[
            "status"
        ] = "RUNNING"

        _save_state(
            state
        )

        _STARTED = True

        if not _SHUTDOWN_REGISTERED:

            atexit.register(
                shutdown_runtime
            )

            _SHUTDOWN_REGISTERED = True

        return {
            "ok": True,
            "started": True,
            "recovery":
                recovery,
            "scheduler":
                scheduler_start,
            "state":
                state,
        }


def shutdown_runtime():
    """
    Idempotent graceful shutdown.
    """

    global _STARTED

    with _LOCK:

        state = (
            get_runtime_lifecycle_state()
            or {}
        )

        # Another process may have updated this persistent
        # snapshot. Shutdown is still process-local.
        if not _STARTED:

            return {
                "ok": True,
                "shutdown": False,
                "already_stopped": True,
            }

        from connectors.multi_source_scheduler import (
            stop_multi_source_scheduler,
        )

        stop_result = (
            stop_multi_source_scheduler()
        )

        state[
            "process_id"
        ] = os.getpid()

        state[
            "shutdown_at"
        ] = _now()

        state[
            "scheduler_stop"
        ] = stop_result

        state[
            "status"
        ] = (
            "STOPPED"
            if stop_result.get(
                "ok"
            )
            else
            "SHUTDOWN_INCOMPLETE"
        )

        _save_state(
            state
        )

        if stop_result.get(
            "ok"
        ):
            _STARTED = False

        return {
            "ok":
                bool(
                    stop_result.get(
                        "ok"
                    )
                ),

            "shutdown":
                True,

            "scheduler":
                stop_result,

            "state":
                state,
        }
