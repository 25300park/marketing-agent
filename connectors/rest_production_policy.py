"""
Phase 1-R-3
REST/API Production Source Policy
"""

import os
from urllib.parse import urlparse


LOCAL_HOSTS = {
    "127.0.0.1",
    "localhost",
    "::1",
}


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
        "",
    }:
        return False

    raise RuntimeError(
        f"{key}_INVALID"
    )


def validate_rest_production_source(
    config,
):
    enabled = _read_bool(
        "REST_API_PRODUCTION_ENABLED",
        False,
    )

    base_url = str(
        config.get(
            "base_url",
            ""
        )
    ).strip()

    parsed = urlparse(
        base_url
    )

    host = str(
        parsed.hostname
        or ""
    ).lower()

    errors = []

    if enabled:

        if not base_url:
            errors.append(
                "REST_PRODUCTION_BASE_URL_REQUIRED"
            )

        if parsed.scheme not in {
            "https",
        }:
            errors.append(
                "REST_PRODUCTION_HTTPS_REQUIRED"
            )

        if host in LOCAL_HOSTS:
            errors.append(
                "REST_PRODUCTION_LOCALHOST_BLOCKED"
            )

    return {
        "ok":
            len(errors) == 0,

        "production_enabled":
            enabled,

        "base_url":
            base_url,

        "host":
            host,

        "errors":
            errors,
    }
