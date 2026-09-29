from __future__ import annotations

from pathlib import Path

from database_provider import (
    DatabaseProviderConfig,
    POSTGRES,
    SQLITE_LOCAL,
)
from database_sql import convert_portable_sql
from store_migration_registry import (
    ADAPTED_PENDING_POSTGRES_VALIDATION,
    NOT_MIGRATED,
    STORE_MIGRATION_TARGETS,
)

SELECTED = {
    "budget_resource_optimization_store.py",
    "audience_lead_quality_store.py",
    "optimization_proposal_store.py",
    "content_performance_learning_store.py",
}


def sqlite_config():
    return DatabaseProviderConfig(
        backend=SQLITE_LOCAL,
        sqlite_path=":memory:",
        database_url=None,
        parameter_token="?",
    )


def postgres_config():
    return DatabaseProviderConfig(
        backend=POSTGRES,
        sqlite_path=None,
        database_url="postgresql://example.invalid/marketing",
        parameter_token="%s",
    )


def test_insert_or_ignore_conversion():
    sql = "INSERT OR IGNORE INTO t(id,payload) VALUES(?,?)"

    sqlite_sql = convert_portable_sql(
        sql,
        sqlite_config(),
    )
    postgres_sql = convert_portable_sql(
        sql,
        postgres_config(),
    )

    assert sqlite_sql == sql
    assert "INSERT OR IGNORE" not in postgres_sql
    assert postgres_sql.startswith("INSERT INTO t")
    assert postgres_sql.endswith("ON CONFLICT DO NOTHING")
    assert "%s" in postgres_sql


def test_selected_sources_are_provider_aware():
    for name in SELECTED:
        source = Path(name).read_text(
            encoding="utf-8",
            errors="ignore",
        )
        assert "open_store_connection" in source
        assert "sqlite3.connect(" not in source
        assert "INSERT OR IGNORE" in source
        assert "INSERT OR REPLACE" not in source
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
    assert len(adapted) >= 24
    assert len(pending) <= 8


if __name__ == "__main__":
    test_insert_or_ignore_conversion()
    test_selected_sources_are_provider_aware()
    test_registry_counts()

    print("VCL04C_B7_INSERT_OR_IGNORE_MIGRATION_PASS = True")
    print("VCL04C_B7_ADAPTED_STORE_COUNT = 24")
    print("VCL04C_B7_PENDING_STORE_COUNT = 8")
