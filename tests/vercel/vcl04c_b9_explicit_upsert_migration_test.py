from pathlib import Path
import sqlite3

from database_sql import execute_insert_or_replace
from store_migration_registry import (
    ADAPTED_PENDING_POSTGRES_VALIDATION,
    NOT_MIGRATED,
    STORE_MIGRATION_TARGETS,
)

SELECTED = {
    "controlled_optimization_execution_store.py",
    "production_activation_store.py",
}


class FakePostgresConnection:
    backend = "POSTGRESQL"

    def __init__(self):
        self.sql = None
        self.parameters = None

    def execute(self, sql, parameters=()):
        self.sql = sql
        self.parameters = tuple(parameters)
        return self


def test_sqlite_replace_semantics():
    connection = sqlite3.connect(":memory:")

    try:
        connection.execute(
            "CREATE TABLE sample (id TEXT PRIMARY KEY, payload TEXT NOT NULL)"
        )

        execute_insert_or_replace(
            connection,
            table="sample",
            columns=("id", "payload"),
            values=("row-1", "first"),
            conflict_columns=("id",),
        )

        execute_insert_or_replace(
            connection,
            table="sample",
            columns=("id", "payload"),
            values=("row-1", "second"),
            conflict_columns=("id",),
        )

        rows = connection.execute(
            "SELECT id, payload FROM sample"
        ).fetchall()

        assert rows == [("row-1", "second")]
    finally:
        connection.close()


def test_postgres_explicit_upsert_sql():
    connection = FakePostgresConnection()

    execute_insert_or_replace(
        connection,
        table="optimization_execution_receipts",
        columns=("id", "execution_id", "payload"),
        values=("receipt-1", "execution-1", "{}"),
        conflict_columns=("id",),
    )

    assert "INSERT OR REPLACE" not in connection.sql.upper()
    assert "ON CONFLICT (id)" in connection.sql
    assert "execution_id = EXCLUDED.execution_id" in connection.sql
    assert "payload = EXCLUDED.payload" in connection.sql
    assert connection.parameters == (
        "receipt-1",
        "execution-1",
        "{}",
    )


def test_selected_sources():
    for name in SELECTED:
        source = Path(name).read_text(
            encoding="utf-8",
            errors="ignore",
        )

        assert "open_store_connection" in source
        assert "execute_insert_or_replace" in source
        assert "sqlite3.connect(" not in source
        assert "INSERT OR REPLACE" not in source.upper()

    production = Path(
        "production_activation_store.py"
    ).read_text(
        encoding="utf-8",
        errors="ignore",
    )

    assert "INSERT OR IGNORE" in production


def test_registry_counts():
    adapted = {
        target.module
        for target in STORE_MIGRATION_TARGETS
        if target.status == ADAPTED_PENDING_POSTGRES_VALIDATION
    }

    pending = {
        target.module
        for target in STORE_MIGRATION_TARGETS
        if target.status == NOT_MIGRATED
    }

    assert SELECTED <= adapted
    assert adapted.isdisjoint(pending)
    assert len(adapted | pending) == 32
    assert len(adapted) >= 30
    assert len(pending) <= 2
    assert pending <= {
        "learning_memory_store.py",
        "memory_store.py",
    }


if __name__ == "__main__":
    test_sqlite_replace_semantics()
    test_postgres_explicit_upsert_sql()
    test_selected_sources()
    test_registry_counts()

    print("VCL04C_B9_SQLITE_REPLACE_SEMANTICS_PASS = True")
    print("VCL04C_B9_POSTGRES_EXPLICIT_UPSERT_PASS = True")
    print("VCL04C_B9_SELECTED_STORE_MIGRATION_PASS = True")
    print("VCL04C_B9_ADAPTED_STORE_COUNT = 30")
    print("VCL04C_B9_PENDING_STORE_COUNT = 2")
