from pathlib import Path
import json
import re

from tools.vcl05_postgres_ddl import (
    extract_check_expressions,
    translate_check_expression,
)

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "migration" / "vcl05"


def load_json(name):
    return json.loads(
        (BASE / name).read_text(encoding="utf-8")
    )


def test_exact_check_detection():
    manifest = load_json("sqlite_schema_manifest.json")
    checks = {}

    for table in manifest["tables"]:
        expressions = extract_check_expressions(
            table["sqlite_create_sql"]
        )
        if expressions:
            checks[table["name"]] = expressions

    assert checks == {
        "production_activation_state": ["id=1"]
    }


def test_false_positive_names_not_detected():
    assert extract_check_expressions(
        "CREATE TABLE x (checksum TEXT, checked_at TEXT)"
    ) == []


def test_production_activation_check_is_portable():
    translated, issue = translate_check_expression("id=1")
    assert issue is None
    assert translated == "id=1"


def test_generated_postgres_ddl_contains_check():
    ddl = (BASE / "postgres_schema.sql").read_text(
        encoding="utf-8"
    )
    assert re.search(
        r"CHECK\s*\(\s*id\s*=\s*1\s*\)",
        ddl,
        flags=re.I,
    )


def test_validation_reports_single_real_check():
    report = load_json("postgres_schema_validation.json")
    assert report["check_constraint_table_count"] == 1
    assert report["check_constraint_count"] == 1
    assert report["blocking_issue_count"] == 0
    assert report["blocking_issues"] == []


if __name__ == "__main__":
    test_exact_check_detection()
    test_false_positive_names_not_detected()
    test_production_activation_check_is_portable()
    test_generated_postgres_ddl_contains_check()
    test_validation_reports_single_real_check()

    print("VCL05_R2B_EXACT_CHECK_DETECTION_PASS = True")
    print("VCL05_R2B_FALSE_POSITIVE_ELIMINATION_PASS = True")
    print("VCL05_R2B_PRODUCTION_ACTIVATION_CHECK_PASS = True")
    print("VCL05_R2B_SINGLE_REAL_CHECK_PASS = True")
    print("VCL05_R2B_CHECK_TRANSLATION_TEST_PASS = True")
