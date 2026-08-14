"""
Phase 1-R-5
Production Scheduling Policy
"""

import os


def _read_bool(
    key,
    default=False,
):
    raw = str(
        os.getenv(
            key,
            "true" if default else "false",
        )
    ).strip().lower()

    if raw in {
        "1",
        "true",
        "yes",
        "on",
    }:
        return True

    if raw in {
        "0",
        "false",
        "no",
        "off",
        "",
    }:
        return False

    raise RuntimeError(
        f"{key}_INVALID"
    )


def _read_int(
    key,
    default,
    minimum,
    maximum,
):
    raw = str(
        os.getenv(
            key,
            default,
        )
    ).strip()

    try:
        value = int(raw)

    except Exception:
        raise RuntimeError(
            f"{key}_INVALID"
        )

    if (
        value < minimum
        or
        value > maximum
    ):
        raise RuntimeError(
            f"{key}_INVALID"
        )

    return value


def get_production_schedule_policy():
    return {
        "scheduler_enabled":
            _read_bool(
                "PRODUCTION_SCHEDULER_ENABLED",
                False,
            ),

        "interval_seconds":
            _read_int(
                "PRODUCTION_SCHEDULER_INTERVAL_SECONDS",
                900,
                60,
                86400,
            ),

        "google_sheets_enabled":
            _read_bool(
                "PRODUCTION_GOOGLE_SHEETS_ENABLED",
                True,
            ),

        "rest_api_enabled":
            _read_bool(
                "PRODUCTION_REST_API_ENABLED",
                False,
            ),
    }


def validate_production_schedule_policy():
    policy = (
        get_production_schedule_policy()
    )

    errors = []

    if (
        policy["scheduler_enabled"]
        and
        not (
            policy["google_sheets_enabled"]
            or
            policy["rest_api_enabled"]
        )
    ):
        errors.append(
            "PRODUCTION_SCHEDULER_NO_SOURCE_ENABLED"
        )

    return {
        "ok":
            len(errors) == 0,

        "policy":
            policy,

        "errors":
            errors,
    }
