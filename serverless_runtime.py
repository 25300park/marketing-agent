"""Vercel/serverless runtime boundary.

This module does not start local processes, sockets, schedulers, or threads.
It only validates that the serverless runtime resolves to PostgreSQL.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from database_sql import resolve_database_provider_config


SERVERLESS_SQLITE_SENTINEL = "__VERCEL_SERVERLESS_SQLITE_FORBIDDEN__.sqlite3"


def require_serverless_postgres(
    environ: Mapping[str, str] | None = None,
) -> Any:
    """Fail closed unless the configured database provider is PostgreSQL."""
    config = resolve_database_provider_config(
        SERVERLESS_SQLITE_SENTINEL,
        environ,
    )

    if not config.is_postgres:
        raise RuntimeError(
            "VERCEL_SERVERLESS_REQUIRES_POSTGRESQL"
        )

    return config
