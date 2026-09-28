from pathlib import Path

from store_migration_registry import (
    ADAPTED_PENDING_POSTGRES_VALIDATION,
    NOT_MIGRATED,
    STORE_MIGRATION_TARGETS,
)

adapted = 0
pending = 0

for target in STORE_MIGRATION_TARGETS:
    text = Path(target.module).read_text(encoding="utf-8", errors="ignore")

    if target.status == ADAPTED_PENDING_POSTGRES_VALIDATION:
        adapted += 1
        assert target.module == "experiment_store.py"
        assert "open_store_connection" in text
        assert "PortableIntegrityError" in text
        assert "sqlite3.connect" not in text
        continue

    assert target.status == NOT_MIGRATED
    pending += 1
    assert "open_store_connection" not in text

assert adapted == 1
assert pending == 31

print("VCL04C_ADAPTED_STORE_COUNT = 1")
print("VCL04C_PENDING_STORE_COUNT = 31")
print("VCL04C_STORE_PATCH_BOUNDARY_PASS = True")
