from pathlib import Path

from database_sql import (
    PortableIntegrityError,
    split_sql_script,
)

TARGETS = {
    "attribution_store.py": True,
    "instagram_production_activation_store.py": False,
    "live_outcome_store.py": True,
}

for module, uses_integrity in TARGETS.items():
    text = Path(module).read_text(
        encoding="utf-8",
        errors="ignore",
    )

    assert "open_store_connection" in text
    assert "sqlite3.connect" not in text
    assert "sqlite3.Row" not in text

    if uses_integrity:
        assert "sqlite3.IntegrityError" not in text
        assert "PortableIntegrityError" in text

parts = split_sql_script(
    "CREATE TABLE a(id TEXT, note TEXT DEFAULT ';');"
    "CREATE TABLE b(id TEXT);"
)

assert len(parts) == 2
assert "DEFAULT ';'" in parts[0]
assert parts[1].startswith("CREATE TABLE b")
assert PortableIntegrityError is not None

print("VCL04C_B3_STORE_SOURCE_ADAPTATION_PASS = True")
print("VCL04C_B3_SQL_SCRIPT_SPLITTER_PASS = True")
print("VCL04C_B3_SELECTED_STORE_MIGRATION_TEST = PASS")
