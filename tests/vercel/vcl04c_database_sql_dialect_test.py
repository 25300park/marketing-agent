from pathlib import Path
from tempfile import TemporaryDirectory

from database_provider import (
    DatabaseProviderConfig,
    POSTGRES,
    SQLITE_LOCAL,
    resolve_database_provider_config,
)
from database_sql import (
    StoreDatabaseSession,
    convert_qmark_sql,
    dialect_for,
)


sqlite_config = DatabaseProviderConfig(
    backend=SQLITE_LOCAL,
    sqlite_path="local.db",
    database_url=None,
    parameter_token="?",
)

postgres_config = DatabaseProviderConfig(
    backend=POSTGRES,
    sqlite_path=None,
    database_url="postgresql://example.invalid/db",
    parameter_token="%s",
)

assert dialect_for(sqlite_config).is_sqlite is True
assert dialect_for(postgres_config).is_postgres is True

sql = (
    "SELECT * FROM probe "
    "WHERE a = ? AND literal = '?' AND quoted = \"?\" AND b = ?"
)

converted = convert_qmark_sql(
    sql,
    postgres_config,
)

assert converted == (
    "SELECT * FROM probe "
    "WHERE a = %s AND literal = '?' AND quoted = \"?\" AND b = %s"
)

assert convert_qmark_sql(
    sql,
    sqlite_config,
) == sql

with TemporaryDirectory() as tmp:
    config = resolve_database_provider_config(
        Path(tmp) / "dialect.db",
        {},
    )

    with StoreDatabaseSession(config) as session:
        session.execute(
            "CREATE TABLE probe("
            "id INTEGER PRIMARY KEY, "
            "value TEXT NOT NULL)"
        )
        session.execute(
            "INSERT INTO probe(value) VALUES (?)",
            ("first",),
        )
        session.executemany(
            "INSERT INTO probe(value) VALUES (?)",
            [
                ("second",),
                ("third",),
            ],
        )

    with StoreDatabaseSession(config) as session:
        rows = session.execute(
            "SELECT value FROM probe ORDER BY id"
        ).fetchall()

    assert [
        row["value"]
        for row in rows
    ] == [
        "first",
        "second",
        "third",
    ]

print("VCL04C_SQLITE_DIALECT_PASS = True")
print("VCL04C_POSTGRES_PARAMETER_TRANSLATION_PASS = True")
print("VCL04C_QUOTED_QMARK_PRESERVATION_PASS = True")
print("VCL04C_STORE_SESSION_SQLITE_CRUD_PASS = True")
print("VCL04C_DATABASE_SQL_DIALECT_TEST = PASS")
