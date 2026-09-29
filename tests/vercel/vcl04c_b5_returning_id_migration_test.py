from __future__ import annotations

import sqlite3
from pathlib import Path

from database_provider import DatabaseProviderConfig, POSTGRES
from database_sql import execute_insert_returning_id
from store_migration_registry import (
    ADAPTED_PENDING_POSTGRES_VALIDATION,
    NOT_MIGRATED,
    STORE_MIGRATION_TARGETS,
)

SELECTED = {
    "campaign_performance_store.py",
    "cross_channel_intelligence_store.py",
    "intelligence_dashboard_store.py",
    "recommendation_store.py",
}


def test_sqlite_lastrowid_compatibility():
    connection = sqlite3.connect(":memory:")
    try:
        connection.execute(
            "CREATE TABLE probe("
            "id INTEGER PRIMARY KEY AUTOINCREMENT,"
            "payload TEXT NOT NULL)"
        )
        first = execute_insert_returning_id(
            connection,
            "INSERT INTO probe(payload) VALUES (?)",
            ("one",),
            "id",
        )
        second = execute_insert_returning_id(
            connection,
            "INSERT INTO probe(payload) VALUES (?)",
            ("two",),
            "id",
        )
        assert (first, second) == (1, 2)
    finally:
        connection.close()


class FakeRow:
    def __init__(self, value):
        self.value = value

    def __getitem__(self, key):
        if key in (0, "audit_event_id"):
            return self.value
        raise KeyError(key)


class FakeCursor:
    def __init__(self, value):
        self.value = value

    def fetchone(self):
        return FakeRow(self.value)


class FakePostgresConnection:
    def __init__(self):
        self.config = DatabaseProviderConfig(
            backend=POSTGRES,
            sqlite_path=None,
            database_url="postgresql://example.invalid/marketing",
            parameter_token="%s",
        )
        self.statement = None
        self.parameters = None

    def execute(self, statement, parameters=()):
        self.statement = statement
        self.parameters = parameters
        return FakeCursor(41)


def test_postgres_returning_identity():
    connection = FakePostgresConnection()

    value = execute_insert_returning_id(
        connection,
        "INSERT INTO audit(payload) VALUES (?)",
        ("x",),
        "audit_event_id",
    )

    assert value == 41
    assert connection.statement.endswith(
        "RETURNING audit_event_id"
    )
    assert connection.parameters == ("x",)


def test_selected_sources_are_provider_aware():
    for name in SELECTED:
        source = Path(name).read_text(
            encoding="utf-8",
            errors="ignore",
        )
        assert "open_store_connection" in source
        assert "sqlite3.connect(" not in source

    for name in {
        "campaign_performance_store.py",
        "intelligence_dashboard_store.py",
        "recommendation_store.py",
    }:
        source = Path(name).read_text(
            encoding="utf-8",
            errors="ignore",
        )
        assert "execute_insert_returning_id(" in source
        assert ".lastrowid" not in source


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
    assert len(adapted) >= 16
    assert len(pending) <= 16


if __name__ == "__main__":
    test_sqlite_lastrowid_compatibility()
    test_postgres_returning_identity()
    test_selected_sources_are_provider_aware()
    test_registry_counts()
    print("VCL04C_B5_RETURNING_ID_MIGRATION_PASS = True")
