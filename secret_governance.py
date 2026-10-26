"""
Phase 1-Q-3
Environment / Secret Governance
"""

import os
from pathlib import Path


SECRET_KEYS = {
    "GEMINI_API_KEY",
    "OPENAI_API_KEY",
    "WP_APP_PASSWORD",
    "META_ACCESS_TOKEN",
    "TELEGRAM_BOT_TOKEN",
    "REST_API_TOKEN",
}


SENSITIVE_PATH_KEYS = {
    "GOOGLE_SERVICE_ACCOUNT_FILE",
}


def get_secret_governance_report():
    report = {
        "ok": True,
        "missing_secret_keys": [],
        "missing_sensitive_files": [],
        "unsafe_secret_files": [],
    }

    for key in SECRET_KEYS:
        value = str(
            os.getenv(
                key,
                ""
            )
        ).strip()

        # Optional integrations may legitimately be unset.
        # Therefore this is informational only.
        if not value:
            report[
                "missing_secret_keys"
            ].append(
                key
            )

    for key in SENSITIVE_PATH_KEYS:
        value = str(
            os.getenv(
                key,
                ""
            )
        ).strip()

        if not value:
            continue

        path = Path(
            value
        )

        if not path.exists():
            report[
                "missing_sensitive_files"
            ].append(
                {
                    "key": key,
                    "path": value,
                }
            )

            report["ok"] = False

    dangerous_files = [
        Path(".env"),
    ]

    for path in dangerous_files:
        if (
            path.exists()
            and
            path.is_dir()
        ):
            report[
                "unsafe_secret_files"
            ].append(
                str(path)
            )

            report["ok"] = False

    return report
