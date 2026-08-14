"""
Phase 1-P-6
Persistent Per-Source Runtime Guard

Responsibilities:
- Per-source minimum execution interval
- Persistent circuit breaker
- CLOSED / OPEN / HALF_OPEN
- Skip is not a connector/source failure
- No verification / approval authority
"""

import os
import time

from memory_store import memory_store


STATE_PREFIX = (
    "SOURCE_RUNTIME_GUARD:"
)

CIRCUIT_CLOSED = "CLOSED"
CIRCUIT_OPEN = "OPEN"
CIRCUIT_HALF_OPEN = "HALF_OPEN"

ALLOWED_STATES = {
    CIRCUIT_CLOSED,
    CIRCUIT_OPEN,
    CIRCUIT_HALF_OPEN,
}


def _state_key(source_id):
    return (
        STATE_PREFIX
        + str(source_id)
    )


def get_source_runtime_policy():
    return {
        "failure_threshold":
            int(
                os.getenv(
                    "SOURCE_CIRCUIT_FAILURE_THRESHOLD",
                    "3",
                )
            ),

        "open_seconds":
            float(
                os.getenv(
                    "SOURCE_CIRCUIT_OPEN_SECONDS",
                    "300",
                )
            ),

        "minimum_interval_seconds":
            float(
                os.getenv(
                    "SOURCE_MINIMUM_INTERVAL_SECONDS",
                    "10",
                )
            ),
    }


def _default_state(source_id):
    return {
        "source_id":
            str(source_id),

        "circuit_state":
            CIRCUIT_CLOSED,

        "consecutive_failures":
            0,

        "last_attempt_at":
            None,

        "last_success_at":
            None,

        "last_failure_at":
            None,

        "opened_at":
            None,

        "half_open_at":
            None,

        "last_error":
            "",
    }


def _validate_state(
    source_id,
    state,
):
    if not isinstance(
        state,
        dict,
    ):
        return _default_state(
            source_id
        )

    normalized = (
        _default_state(
            source_id
        )
    )

    normalized.update(
        state
    )

    normalized[
        "source_id"
    ] = str(
        source_id
    )

    if (
        normalized.get(
            "circuit_state"
        )
        not in ALLOWED_STATES
    ):
        normalized[
            "circuit_state"
        ] = CIRCUIT_CLOSED

    try:
        normalized[
            "consecutive_failures"
        ] = max(
            0,
            int(
                normalized.get(
                    "consecutive_failures",
                    0,
                )
            ),
        )

    except Exception:
        normalized[
            "consecutive_failures"
        ] = 0

    return normalized


def get_source_runtime_state(
    source_id,
):
    source_id = str(
        source_id or ""
    ).strip()

    if not source_id:
        raise ValueError(
            "SOURCE_ID_REQUIRED"
        )

    persisted = (
        memory_store.get_state(
            _state_key(
                source_id
            ),
            default=None,
        )
    )

    if persisted is None:
        state = _default_state(
            source_id
        )

        memory_store.set_state(
            _state_key(
                source_id
            ),
            state,
        )

        return state

    return _validate_state(
        source_id,
        persisted,
    )


def _save_state(state):
    memory_store.set_state(
        _state_key(
            state[
                "source_id"
            ]
        ),
        state,
    )


def reset_source_runtime_state(
    source_id,
):
    state = _default_state(
        source_id
    )

    _save_state(
        state
    )

    return state


