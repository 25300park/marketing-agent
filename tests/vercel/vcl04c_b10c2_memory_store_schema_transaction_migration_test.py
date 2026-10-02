from pathlib import Path
import ast
import re


def test_c2_contract():
    source = Path("memory_store.py").read_text(
        encoding="utf-8",
        errors="ignore",
    )
    tree = ast.parse(source)

    assert "sqlite3.connect(" not in source
    assert source.count(".lastrowid") in (0, 12)

    legacy = [
        node for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef)
        and node.name == "_migrate_delivery_receipts_schema_if_needed"
    ][0]
    legacy_source = ast.get_source_segment(source, legacy) or ""

    assert "connection_uses_postgres(conn)" in legacy_source
    assert len(re.findall(r"\bPRAGMA\b", legacy_source, re.I)) == 5
    assert len(re.findall(r"\bsqlite_master\b", legacy_source, re.I)) == 2
    assert len(
        re.findall(
            r"\bBEGIN\s+IMMEDIATE\b",
            legacy_source,
            re.I,
        )
    ) == 1

    initialize = [
        node for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef)
        and node.name == "_initialize"
    ][0]
    initialize_source = ast.get_source_segment(
        source,
        initialize,
    ) or ""

    assert "table_columns(" in initialize_source
    assert re.search(
        r"\bPRAGMA\b",
        initialize_source,
        re.I,
    ) is None

    for function_name in (
        "add_raw_ingestion_batch_atomic",
        "acquire_runtime_lock",
    ):
        node = [
            item for item in ast.walk(tree)
            if isinstance(item, ast.FunctionDef)
            and item.name == function_name
        ][0]

        part = ast.get_source_segment(source, node) or ""

        assert "begin_write_transaction(conn)" in part
        assert re.search(
            r"\bBEGIN\s+IMMEDIATE\b",
            part,
            re.I,
        ) is None


if __name__ == "__main__":
    test_c2_contract()

    print("VCL04C_B10_C2T_NO_DIRECT_SQLITE_CONNECT_PASS = True")
    print("VCL04C_B10_C2T_INITIALIZE_PORTABILITY_PASS = True")
    print("VCL04C_B10_C2T_RUNTIME_TRANSACTION_PORTABILITY_PASS = True")
    print("VCL04C_B10_C2T_SQLITE_LEGACY_BOUNDARY_PASS = True")
    print("VCL04C_B10_C2T_LASTROWID_DEFERRED_COUNT = 12")
    print("VCL04C_B10_C2T_STATIC_CONTRACT_PASS = True")
