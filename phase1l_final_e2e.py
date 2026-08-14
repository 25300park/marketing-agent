import json
import sys
import uuid
from datetime import datetime, timezone

from gemini_bridge import (
    create_source_registry_object,
    create_connector_record,
    create_connector_result,
    execute_connector_batch_safely,
    create_fact_from_raw_ingestion,
)

from memory_store import memory_store


def now_iso():
    return datetime.now(
        timezone.utc
    ).isoformat()


def expect(condition, message):
    if not condition:
        raise AssertionError(message)


run_id = uuid.uuid4().hex[:10]

SOURCE_ID = (
    "SOURCE_PHASE1L_FINAL_"
    + run_id.upper()
)

CONNECTOR_ID = (
    "CONNECTOR_PHASE1L_FINAL_"
    + run_id.upper()
)

EXTERNAL_ID = (
    "EXT_PHASE1L_FINAL_"
    + run_id.upper()
)

FACT_ID = (
    "FACT_PHASE1L_FINAL_"
    + run_id.upper()
)


print(
    "=== PHASE 1-L FINAL E2E ==="
)

print(
    "RUN_ID =",
    run_id
)


# =========================================================
# 1. Source Registry
# =========================================================

source = create_source_registry_object(
    source_id=SOURCE_ID,
    source_name="Phase 1-L Final E2E Source",
    source_type="API",
    source_uri="https://example.test/final-e2e",
    trust_level="PROVIDED",
    verification_required=True,
    enabled=True,
    metadata={
        "phase": "1-L-FINAL",
        "run_id": run_id
    }
)

source_result = (
    memory_store
    .register_data_source(
        source
    )
)

expect(
    source_result.get("ok") is True,
    "SOURCE_REGISTRATION_FAILED"
)

saved_source = (
    memory_store
    .get_data_source(
        SOURCE_ID
    )
)

expect(
    saved_source is not None,
    "SOURCE_NOT_FOUND_AFTER_SAVE"
)

expect(
    saved_source["enabled"] is True,
    "SOURCE_NOT_ENABLED"
)

print(
    "SOURCE_REGISTRY = PASS"
)


# =========================================================
# 2. Connector result
# =========================================================

payload = {
    "property_name":
        "Phase 1-L Final Test Property",

    "location":
        "BGC",

    "transaction":
        "RENT",

    "bedrooms":
        2,

    "monthly_rent":
        85000,

    "currency":
        "PHP",

    "retrieved_for":
        "PHASE_1_L_FINAL"
}


def connector_callable():

    record = create_connector_record(
        external_record_id=EXTERNAL_ID,
        source_id=SOURCE_ID,
        payload=payload,
        source_reference=(
            "https://example.test/"
            + EXTERNAL_ID
        ),
        retrieved_at=now_iso()
    )

    return create_connector_result(
        connector_id=CONNECTOR_ID,
        source_id=SOURCE_ID,
        records=[
            record
        ]
    )


# =========================================================
# 3. Atomic Connector Ingestion
# =========================================================

first_execution = (
    execute_connector_batch_safely(
        CONNECTOR_ID,
        SOURCE_ID,
        connector_callable
    )
)

print(
    "FIRST_EXECUTION =",
    json.dumps(
        first_execution,
        ensure_ascii=False,
        default=str
    )
)

expect(
    first_execution.get("ok") is True,
    "FIRST_CONNECTOR_EXECUTION_FAILED"
)


# =========================================================
# 4. Raw record 확인
# =========================================================

raw_records = (
    memory_store
    .list_raw_ingestion_records(
        source_id=SOURCE_ID,
        limit=100
    )
)

expect(
    len(raw_records) == 1,
    (
        "EXPECTED_ONE_RAW_RECORD:"
        + str(
            len(raw_records)
        )
    )
)

raw = raw_records[0]

expect(
    raw["verification_status"]
    == "PROVIDED",
    "RAW_STATUS_NOT_PROVIDED"
)

expect(
    bool(
        raw["payload_hash"]
    ),
    "RAW_PAYLOAD_HASH_MISSING"
)

INGESTION_ID = (
    raw["ingestion_id"]
)

print(
    "RAW_INGESTION = PASS"
)

print(
    "INGESTION_ID =",
    INGESTION_ID
)


# =========================================================
# 5. Batch 확인
# =========================================================

batches = (
    memory_store
    .list_ingestion_batches(
        source_id=SOURCE_ID,
        limit=100
    )
)

expect(
    len(batches) == 1,
    (
        "EXPECTED_ONE_BATCH:"
        + str(
            len(batches)
        )
    )
)

batch = batches[0]

expect(
    batch["status"]
    == "COMMITTED",
    "BATCH_NOT_COMMITTED"
)

expect(
    batch["record_count"]
    == 1,
    "BATCH_RECORD_COUNT_INVALID"
)

print(
    "ATOMIC_BATCH = PASS"
)


# =========================================================
# 6. PROVIDED Fact 생성 + 저장
# =========================================================

