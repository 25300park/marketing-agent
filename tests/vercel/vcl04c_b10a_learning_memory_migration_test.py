from pathlib import Path
import sqlite3

from database_sql import list_tables_like
from store_migration_registry import (
    ADAPTED_PENDING_POSTGRES_VALIDATION,
    NOT_MIGRATED,
    STORE_MIGRATION_TARGETS,
)

SELECTED = {
    "learning_memory_store.py",
}


class FakePostgresConnection:
    backend = "POSTGRESQL"

    def __init__(self):
        self.sql = None
        self.parameters = None

    def execute(self, sql, parameters=()):
        self.sql = " ".join(sql.split())
        self.parameters = tuple(parameters)
        return self

    def fetchall(self):
        return [
            ("marketing_learning_records",),
            ("marketing_learning_events",),
        ]


def test_sqlite_table_list_semantics():
    connection = sqlite3.connect(":memory:")

    try:
        connection.execute(
            "CREATE TABLE marketing_learning_records (id INTEGER)"
        )
        connection.execute(
            "CREATE TABLE marketing_learning_events (id INTEGER)"
        )
        connection.execute(
            "CREATE TABLE unrelated_table (id INTEGER)"
        )

        names = list_tables_like(
            connection,
            "marketing_learning_%",
        )

        assert names == {
            "marketing_learning_records",
            "marketing_learning_events",
        }
    finally:
        connection.close()


def test_postgres_table_list_sql():
    connection = FakePostgresConnection()

    names = list_tables_like(
        connection,
        "marketing_learning_%",
    )

    assert names == {
        "marketing_learning_records",
        "marketing_learning_events",
    }

    assert "information_schema.tables" in connection.sql
    assert "current_schema()" in connection.sql
    assert "table_name LIKE ?" in connection.sql
    assert connection.parameters == (
        "marketing_learning_%",
    )


def test_selected_source():
    source = Path(
        "learning_memory_store.py"
    ).read_text(
        encoding="utf-8",
        errors="ignore",
    )

    assert "open_store_connection" in source
    assert "list_tables_like" in source
    assert "sqlite3.connect(" not in source
    assert "sqlite_master" not in source
    assert ".lastrowid" not in source
    assert "PRAGMA" not in source.upper()
    assert "BEGIN IMMEDIATE" not in source.upper()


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
    assert len(adapted) == 31
    assert pending == {
        "memory_store.py",
    }


if __name__ == "__main__":
    test_sqlite_table_list_semantics()
    test_postgres_table_list_sql()
    test_selected_source()
    test_registry_counts()

    print("VCL04C_B10A_SQLITE_TABLE_LIST_PASS = True")
    print("VCL04C_B10A_POSTGRES_TABLE_LIST_PASS = True")
    print("VCL04C_B10A_LEARNING_MEMORY_MIGRATION_PASS = True")
    print("VCL04C_B10A_ADAPTED_STORE_COUNT = 31")
    print("VCL04C_B10A_PENDING_STORE_COUNT = 1")
    print("VCL04C_B10A_PENDING_STORE = memory_store.py")
