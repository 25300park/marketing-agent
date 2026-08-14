"""
Phase 1-Q-9
Production Security Hardening
"""

import os


def _read_bool(
    key,
    default=False,
):
    raw = str(
        os.getenv(
            key,
            "true"
            if default
            else "false",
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
    }:
        return False

    raise RuntimeError(
        f"{key}_INVALID"
    )


def get_security_policy():
    return {
        "headers_enabled":
            _read_bool(
                "SECURITY_HEADERS_ENABLED",
                True,
            ),

        "production_error_detail_enabled":
            _read_bool(
                "PRODUCTION_ERROR_DETAIL_ENABLED",
                False,
            ),
    }


def apply_security_headers(
    response,
):
    policy = (
        get_security_policy()
    )

    if not policy[
        "headers_enabled"
    ]:
        return response

    response.headers[
        "X-Content-Type-Options"
    ] = "nosniff"

    response.headers[
        "X-Frame-Options"
    ] = "DENY"

    response.headers[
        "Referrer-Policy"
    ] = "no-referrer"

    response.headers[
        "Permissions-Policy"
    ] = (
        "camera=(), "
        "microphone=(), "
        "geolocation=()"
    )

    response.headers[
        "Cache-Control"
    ] = (
        "no-store"
    )

    return response
