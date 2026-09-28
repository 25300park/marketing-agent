from __future__ import annotations

from dataclasses import dataclass
import os
from typing import Mapping


LOCAL_PROFILE = "LOCAL_PRODUCTION"
VERCEL_WEB_PROFILE = "VERCEL_WEB"


@dataclass(frozen=True)
class HostingRuntimeState:
    profile: str
    is_vercel: bool
    database_backend: str
    database_ready: bool
    background_runtime_allowed: bool
    local_supervisor_allowed: bool
    local_waitress_allowed: bool
    sqlite_write_allowed: bool


def _env(
    environ: Mapping[str, str] | None = None,
) -> Mapping[str, str]:
    return os.environ if environ is None else environ


def is_vercel_runtime(
    environ: Mapping[str, str] | None = None,
) -> bool:
    env = _env(environ)

    if str(env.get("VERCEL", "")).strip() == "1":
        return True

    return bool(
        str(
            env.get(
                "VERCEL_ENV",
                "",
            )
        ).strip()
    )


def resolve_database_backend(
    environ: Mapping[str, str] | None = None,
) -> str:
    env = _env(environ)

    if is_vercel_runtime(env):
        if str(
            env.get(
                "DATABASE_URL",
                "",
            )
        ).strip():
            return "POSTGRES"

        return "BLOCKED_NO_DATABASE_URL"

    return "SQLITE_LOCAL"


def build_hosting_runtime_state(
    environ: Mapping[str, str] | None = None,
) -> HostingRuntimeState:
    env = _env(environ)
    vercel = is_vercel_runtime(env)
    database_backend = resolve_database_backend(env)

    if vercel:
        return HostingRuntimeState(
            profile=VERCEL_WEB_PROFILE,
            is_vercel=True,
            database_backend=database_backend,
            database_ready=(
                database_backend
                == "POSTGRES"
            ),
            background_runtime_allowed=False,
            local_supervisor_allowed=False,
            local_waitress_allowed=False,
            sqlite_write_allowed=False,
        )

    return HostingRuntimeState(
        profile=LOCAL_PROFILE,
        is_vercel=False,
        database_backend="SQLITE_LOCAL",
        database_ready=True,
        background_runtime_allowed=True,
        local_supervisor_allowed=True,
        local_waitress_allowed=True,
        sqlite_write_allowed=True,
    )


def require_vercel_database_ready(
    environ: Mapping[str, str] | None = None,
) -> None:
    state = build_hosting_runtime_state(
        environ
    )

    if (
        state.is_vercel
        and not state.database_ready
    ):
        raise RuntimeError(
            "VERCEL_DATABASE_NOT_READY:"
            "DATABASE_URL_REQUIRED"
        )


def background_runtime_allowed(
    environ: Mapping[str, str] | None = None,
) -> bool:
    return build_hosting_runtime_state(
        environ
    ).background_runtime_allowed


def sqlite_write_allowed(
    environ: Mapping[str, str] | None = None,
) -> bool:
    return build_hosting_runtime_state(
        environ
    ).sqlite_write_allowed
