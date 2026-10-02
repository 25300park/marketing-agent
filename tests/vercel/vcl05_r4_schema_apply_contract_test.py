from pathlib import Path
import ast
import json

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "tools" / "vcl05_apply_schema.py"
EVIDENCE = ROOT / "migration" / "vcl05" / "supabase_schema_apply.json"


def test_apply_tool_safety_contract():
    source = TOOL.read_text(encoding="utf-8")
    ast.parse(source)

    assert "TARGET_PUBLIC_SCHEMA_NOT_FRESH" in source
    assert "DDL_SHA256_MISMATCH" in source
    assert 'sslmode="require"' in source
    assert "ROLLBACK" in source
    assert "DROP TABLE" not in source.upper()
    assert "TRUNCATE " not in source.upper()
    assert "DELETE FROM" not in source.upper()


def test_apply_evidence_contract():
    evidence = json.loads(EVIDENCE.read_text(encoding="utf-8"))

    assert evidence["client_ssl_required"] is True
    assert evidence["fresh_target_verified_before_apply"] is True
    assert evidence["atomic_ddl_transaction"] is True
    assert evidence["schema_mutated"] is True
    assert evidence["data_rows_copied"] == 0
    assert evidence["credentials_included"] is False

    assert evidence["expected_table_count"] == 114
    assert evidence["remote_table_count"] == 114
    assert evidence["remote_primary_key_count"] == evidence["expected_primary_key_count"]
    assert evidence["remote_foreign_key_count"] == evidence["expected_foreign_key_count"] == 60
    assert evidence["remote_generated_check_count"] == evidence["expected_generated_check_count"] == 1
    assert evidence["remote_identity_count"] == evidence["expected_identity_count"]
    assert evidence["missing_generated_index_count"] == 0
    assert evidence["remote_view_count"] == 0
    assert evidence["remote_nonzero_table_count"] == 0
    assert evidence["status"] == "SCHEMA_APPLIED_EMPTY_DATA"


def test_no_secret_evidence():
    text = EVIDENCE.read_text(encoding="utf-8").lower()

    for forbidden in (
        "postgresql://",
        "postgres://",
        "password",
        "service_role",
        "anon_key",
    ):
        assert forbidden not in text


if __name__ == "__main__":
    test_apply_tool_safety_contract()
    test_apply_evidence_contract()
    test_no_secret_evidence()

    print("VCL05_R4_FRESH_TARGET_GUARD_PASS = True")
    print("VCL05_R4_ATOMIC_SCHEMA_APPLY_PASS = True")
    print("VCL05_R4_REMOTE_SCHEMA_CONTRACT_PASS = True")
    print("VCL05_R4_EMPTY_DATA_STATE_PASS = True")
    print("VCL05_R4_NO_SECRET_EVIDENCE_PASS = True")
    print("VCL05_R4_CONTRACT_TEST_PASS = True")
