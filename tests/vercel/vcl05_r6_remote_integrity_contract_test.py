from pathlib import Path
import ast
import json


ROOT = Path(__file__).resolve().parents[2]
TOOL = (
    ROOT
    / "tools"
    / "vcl05_remote_integrity.py"
)
EVIDENCE = (
    ROOT
    / "migration"
    / "vcl05"
    / "supabase_remote_integrity.json"
)


def test_tool_contract():
    source = TOOL.read_text(
        encoding="utf-8"
    )
    ast.parse(source)

    assert 'sslmode="require"' in source
    assert "open_store_connection" in source
    assert "connection_uses_postgres" in source
    assert "begin_write_transaction" in source
    assert 'os.environ["VERCEL"] = "1"' in source
    assert 'os.environ["DATABASE_URL"] = url' in source
    assert "CREATE TEMP TABLE" in source
    assert "conn.rollback()" in source

    upper = source.upper()

    assert "DROP TABLE PUBLIC" not in upper
    assert "TRUNCATE " not in upper


def test_remote_integrity_evidence():
    evidence = json.loads(
        EVIDENCE.read_text(
            encoding="utf-8"
        )
    )

    remote = evidence[
        "remote_integrity"
    ]

    assert remote["table_count"] == 114
    assert remote["total_rows"] == 24379
    assert (
        remote["row_count_mismatch_count"]
        == 0
    )
    assert remote["primary_key_count"] == 114
    assert remote["foreign_key_count"] == 60
    assert (
        remote[
            "unvalidated_foreign_key_count"
        ]
        == 0
    )
    assert remote["generated_check_count"] == 1
    assert (
        remote[
            "unvalidated_generated_check_count"
        ]
        == 0
    )
    assert remote["identity_count"] == 40

    identities = remote[
        "identity_sequences"
    ]

    assert len(identities) == 40
    assert all(
        item["sequence_found"] is True
        for item in identities
    )


def test_application_adapter_smoke():
    evidence = json.loads(
        EVIDENCE.read_text(
            encoding="utf-8"
        )
    )

    smoke = evidence[
        "application_adapter_smoke"
    ]

    assert (
        smoke[
            "postgres_adapter_selected"
        ]
        is True
    )
    assert (
        smoke[
            "runtime_state_read_count"
        ]
        == smoke[
            "runtime_state_expected_count"
        ]
    )
    assert (
        smoke[
            "qmark_parameter_translation"
        ]
        is True
    )
    assert smoke["temp_insert_pass"] is True
    assert smoke["temp_update_pass"] is True
    assert smoke["temp_delete_pass"] is True
    assert (
        smoke[
            "transaction_rollback_pass"
        ]
        is True
    )
    assert (
        smoke[
            "persistent_schema_mutated"
        ]
        is False
    )
    assert (
        smoke[
            "persistent_data_mutated"
        ]
        is False
    )


def test_no_secret_material():
    evidence = json.loads(
        EVIDENCE.read_text(
            encoding="utf-8"
        )
    )

    assert (
        evidence["credentials_included"]
        is False
    )
    assert (
        evidence[
            "persistent_schema_mutated"
        ]
        is False
    )
    assert (
        evidence[
            "persistent_data_mutated"
        ]
        is False
    )

    text = EVIDENCE.read_text(
        encoding="utf-8"
    ).lower()

    for forbidden in (
        "postgresql://",
        "postgres://",
        "service_role",
        "anon_key",
    ):
        assert forbidden not in text


if __name__ == "__main__":
    test_tool_contract()
    test_remote_integrity_evidence()
    test_application_adapter_smoke()
    test_no_secret_material()

    print(
        "VCL05_R6_REMOTE_ROWS_24379_PASS = True"
    )
    print(
        "VCL05_R6_PK_114_PASS = True"
    )
    print(
        "VCL05_R6_FK_60_VALIDATED_PASS = True"
    )
    print(
        "VCL05_R6_CHECK_1_VALIDATED_PASS = True"
    )
    print(
        "VCL05_R6_IDENTITY_SEQUENCE_40_PASS = True"
    )
    print(
        "VCL05_R6_APPLICATION_POSTGRES_ADAPTER_PASS = True"
    )
    print(
        "VCL05_R6_APPLICATION_TEMP_WRITE_ROLLBACK_PASS = True"
    )
    print(
        "VCL05_R6_NO_PERSISTENT_MUTATION_PASS = True"
    )
    print(
        "VCL05_R6_CONTRACT_TEST_PASS = True"
    )