fact_result = (
    create_fact_from_raw_ingestion(
        ingestion_id=INGESTION_ID,
        fact_id=FACT_ID,
        fact_key="monthly_rent",
        fact_value=85000,
        version=1,
        verification_status="PROVIDED",
        verified_by="",
        verification_note=(
            "Phase 1-L Final initial raw fact"
        )
    )
)

expect(
    fact_result["fact_id"]
    == FACT_ID,
    "PROVIDED_FACT_CREATE_FAILED"
)

expect(
    fact_result["fact_version"]
    == 1,
    "FACT_VERSION_INVALID"
)

expect(
    fact_result["verification_status"]
    == "PROVIDED",
    "FACT_STATUS_INVALID"
)

fact_db_id = (
    memory_store
    .add_fact_version(
        fact_result
    )
)

expect(
    fact_db_id is not None,
    "FACT_PERSISTENCE_FAILED"
)

saved_fact = (
    memory_store
    .get_fact_version(
        FACT_ID,
        1
    )
)

expect(
    saved_fact is not None,
    "FACT_NOT_FOUND_AFTER_SAVE"
)

expect(
    saved_fact["verification_status"]
    == "PROVIDED",
    "SAVED_FACT_STATUS_INVALID"
)

print(
    "PROVIDED_FACT = PASS"
)

print(
    "FACT_DB_ID =",
    fact_db_id
)


# =========================================================
# 6-B. Raw → Fact Provenance Binding
# =========================================================

binding_result = (
    memory_store
    .bind_raw_ingestion_to_fact(
        ingestion_id=INGESTION_ID,
        fact_id=FACT_ID,
        fact_version=1,
        verification_status="PROVIDED",
        verified_by="",
        verification_note=(
            "Phase 1-L Final provenance"
        )
    )
)

print(
    "PROVENANCE_BINDING =",
    json.dumps(
        binding_result,
        ensure_ascii=False,
        default=str
    )
)

print(
    "PROVENANCE_BINDING = PASS"
)


# =========================================================
# 7. Provenance 확인
# =========================================================

fact_provenance = (
    memory_store
    .list_fact_provenance(
        FACT_ID,
        1
    )
)

expect(
    len(fact_provenance) >= 1,
    "FACT_PROVENANCE_MISSING"
)

binding = (
    fact_provenance[0]
)

expect(
    binding["ingestion_id"]
    == INGESTION_ID,
    "PROVENANCE_INGESTION_MISMATCH"
)

expect(
    bool(
        binding["payload_hash"]
    ),
    "PROVENANCE_PAYLOAD_HASH_MISSING"
)

expect(
    bool(
        binding["fact_hash"]
    ),
    "PROVENANCE_FACT_HASH_MISSING"
)

print(
    "PROVENANCE = PASS"
)


# =========================================================
# 8. Raw data가 VERIFIED로 자동 승격되지 않았는지 확인
# =========================================================

expect(
    raw["verification_status"]
    == "PROVIDED",
    "RAW_AUTO_VERIFICATION_DETECTED"
)

expect(
    binding["verification_status"]
    != "VERIFIED",
    "PROVENANCE_AUTO_VERIFICATION_DETECTED"
)

print(
    "NO_AUTO_VERIFICATION = PASS"
)


# =========================================================
# 9. Duplicate replay
# =========================================================

second_execution = (
    execute_connector_batch_safely(
        CONNECTOR_ID,
        SOURCE_ID,
        connector_callable
    )
)

print(
    "SECOND_EXECUTION =",
    json.dumps(
        second_execution,
        ensure_ascii=False,
        default=str
    )
)

expect(
    second_execution.get("ok") is True,
    "REPLAY_EXECUTION_FAILED"
)

raw_after_replay = (
    memory_store
    .list_raw_ingestion_records(
        source_id=SOURCE_ID,
        limit=100
    )
)

batches_after_replay = (
    memory_store
    .list_ingestion_batches(
        source_id=SOURCE_ID,
        limit=100
    )
)

expect(
    len(raw_after_replay) == 1,
    "DUPLICATE_RAW_RECORD_CREATED"
)

expect(
    len(batches_after_replay) == 1,
    "DUPLICATE_BATCH_CREATED"
)

print(
    "IDEMPOTENT_REPLAY = PASS"
)


# =========================================================
# 10. 최종 DB 상태
# =========================================================

print()
print(
    "=== FINAL STATE ==="
)

print(
    "SOURCE_ID =",
    SOURCE_ID
)

print(
    "CONNECTOR_ID =",
    CONNECTOR_ID
)

print(
    "INGESTION_ID =",
    INGESTION_ID
)

print(
    "FACT_ID =",
    FACT_ID
)

print(
    "RAW_COUNT =",
    len(
        raw_after_replay
    )
)

print(
    "BATCH_COUNT =",
    len(
        batches_after_replay
    )
)

print(
    "PROVENANCE_COUNT =",
    len(
        fact_provenance
    )
)

print()
print(
    "PHASE1L_FINAL_CORE_E2E_PASS = True"
)
