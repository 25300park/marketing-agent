from pathlib import Path
import ast
import json


ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "tools" / "vcl05_supabase_preflight.py"
EVIDENCE = (
    ROOT
    / "migration"
    / "vcl05"
    / "supabase_readonly_preflight.json"
)


def test_preflight_tool_has_no_write_sql():
    source = TOOL.read_text(encoding="utf-8")
    tree = ast.parse(source)

    forbidden_sql = (
        "INSERT ",
        "UPDATE ",
        "DELETE ",
        "CREATE TABLE",
        "ALTER TABLE",
        "DROP TABLE",
        "TRUNCATE ",
        "GRANT ",
        "REVOKE ",
    )

    upper = source.upper()

    for token in forbidden_sql:
        assert token not in upper, token

    assert "BEGIN READ ONLY" in source
    assert "ROLLBACK" in source
    assert 'sslmode="require"' in source
    assert "client_ssl_required" in source
    assert "conn.info.get_parameters()" in source


def test_evidence_contract():
    evidence = json.loads(
        EVIDENCE.read_text(encoding="utf-8")
    )

    assert evidence["credentials_included"] is False
    assert evidence["network_used"] is True
    assert evidence["schema_mutated"] is False
    assert evidence["data_mutated"] is False
    assert evidence["client_ssl_mode"] in {
        "require",
        "verify-ca",
        "verify-full",
    }
    assert evidence["client_ssl_required"] is True
    assert isinstance(
        evidence["backend_pg_stat_ssl"],
        bool,
    )
    assert (
        evidence[
            "backend_pg_stat_ssl_interpretation"
        ]
        == "INFORMATIONAL_ONLY_FOR_POOLED_CONNECTION"
    )
    assert evidence["transaction_read_only"] is True
    assert evidence["public_schema_usage_privilege"] is True
    assert evidence["public_schema_create_privilege"] is True

    assert evidence["connection_mode"] in {
        "DIRECT",
        "SESSION_POOLER",
        "SUPABASE_5432_OTHER",
    }


def test_target_public_schema_is_fresh():
    evidence = json.loads(
        EVIDENCE.read_text(encoding="utf-8")
    )

    assert evidence["target_is_fresh_public_schema"] is True
    assert evidence["public_table_count"] == 0
    assert evidence["public_view_count"] == 0


def test_no_secret_fields():
    evidence = json.loads(
        EVIDENCE.read_text(encoding="utf-8")
    )

    serialized = json.dumps(evidence)

    for token in (
        "password",
        "service_role",
        "anon_key",
        "postgresql://",
        "postgres://",
    ):
        assert token not in serialized.lower()


if __name__ == "__main__":
    test_preflight_tool_has_no_write_sql()
    test_evidence_contract()
    test_target_public_schema_is_fresh()
    test_no_secret_fields()

    print("VCL05_R3_READ_ONLY_SQL_CONTRACT_PASS = True")
    print("VCL05_R3_CLIENT_SSL_REQUIRE_PASS = True")
    print("VCL05_R3_CREATE_PRIVILEGE_PASS = True")
    print("VCL05_R3_FRESH_TARGET_SCHEMA_PASS = True")
    print("VCL05_R3_NO_SECRET_EVIDENCE_PASS = True")
    print("VCL05_R3_CONTRACT_TEST_PASS = True")
