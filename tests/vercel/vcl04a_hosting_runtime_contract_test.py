from hosting_runtime import (
    LOCAL_PROFILE,
    VERCEL_WEB_PROFILE,
    background_runtime_allowed,
    build_hosting_runtime_state,
    is_vercel_runtime,
    require_vercel_database_ready,
    sqlite_write_allowed,
)


local = build_hosting_runtime_state(
    {}
)

assert local.profile == LOCAL_PROFILE
assert local.is_vercel is False
assert local.database_backend == "SQLITE_LOCAL"
assert local.database_ready is True
assert local.background_runtime_allowed is True
assert local.local_supervisor_allowed is True
assert local.local_waitress_allowed is True
assert local.sqlite_write_allowed is True

vercel_blocked = build_hosting_runtime_state(
    {
        "VERCEL": "1",
        "VERCEL_ENV": "preview",
    }
)

assert (
    vercel_blocked.profile
    == VERCEL_WEB_PROFILE
)
assert vercel_blocked.is_vercel is True
assert (
    vercel_blocked.database_backend
    == "BLOCKED_NO_DATABASE_URL"
)
assert (
    vercel_blocked.database_ready
    is False
)
assert (
    vercel_blocked.background_runtime_allowed
    is False
)
assert (
    vercel_blocked.local_supervisor_allowed
    is False
)
assert (
    vercel_blocked.local_waitress_allowed
    is False
)
assert (
    vercel_blocked.sqlite_write_allowed
    is False
)

vercel_ready = build_hosting_runtime_state(
    {
        "VERCEL": "1",
        "VERCEL_ENV": "preview",
        "DATABASE_URL":
            "postgresql://example.invalid/db",
    }
)

assert vercel_ready.is_vercel is True
assert (
    vercel_ready.database_backend
    == "POSTGRES"
)
assert vercel_ready.database_ready is True
assert (
    vercel_ready.background_runtime_allowed
    is False
)
assert (
    vercel_ready.sqlite_write_allowed
    is False
)

assert is_vercel_runtime(
    {"VERCEL": "1"}
) is True

assert is_vercel_runtime(
    {"VERCEL_ENV": "production"}
) is True

assert background_runtime_allowed(
    {"VERCEL": "1"}
) is False

assert sqlite_write_allowed(
    {"VERCEL": "1"}
) is False

blocked = False

try:
    require_vercel_database_ready(
        {"VERCEL": "1"}
    )
except RuntimeError as exc:
    blocked = (
        str(exc)
        == "VERCEL_DATABASE_NOT_READY:"
        "DATABASE_URL_REQUIRED"
    )

assert blocked is True

require_vercel_database_ready(
    {
        "VERCEL": "1",
        "DATABASE_URL":
            "postgresql://example.invalid/db",
    }
)

print(
    "VCL04A_LOCAL_RUNTIME_COMPATIBILITY_PASS = True"
)
print(
    "VCL04A_VERCEL_PROFILE_DETECTION_PASS = True"
)
print(
    "VCL04A_VERCEL_BACKGROUND_FAIL_CLOSED_PASS = True"
)
print(
    "VCL04A_VERCEL_SQLITE_WRITE_FAIL_CLOSED_PASS = True"
)
print(
    "VCL04A_VERCEL_DATABASE_URL_GATE_PASS = True"
)
print(
    "VCL04A_HOSTING_RUNTIME_CONTRACT_TEST = PASS"
)
