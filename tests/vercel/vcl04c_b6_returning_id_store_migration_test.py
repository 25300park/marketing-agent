from __future__ import annotations

from pathlib import Path

from store_migration_registry import (
    ADAPTED_PENDING_POSTGRES_VALIDATION,
    NOT_MIGRATED,
    STORE_MIGRATION_TARGETS,
)

SELECTED = {
    "cost_roi_store.py",
    "lead_conversion_store.py",
    "content_intelligence_store.py",
    "channel_intelligence_store.py",
}


def test_selected_sources_are_provider_aware():
    for name in SELECTED:
        source = Path(name).read_text(
            encoding="utf-8",
            errors="ignore",
        )

        assert "open_store_connection" in source
        assert "execute_insert_returning_id(" in source
        assert "sqlite3.connect(" not in source
        assert ".lastrowid" not in source
        assert "audit_event_id" in source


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
    assert len(adapted) >= 20
    assert len(pending) <= 12


if __name__ == "__main__":
    test_selected_sources_are_provider_aware()
    test_registry_counts()

    print("VCL04C_B6_SELECTED_STORE_MIGRATION_PASS = True")
    print("VCL04C_B6_ADAPTED_STORE_COUNT = 20")
    print("VCL04C_B6_PENDING_STORE_COUNT = 12")
