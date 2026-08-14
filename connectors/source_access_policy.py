"""
Phase 1-R-4
Source Credential / Access Policy
"""

import os
from pathlib import Path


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


def validate_google_sheets_access(
    config,
):
    errors = []

    access_mode = str(
        os.getenv(
            "GOOGLE_SHEETS_ACCESS_MODE",
            "READ_ONLY",
        )
    ).strip().upper()

    if access_mode != "READ_ONLY":
        errors.append(
            "GOOGLE_SHEETS_WRITE_ACCESS_BLOCKED"
        )

    credential_path = str(
        config.get(
            "service_account_file",
            config.get(
                "credentials_file",
                "",
            ),
        )
    ).strip()

    if not credential_path:
        errors.append(
            "GOOGLE_SERVICE_ACCOUNT_FILE_REQUIRED"
        )

    elif not Path(
        credential_path
    ).exists():
        errors.append(
            "GOOGLE_SERVICE_ACCOUNT_FILE_NOT_FOUND"
        )

    return {
        "ok":
            len(errors) == 0,

        "access_mode":
            access_mode,

        "credential_file_present":
            bool(
                credential_path
            ),

        "errors":
            errors,
    }


def validate_rest_api_access(
    config,
    production_enabled=False,
):
    errors = []

    auth_type = str(
        config.get(
            "auth_type",
            "NONE",
        )
    ).strip().upper()

    allowed = {
        item.strip().upper()
        for item in str(
            os.getenv(
                "REST_API_ALLOWED_AUTH_TYPES",
                "NONE,BEARER",
            )
        ).split(",")
        if item.strip()
    }

    if auth_type not in allowed:
        errors.append(
            "REST_API_AUTH_TYPE_NOT_ALLOWED"
        )

    require_auth = (
        _read_bool(
            "REST_API_REQUIRE_AUTH_IN_PRODUCTION",
            True,
        )
    )

    token = str(
        config.get(
            "token",
            "",
        )
    ).strip()

    if (
        production_enabled
        and
        require_auth
        and
        auth_type == "NONE"
    ):
        errors.append(
            "REST_PRODUCTION_AUTH_REQUIRED"
        )

    if (
        auth_type == "BEARER"
        and
        not token
    ):
        errors.append(
            "REST_BEARER_TOKEN_REQUIRED"
        )

    return {
        "ok":
            len(errors) == 0,

        "auth_type":
            auth_type,

        "production_enabled":
            bool(
                production_enabled
            ),

        "allowed_auth_types":
            sorted(
                allowed
            ),

        "errors":
            errors,
    }
