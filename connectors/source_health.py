"""
Phase 1-O-2
Persistent Source Health / Failure Isolation

Rules:
- Health is tracked independently per source.
- One source failure must not disable another source.
- Latest health state is persisted in runtime_state.
- Process restart restores the last persisted state.
- Health state has no verification / approval authority.
"""

from copy import deepcopy
from datetime import datetime, timezone
import threading

from memory_store import memory_store


_LOCK = threading.RLock()

_SOURCE_HEALTH = {}

_STATE_PREFIX = (
    "SOURCE_HEALTH:"
)


def _now():
    return datetime.now(
        timezone.utc
    ).isoformat()


def _state_key(
    source_id,
):
    return (
        _STATE_PREFIX
        + str(
            source_id
        )
    )


def _create_default_state(
    source_id,
):
    return {
        "source_id":
            source_id,
        "status":
            "UNKNOWN",
        "enabled":
            True,
        "success_count":
            0,
        "failure_count":
            0,
        "consecutive_failures":
            0,
        "last_success_at":
            None,
        "last_failure_at":
            None,
        "last_error":
            "",
        "updated_at":
            _now(),
    }


def _validate_restored_state(
    source_id,
    state,
):
    if not isinstance(
        state,
        dict
    ):
        return None

    if (
        str(
            state.get(
                "source_id",
                ""
            )
        ).strip()
        != source_id
    ):
        return None

    allowed_statuses = {
        "UNKNOWN",
        "HEALTHY",
        "DEGRADED",
        "DISABLED",
    }

    if (
        state.get(
            "status"
        )
        not in allowed_statuses
    ):
        return None

    try:
        normalized = {
            "source_id":
                source_id,
            "status":
                state.get(
                    "status",
                    "UNKNOWN",
                ),
            "enabled":
                bool(
                    state.get(
                        "enabled",
                        True,
                    )
                ),
            "success_count":
                int(
                    state.get(
                        "success_count",
                        0,
                    )
                ),
            "failure_count":
                int(
                    state.get(
                        "failure_count",
                        0,
                    )
                ),
            "consecutive_failures":
                int(
                    state.get(
                        "consecutive_failures",
                        0,
                    )
                ),
            "last_success_at":
                state.get(
                    "last_success_at"
                ),
            "last_failure_at":
                state.get(
                    "last_failure_at"
                ),
            "last_error":
                str(
                    state.get(
                        "last_error",
                        ""
                    )
                ),
            "updated_at":
                state.get(
                    "updated_at"
                )
                or _now(),
        }

    except Exception:
        return None

    if (
        normalized[
            "success_count"
        ] < 0
        or
        normalized[
            "failure_count"
        ] < 0
        or
        normalized[
            "consecutive_failures"
        ] < 0
    ):
        return None

    return normalized


def _persist_state(
    state,
):
    memory_store.set_state(
        _state_key(
            state[
                "source_id"
            ]
        ),
        state,
    )


def _restore_state(
    source_id,
):
    persisted = (
        memory_store.get_state(
            _state_key(
                source_id
            ),
            default=None,
        )
    )

    return (
        _validate_restored_state(
            source_id,
            persisted,
        )
    )


def register_source_health(
    source_id,
):
    source_id = str(
        source_id or ""
    ).strip()

    if not source_id:
        raise ValueError(
            "SOURCE_ID_REQUIRED"
        )

    with _LOCK:

        if (
            source_id
            not in _SOURCE_HEALTH
        ):
            restored = (
                _restore_state(
                    source_id
                )
            )

            if restored is not None:
                _SOURCE_HEALTH[
                    source_id
                ] = restored

            else:
                state = (
                    _create_default_state(
                        source_id
                    )
                )

                _SOURCE_HEALTH[
                    source_id
                ] = state

                _persist_state(
                    state
                )

        return deepcopy(
            _SOURCE_HEALTH[
                source_id
            ]
        )


def record_source_success(
    source_id,
):
    register_source_health(
        source_id
    )

    with _LOCK:
        state = _SOURCE_HEALTH[
            source_id
        ]

        state[
            "status"
        ] = "HEALTHY"

        state[
            "success_count"
        ] += 1

        state[
            "consecutive_failures"
        ] = 0

        state[
            "last_success_at"
        ] = _now()

        state[
            "last_error"
        ] = ""

        state[
            "updated_at"
        ] = _now()

        _persist_state(
            state
        )

        return deepcopy(
            state
        )


def record_source_failure(
    source_id,
    error,
):
    register_source_health(
        source_id
    )

    with _LOCK:
        state = _SOURCE_HEALTH[
            source_id
        ]

        state[
            "status"
        ] = "DEGRADED"

        state[
            "failure_count"
        ] += 1

        state[
            "consecutive_failures"
        ] += 1

        state[
            "last_failure_at"
        ] = _now()

        state[
            "last_error"
        ] = str(
            error or ""
        )

        state[
            "updated_at"
        ] = _now()

        _persist_state(
            state
        )

        return deepcopy(
            state
        )


def set_source_health_enabled(
    source_id,
    enabled,
):
    register_source_health(
        source_id
    )

    with _LOCK:
        state = _SOURCE_HEALTH[
            source_id
        ]

        state[
            "enabled"
        ] = bool(
            enabled
        )

        if not state[
            "enabled"
        ]:
            state[
                "status"
            ] = "DISABLED"

        elif (
            state[
                "status"
            ]
            == "DISABLED"
        ):
            state[
                "status"
            ] = "UNKNOWN"

        state[
            "updated_at"
        ] = _now()

        _persist_state(
            state
        )

        return deepcopy(
            state
        )


def get_source_health(
    source_id,
):
    return register_source_health(
        source_id
    )


def list_source_health():
    with _LOCK:
        return [
            deepcopy(
                value
            )
            for value
            in _SOURCE_HEALTH.values()
        ]


def reset_source_health():
    """
    Test/runtime memory reset only.

    Persistent runtime_state is intentionally preserved.
    A subsequent register/get restores persisted state.
    """

    with _LOCK:
        _SOURCE_HEALTH.clear()

    return True
