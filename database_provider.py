from __future__ import annotations

from dataclasses import dataclass
import importlib
import os
import sqlite3
from pathlib import Path
from typing import Any, Mapping

from hosting_runtime import build_hosting_runtime_state, require_vercel_database_ready

SQLITE_LOCAL = "SQLITE_LOCAL"
POSTGRES = "POSTGRES"


@dataclass(frozen=True)
class DatabaseProviderConfig:
    backend: str
    sqlite_path: str | None
    database_url: str | None
    parameter_token: str

    @property
    def is_sqlite(self) -> bool:
        return self.backend == SQLITE_LOCAL

    @property
    def is_postgres(self) -> bool:
        return self.backend == POSTGRES


def resolve_database_provider_config(
    sqlite_path: str | Path,
    environ: Mapping[str, str] | None = None,
) -> DatabaseProviderConfig:
    state = build_hosting_runtime_state(environ)

    if state.is_vercel:
        require_vercel_database_ready(environ)
        env = os.environ if environ is None else environ
        database_url = str(env.get("DATABASE_URL", "")).strip()
        if not database_url:
            raise RuntimeError("POSTGRES_DATABASE_URL_REQUIRED")
        return DatabaseProviderConfig(
            backend=POSTGRES,
            sqlite_path=None,
            database_url=database_url,
            parameter_token="%s",
        )

    return DatabaseProviderConfig(
        backend=SQLITE_LOCAL,
        sqlite_path=str(sqlite_path),
        database_url=None,
        parameter_token="?",
    )


def connect_sqlite(config: DatabaseProviderConfig, **kwargs: Any) -> sqlite3.Connection:
    if not config.is_sqlite:
        raise RuntimeError("SQLITE_CONNECT_REQUESTED_FOR_NON_SQLITE_BACKEND")
    if not config.sqlite_path:
        raise RuntimeError("SQLITE_PATH_REQUIRED")
    conn = sqlite3.connect(config.sqlite_path, **kwargs)
    conn.row_factory = sqlite3.Row
    return conn


def load_postgres_driver() -> Any:
    try:
        return importlib.import_module("psycopg")
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "POSTGRES_DRIVER_NOT_INSTALLED:INSTALL_PSYCOPG_BINARY_DEPENDENCY"
        ) from exc


def connect_postgres(config: DatabaseProviderConfig, **kwargs: Any) -> Any:
    if not config.is_postgres:
        raise RuntimeError("POSTGRES_CONNECT_REQUESTED_FOR_NON_POSTGRES_BACKEND")
    if not config.database_url:
        raise RuntimeError("POSTGRES_DATABASE_URL_REQUIRED")
    return load_postgres_driver().connect(config.database_url, **kwargs)


def connect_database(config: DatabaseProviderConfig, **kwargs: Any) -> Any:
    if config.is_sqlite:
        return connect_sqlite(config, **kwargs)
    if config.is_postgres:
        return connect_postgres(config, **kwargs)
    raise RuntimeError(f"UNSUPPORTED_DATABASE_BACKEND:{config.backend}")
