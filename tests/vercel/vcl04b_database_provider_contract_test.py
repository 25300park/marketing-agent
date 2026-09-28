from pathlib import Path
from tempfile import TemporaryDirectory
from database_provider import (
    SQLITE_LOCAL,
    POSTGRES,
    connect_database,
    resolve_database_provider_config,
)

local = resolve_database_provider_config("local.db", {})
assert local.backend == SQLITE_LOCAL
assert local.parameter_token == "?"
assert local.database_url is None

vercel = resolve_database_provider_config(
    "ignored.db",
    {
        "VERCEL": "1",
        "VERCEL_ENV": "preview",
        "DATABASE_URL": "postgresql://example.invalid/marketing",
    },
)
assert vercel.backend == POSTGRES
assert vercel.sqlite_path is None
assert vercel.parameter_token == "%s"

blocked = False
try:
    resolve_database_provider_config(
        "ignored.db",
        {"VERCEL": "1", "VERCEL_ENV": "preview"},
    )
except RuntimeError:
    blocked = True
assert blocked

with TemporaryDirectory() as tmp:
    cfg = resolve_database_provider_config(Path(tmp) / "provider.db", {})
    conn = connect_database(cfg)
    conn.execute("CREATE TABLE probe(id INTEGER PRIMARY KEY, value TEXT NOT NULL)")
    conn.execute("INSERT INTO probe(value) VALUES (?)", ("ok",))
    conn.commit()
    row = conn.execute("SELECT value FROM probe WHERE id = ?", (1,)).fetchone()
    assert row["value"] == "ok"
    conn.close()

print("VCL04B_LOCAL_SQLITE_PROVIDER_PASS = True")
print("VCL04B_VERCEL_POSTGRES_PROVIDER_RESOLUTION_PASS = True")
print("VCL04B_DATABASE_URL_FAIL_CLOSED_PASS = True")
print("VCL04B_PARAMETER_STYLE_CONTRACT_PASS = True")
print("VCL04B_SQLITE_CONNECTION_COMPATIBILITY_PASS = True")
print("VCL04B_DATABASE_PROVIDER_CONTRACT_TEST = PASS")
