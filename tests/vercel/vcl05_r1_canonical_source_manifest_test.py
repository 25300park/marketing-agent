from pathlib import Path
import json
import sqlite3

from tools.vcl05_schema_manifest import (
    CANONICAL_DB_RELATIVE_PATH,
    MANIFEST_VERSION,
    build_manifests,
)


ROOT = Path(__file__).resolve().parents[2]


def load(name):
    return json.loads(
        (
            ROOT
            / "migration"
            / "vcl05"
            / name
        ).read_text(encoding="utf-8")
    )


def test_canonical_source_selection():
    source = load("canonical_source.json")

    assert source["manifest_version"] == MANIFEST_VERSION
    assert source["authority"] == "CANONICAL_SQLITE_SOURCE"
    assert source["relative_path"] == CANONICAL_DB_RELATIVE_PATH
    assert source["selection_basis"]["root_database"] is True
    assert (
        source["selection_basis"]["backup_or_validation_copy"]
        is False
    )

    assert source["table_count"] == 114
    assert source["total_row_count"] >= 24379
    assert source["integrity_check"] == ["ok"]


def test_manifest_matches_live_readonly_source():
    generated_source, generated_sqlite, generated_pg = (
        build_manifests(ROOT)
    )

    assert generated_source == load("canonical_source.json")
    assert generated_sqlite == load("sqlite_schema_manifest.json")
    assert generated_pg == load("postgres_schema_manifest.json")


def test_sqlite_manifest_completeness():
    manifest = load("sqlite_schema_manifest.json")

    tables = manifest["tables"]

    assert len(tables) == 114
    assert len({item["name"] for item in tables}) == 114

    total = sum(item["row_count"] for item in tables)

    assert total == manifest["source"]["total_row_count"]

    for table in tables:
        assert table["name"]
        assert table["columns"]
        assert isinstance(table["foreign_keys"], list)
        assert isinstance(table["indexes"], list)
        assert table["sqlite_create_sql"]


def test_postgres_manifest_is_plan_only():
    manifest = load("postgres_schema_manifest.json")

    assert manifest["target"] == "POSTGRESQL_SUPABASE"
    assert manifest["source_table_count"] == 114
    assert manifest["source_total_row_count"] >= 24379
    assert manifest["status"] == "PLAN_ONLY_NOT_APPLIED"
    assert manifest["network_used"] is False
    assert manifest["credentials_included"] is False
    assert manifest["schema_mutated"] is False
    assert manifest["data_mutated"] is False

    assert len(manifest["tables"]) == 114

    for table in manifest["tables"]:
        assert table["executable_ddl_generated"] is False
        assert table["columns"]

        for column in table["columns"]:
            assert column["postgres_type_plan"] in {
                "BIGINT",
                "BOOLEAN",
                "BYTEA",
                "DATE",
                "DOUBLE PRECISION",
                "NUMERIC",
                "TEXT",
                "TIMESTAMP",
            }


def test_no_secret_material_written():
    for name in (
        "canonical_source.json",
        "sqlite_schema_manifest.json",
        "postgres_schema_manifest.json",
    ):
        text = (
            ROOT
            / "migration"
            / "vcl05"
            / name
        ).read_text(encoding="utf-8")

        for forbidden in (
            "SUPABASE_SERVICE_ROLE_KEY",
            "PGPASSWORD",
            "postgresql://",
            "postgres://",
        ):
            assert forbidden not in text


if __name__ == "__main__":
    test_canonical_source_selection()
    test_manifest_matches_live_readonly_source()
    test_sqlite_manifest_completeness()
    test_postgres_manifest_is_plan_only()
    test_no_secret_material_written()

    print("VCL05_R1_CANONICAL_SOURCE_SELECTION_PASS = True")
    print("VCL05_R1_SQLITE_SCHEMA_114_TABLES_PASS = True")
    print("VCL05_R1_POSTGRES_SCHEMA_PLAN_114_TABLES_PASS = True")
    print("VCL05_R1_NO_SECRET_MATERIAL_PASS = True")
    print("VCL05_R1_MANIFEST_TEST_PASS = True")
