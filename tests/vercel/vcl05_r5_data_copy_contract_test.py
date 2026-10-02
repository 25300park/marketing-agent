from pathlib import Path
import ast
import json


ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "tools" / "vcl05_copy_data.py"
EVIDENCE = (
    ROOT
    / "migration"
    / "vcl05"
    / "supabase_data_copy.json"
)


def test_copy_tool_contract():
    source = TOOL.read_text(encoding="utf-8")
    ast.parse(source)

    assert "PRAGMA query_only=ON" in source
    assert 'sslmode="require"' in source
    assert "REMOTE_DATA_NOT_EMPTY_BEFORE_COPY" in source
    assert "ROW_RECONCILIATION_MISMATCH" in source
    assert "pg_conn.rollback()" in source
    assert "pg_conn.commit()" in source
    assert "drop_foreign_keys" in source
    assert "restore_foreign_keys" in source
    assert "sync_identity_sequences" in source

    upper = source.upper()

    assert "DROP TABLE" not in upper
    assert "TRUNCATE " not in upper
    assert "DELETE FROM" not in upper


def test_data_copy_evidence():
    evidence = json.loads(
        EVIDENCE.read_text(encoding="utf-8")
    )

    assert evidence["client_ssl_required"] is True
    assert evidence["source_table_count"] == 114
    assert evidence["target_table_count"] == 114
    assert evidence["source_total_rows"] == 24379
    assert evidence["target_total_rows"] == 24379
    assert evidence["row_count_mismatch_count"] == 0

    assert (
        evidence["foreign_keys_temporarily_dropped"]
        == 60
    )
    assert evidence["foreign_keys_restored"] == 60
    assert evidence["identity_column_count"] == 40
    assert evidence["single_postgres_transaction"] is True
    assert evidence["source_sqlite_read_only"] is True
    assert evidence["credentials_included"] is False
    assert evidence["schema_definition_changed"] is False
    assert evidence["data_mutated"] is True
    assert evidence["status"] == "DATA_COPIED_RECONCILED"


def test_identity_sequence_evidence():
    evidence = json.loads(
        EVIDENCE.read_text(encoding="utf-8")
    )

    identities = evidence["identity_sequences"]

    assert len(identities) == 40
    assert all(
        item["sequence_found"] is True
        for item in identities
    )


def test_no_secret_material():
    text = EVIDENCE.read_text(
        encoding="utf-8"
    ).lower()

    for forbidden in (
        "postgresql://",
        "postgres://",
        "password",
        "service_role",
        "anon_key",
    ):
        assert forbidden not in text


if __name__ == "__main__":
    test_copy_tool_contract()
    test_data_copy_evidence()
    test_identity_sequence_evidence()
    test_no_secret_material()

    print("VCL05_R5_SOURCE_READ_ONLY_PASS = True")
    print("VCL05_R5_SINGLE_TRANSACTION_PASS = True")
    print("VCL05_R5_ROW_RECONCILIATION_24379_PASS = True")
    print("VCL05_R5_FOREIGN_KEY_RESTORE_60_PASS = True")
    print("VCL05_R5_IDENTITY_SEQUENCE_40_PASS = True")
    print("VCL05_R5_NO_SECRET_EVIDENCE_PASS = True")
    print("VCL05_R5_CONTRACT_TEST_PASS = True")
