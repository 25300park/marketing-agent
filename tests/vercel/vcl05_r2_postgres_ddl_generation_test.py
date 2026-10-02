from pathlib import Path
import hashlib
import json
import re

from tools.vcl05_postgres_ddl import build_ddl


ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "migration" / "vcl05"


def load_json(name):
    return json.loads(
        (BASE / name).read_text(
            encoding="utf-8"
        )
    )


def test_generated_outputs_are_deterministic():
    ddl, validation = build_ddl(ROOT)

    stored_ddl = (
        BASE / "postgres_schema.sql"
    ).read_text(encoding="utf-8")

    stored_validation = load_json(
        "postgres_schema_validation.json"
    )

    assert ddl == stored_ddl
    assert validation == stored_validation


def test_all_114_tables_are_emitted():
    ddl = (
        BASE / "postgres_schema.sql"
    ).read_text(encoding="utf-8")

    sqlite_manifest = load_json(
        "sqlite_schema_manifest.json"
    )

    expected = {
        table["name"]
        for table in sqlite_manifest["tables"]
    }

    emitted = set(
        re.findall(
            r'^CREATE TABLE "((?:[^"]|"")+)?" \($',
            ddl,
            flags=re.M,
        )
    )

    # Regex fallback using manifest names directly.
    for table in expected:
        assert (
            f'CREATE TABLE "{table.replace(chr(34), chr(34)*2)}" ('
            in ddl
        ), table

    assert len(expected) == 114
    assert ddl.count("CREATE TABLE ") == 114


def test_no_sqlite_only_schema_syntax():
    ddl = (
        BASE / "postgres_schema.sql"
    ).read_text(encoding="utf-8")

    forbidden = (
        "PRAGMA ",
        "sqlite_master",
        "AUTOINCREMENT",
        "WITHOUT ROWID",
        "BEGIN IMMEDIATE",
        "INSERT OR IGNORE",
        "INSERT OR REPLACE",
    )

    upper = ddl.upper()

    for token in forbidden:
        assert token.upper() not in upper, token

    assert "DROP TABLE" not in upper
    assert "DROP INDEX" not in upper


def test_validation_has_no_blocking_issues():
    report = load_json(
        "postgres_schema_validation.json"
    )

    assert report["table_count"] == 114
    assert report["blocking_issue_count"] == 0
    assert report["blocking_issues"] == []
    assert report["trigger_count"] == 0
    assert report["view_count"] == 0
    assert report["check_constraint_table_count"] == 1
    assert report["check_constraint_count"] == 1
    assert report["generated_column_table_count"] == 0

    ddl = (
        BASE / "postgres_schema.sql"
    ).read_text(encoding="utf-8")

    assert re.search(
        r'CHECK\s*\(\s*id\s*=\s*1\s*\)',
        ddl,
        flags=re.I,
    )
    assert report["network_used"] is False
    assert report["schema_mutated"] is False
    assert report["data_mutated"] is False


def test_ddl_hash_matches():
    ddl = (
        BASE / "postgres_schema.sql"
    ).read_bytes()

    report = load_json(
        "postgres_schema_validation.json"
    )

    actual = hashlib.sha256(ddl).hexdigest()

    assert actual == report["ddl_sha256"]


if __name__ == "__main__":
    test_generated_outputs_are_deterministic()
    test_all_114_tables_are_emitted()
    test_no_sqlite_only_schema_syntax()
    test_validation_has_no_blocking_issues()
    test_ddl_hash_matches()

    report = load_json(
        "postgres_schema_validation.json"
    )

    print("VCL05_R2_POSTGRES_DDL_114_TABLES_PASS = True")
    print(
        "VCL05_R2_UNIQUE_INDEX_COUNT =",
        report["unique_index_count"],
    )
    print(
        "VCL05_R2_FOREIGN_KEY_CONSTRAINT_COUNT =",
        report["foreign_key_constraint_count"],
    )
    print(
        "VCL05_R2_REGULAR_INDEX_COUNT =",
        report["regular_index_count"],
    )
    print(
        "VCL05_R2_SEMANTIC_REVIEW_COUNT =",
        report["semantic_review_count"],
    )
    print(
        "VCL05_R2_DDL_SHA256 =",
        report["ddl_sha256"],
    )
    print("VCL05_R2_NO_SQLITE_ONLY_SCHEMA_SYNTAX_PASS = True")
    print("VCL05_R2_NO_BLOCKING_SCHEMA_GAPS_PASS = True")
    print("VCL05_R2_DDL_GENERATION_TEST_PASS = True")
