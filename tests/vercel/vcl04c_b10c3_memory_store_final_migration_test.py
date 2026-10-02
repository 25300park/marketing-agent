from pathlib import Path
import ast

from store_migration_registry import (
    ADAPTED_PENDING_POSTGRES_VALIDATION,
    NOT_MIGRATED,
    STORE_MIGRATION_TARGETS,
)

TARGET_FUNCTIONS = {
    "add_memory_log",
    "add_approval_event",
    "add_fact_version",
    "add_fact_version_as_current",
    "bind_fact_to_content_version",
    "add_content_version_as_current",
    "add_content_object",
    "bind_fact_to_content_claim",
    "register_data_source",
    "add_raw_ingestion_record",
    "bind_raw_ingestion_to_fact",
    "add_connector_failure_event",
}


def test_final_memory_store_identity_contract():
    source = Path("memory_store.py").read_text(
        encoding="utf-8",
        errors="ignore",
    )
    tree = ast.parse(source)

    assert ".lastrowid" not in source

    functions = {
        node.name: node
        for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef)
    }

    for name in TARGET_FUNCTIONS:
        assert name in functions
        part = ast.get_source_segment(
            source,
            functions[name],
        ) or ""

        assert "execute_insert_returning_id(" in part
        assert 'identity_column="id"' in part


def test_final_registry_32_of_32():
    adapted = {
        target.module
        for target in STORE_MIGRATION_TARGETS
        if (
            target.status
            == ADAPTED_PENDING_POSTGRES_VALIDATION
        )
    }

    pending = {
        target.module
        for target in STORE_MIGRATION_TARGETS
        if target.status == NOT_MIGRATED
    }

    assert len(adapted) == 32
    assert len(pending) == 0
    assert "memory_store.py" in adapted


if __name__ == "__main__":
    test_final_memory_store_identity_contract()
    test_final_registry_32_of_32()

    print("VCL04C_B10_C3_LASTROWID_ZERO_PASS = True")
    print("VCL04C_B10_C3_RETURNING_ID_FUNCTION_COUNT = 12")
    print("VCL04C_B10_C3_MEMORY_STORE_ADAPTED_PASS = True")
    print("VCL04C_B10_C3_ADAPTED_STORE_COUNT = 32")
    print("VCL04C_B10_C3_PENDING_STORE_COUNT = 0")
    print("VCL04C_B10_C3_REGISTRY_32_OF_32_PASS = True")
    print("VCL04C_B10_C3_FINAL_MIGRATION_TEST_PASS = True")
