from __future__ import annotations

from pathlib import Path
import hashlib
import importlib.util
import json
import re
import sys


ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "tools" / "vcl06_active_schema_overlay.py"
SQL = ROOT / "migration" / "vcl06" / "active_store_schema_overlay.sql"
MANIFEST = ROOT / "migration" / "vcl06" / "active_store_schema_overlay.json"


def load_tool():
    spec = importlib.util.spec_from_file_location(
        "vcl06_active_schema_overlay",
        TOOL,
    )
    if spec is None or spec.loader is None:
        raise RuntimeError("TOOL_IMPORT_SPEC_FAILED")

    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


tool = load_tool()
model = tool.build_model()

assert len(model.targets) == 32
assert len(model.base_tables) == 114
assert len(model.gap_tables) == 55
assert len(model.base_tables | model.gap_tables) == 169
assert model.base_tables.isdisjoint(model.gap_tables)

expected_three = {
    "live_conversion_events",
    "live_outcome_events",
    "live_outcome_snapshots",
}
assert expected_three <= model.gap_tables

assert SQL.is_file()
assert MANIFEST.is_file()

sql_text = SQL.read_text(encoding="utf-8")
manifest_text = MANIFEST.read_text(encoding="utf-8")
manifest = json.loads(manifest_text)

assert sql_text == model.sql_text
assert manifest_text == tool.render_manifest(model)

assert manifest["contract"] == "VCL06_ACTIVE_STORE_SCHEMA_OVERLAY_V1"
assert manifest["historical_base_table_count"] == 114
assert manifest["overlay_table_count"] == 55
assert manifest["target_table_count"] == 169
assert manifest["registry_target_count"] == 32

actual_sha = hashlib.sha256(
    sql_text.encode("utf-8")
).hexdigest()
assert actual_sha == manifest["overlay_sql_sha256"]

create_count = len(
    re.findall(
        r"\bCREATE\s+TABLE\s+IF\s+NOT\s+EXISTS\b",
        sql_text,
        flags=re.I,
    )
)
assert create_count == 55

upper = sql_text.upper()

for forbidden in (
    "DROP TABLE",
    "TRUNCATE ",
    "DELETE FROM",
    "UPDATE ",
    "INSERT INTO",
):
    assert forbidden not in upper

for table in model.gap_tables:
    assert f'public."{table}"' in sql_text

print("VCL06_R2C6_CONTRACT_TEST_PASS = True")
print("VCL06_R2C6_CONTRACT_BASE_114_PASS = True")
print("VCL06_R2C6_CONTRACT_OVERLAY_55_PASS = True")
print("VCL06_R2C6_CONTRACT_TARGET_169_PASS = True")
print("VCL06_R2C6_CONTRACT_DDL_ONLY_PASS = True")
print("VCL06_R2C6_CONTRACT_DETERMINISTIC_PASS = True")
