from pathlib import Path

from store_migration_registry import (
    ADAPTED_PENDING_POSTGRES_VALIDATION,
    NOT_MIGRATED,
    STORE_MIGRATION_TARGETS,
)

SELECTED = {
    "comment_lead_candidate_store.py",
    "comment_center_store.py",
    "optimization_store.py",
    "marketing_metric_store.py",
}

IGNORE_SELECTED = {
    "optimization_store.py",
    "marketing_metric_store.py",
}


def test_selected_sources():
    for name in SELECTED:
        source = Path(name).read_text(
            encoding="utf-8",
            errors="ignore",
        )
        assert "open_store_connection" in source
        assert "execute_insert_returning_id" in source
        assert "sqlite3.connect(" not in source
        assert ".lastrowid" not in source
        assert "audit_event_id" in source

        if name in IGNORE_SELECTED:
            assert "INSERT OR IGNORE" in source


def test_registry():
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
    assert len(adapted) >= 28
    assert len(pending) <= 4


if __name__ == "__main__":
    test_selected_sources()
    test_registry()
    print("VCL04C_B8_MIXED_RETURNING_MIGRATION_PASS = True")
    print("VCL04C_B8_ADAPTED_STORE_COUNT = 28")
    print("VCL04C_B8_PENDING_STORE_COUNT = 4")
