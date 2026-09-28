from pathlib import Path

from store_migration_registry import STORE_MIGRATION_TARGETS

for target in STORE_MIGRATION_TARGETS:
    text = Path(target.module).read_text(
        encoding="utf-8",
        errors="ignore",
    )
    assert "StoreDatabaseSession" not in text
    assert "database_sql" not in text

print("VCL04C_ALL_32_STORE_FILES_PRE_MIGRATION_PASS = True")
print("VCL04C_NO_STORE_PATCH_YET_TEST = PASS")