def check_source_runtime_permission(
    source_id,
    now=None,
):
    """
    Read/evaluate the persistent guard.

    Allowed:
      CLOSED and rate interval satisfied
      OPEN expiry -> HALF_OPEN probe

    Blocked:
      OPEN before expiry
      rate limit interval not satisfied
    """

    source_id = str(
        source_id
    )

    current_time = (
        float(now)
        if now is not None
        else time.time()
    )

    policy = (
        get_source_runtime_policy()
    )

    state = (
        get_source_runtime_state(
            source_id
        )
    )

    circuit = state[
        "circuit_state"
    ]

    # -----------------------------------------
    # OPEN
    # -----------------------------------------

    if circuit == CIRCUIT_OPEN:

        opened_at = float(
            state.get(
                "opened_at"
            )
            or 0
        )

        retry_at = (
            opened_at
            +
            policy[
                "open_seconds"
            ]
        )

        if current_time < retry_at:

            return {
                "allowed":
                    False,

                "skipped":
                    True,

                "reason":
                    "SOURCE_CIRCUIT_OPEN",

                "source_id":
                    source_id,

                "circuit_state":
                    CIRCUIT_OPEN,

                "retry_after_seconds":
                    max(
                        0,
                        retry_at
                        - current_time,
                    ),
            }

        # OPEN timeout expired:
        # exactly one recovery probe in the normal
        # single-runner scheduler path.
        state[
            "circuit_state"
        ] = CIRCUIT_HALF_OPEN

        state[
            "half_open_at"
        ] = current_time

        state[
            "last_attempt_at"
        ] = current_time

        _save_state(
            state
        )

        return {
            "allowed":
                True,

            "skipped":
                False,

            "reason":
                "SOURCE_HALF_OPEN_PROBE",

            "source_id":
                source_id,

            "circuit_state":
                CIRCUIT_HALF_OPEN,
        }


    # -----------------------------------------
    # Rate limit for CLOSED state
    # -----------------------------------------

    last_attempt = state.get(
        "last_attempt_at"
    )

    if last_attempt is not None:

        elapsed = (
            current_time
            -
            float(
                last_attempt
            )
        )

        minimum_interval = (
            policy[
                "minimum_interval_seconds"
            ]
        )

        if elapsed < minimum_interval:

            return {
                "allowed":
                    False,

                "skipped":
                    True,

                "reason":
                    "SOURCE_RATE_LIMITED",

                "source_id":
                    source_id,

                "circuit_state":
                    circuit,

                "retry_after_seconds":
                    max(
                        0,
                        minimum_interval
                        - elapsed,
                    ),
            }


    state[
        "last_attempt_at"
    ] = current_time

    _save_state(
        state
    )

    return {
        "allowed":
            True,

        "skipped":
            False,

        "reason":
            "SOURCE_EXECUTION_ALLOWED",

        "source_id":
            source_id,

        "circuit_state":
            circuit,
    }


def record_runtime_source_success(
    source_id,
    now=None,
):
    current_time = (
        float(now)
        if now is not None
        else time.time()
    )

    state = (
        get_source_runtime_state(
            source_id
        )
    )

    state[
        "circuit_state"
    ] = CIRCUIT_CLOSED

    state[
        "consecutive_failures"
    ] = 0

    state[
        "last_success_at"
    ] = current_time

    state[
        "opened_at"
    ] = None

    state[
        "half_open_at"
    ] = None

    state[
        "last_error"
    ] = ""

    _save_state(
        state
    )

    return state


def record_runtime_source_failure(
    source_id,
    error="",
    now=None,
):
    current_time = (
        float(now)
        if now is not None
        else time.time()
    )

    policy = (
        get_source_runtime_policy()
    )

    state = (
        get_source_runtime_state(
            source_id
        )
    )

    was_half_open = (
        state[
            "circuit_state"
        ]
        == CIRCUIT_HALF_OPEN
    )

    state[
        "consecutive_failures"
    ] += 1

    state[
        "last_failure_at"
    ] = current_time

    state[
        "last_error"
    ] = str(
        error or ""
    )

    if (
        was_half_open
        or
        state[
            "consecutive_failures"
        ]
        >=
        policy[
            "failure_threshold"
        ]
    ):

        state[
            "circuit_state"
        ] = CIRCUIT_OPEN

        state[
            "opened_at"
        ] = current_time

        state[
            "half_open_at"
        ] = None

    else:

        state[
            "circuit_state"
        ] = CIRCUIT_CLOSED

    _save_state(
        state
    )

    return state
