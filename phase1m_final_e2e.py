import uuid

from dotenv import load_dotenv

load_dotenv(
    dotenv_path=".env"
)

from connectors.google_sheets_connector import (
    get_google_sheets_config,
    build_google_sheet_connector_result,
)

from connectors.google_sheets_scheduler import (
    run_google_sheets_ingestion_once,
    get_google_sheets_scheduler_state,
)

from connectors.verification_workflow import (
    create_provided_fact_candidate,
    verify_fact_from_raw_ingestion,
)

from memory_store import (
    memory_store,
)


RUN_ID = uuid.uuid4().hex[:10].upper()

SOURCE_ID = "SOURCE_GOOGLE_SHEETS"
FACT_ID = "FACT_PHASE1M_FINAL_" + RUN_ID


print("RUN_ID =", RUN_ID)


# -------------------------------------------------
# 1. Real Google Sheet read + normalization
# -------------------------------------------------

config = get_google_sheets_config()

connector_result = (
    build_google_sheet_connector_result(
        connector_id=
            "CONNECTOR_PHASE1M_FINAL_" + RUN_ID,
        source_id=
            SOURCE_ID,
        config=
            config,
    )
)

records = connector_result.get(
    "records",
    []
)

assert connector_result.get("ok") is True
assert len(records) > 0

payload = records[0]["payload"]

required = {
    "external_listing_id",
    "property_name",
    "location",
    "bedrooms",
    "monthly_rent",
    "currency",
    "source_type",
    "verification_status",
}

assert required.issubset(
    payload.keys()
)

assert (
    payload["verification_status"]
    == "PROVIDED"
)

assert isinstance(
    payload["bedrooms"],
    int
)

assert isinstance(
    payload["monthly_rent"],
    int
)

print(
    "REAL_SOURCE_NORMALIZATION_PASS =",
    True
)


# -------------------------------------------------
# 2. One-shot atomic ingestion
# -------------------------------------------------

first = run_google_sheets_ingestion_once()

print("FIRST_INGESTION =", first)

assert first.get("ok") is True

print(
    "ATOMIC_INGESTION_PASS =",
    True
)


# -------------------------------------------------
# 3. Idempotent replay
# -------------------------------------------------

second = run_google_sheets_ingestion_once()

print("SECOND_INGESTION =", second)

assert second.get("ok") is True

assert (
    second.get("inserted_count", 0)
    == 0
)

assert (
    second.get("idempotent_count", 0)
    >= 1
    or
    second.get("batch_idempotent")
    is True
)

print(
    "IDEMPOTENT_REPLAY_PASS =",
    True
)


# -------------------------------------------------
# 4. Raw state must remain PROVIDED
# -------------------------------------------------

raws = (
    memory_store
    .list_raw_ingestion_records(
        source_id=
            SOURCE_ID,
        limit=100,
    )
)

assert raws

assert all(
    x.get(
        "verification_status"
    )
    == "PROVIDED"
    for x in raws
)

assert not any(
    x.get(
        "verification_status"
    )
    == "VERIFIED"
    for x in raws
)

print(
    "NO_AUTO_VERIFICATION_PASS =",
    True
)


# -------------------------------------------------
# 5. Create PROVIDED Fact candidate
# -------------------------------------------------

raw = raws[0]

ingestion_id = raw[
    "ingestion_id"
]

fact_value = (
    payload[
        "monthly_rent"
    ]
)

candidate = (
    create_provided_fact_candidate(
        ingestion_id=
            ingestion_id,
        fact_id=
            FACT_ID,
        fact_key=
            "monthly_rent",
        fact_value=
            fact_value,
        version=1,
    )
)

saved_v1 = (
    memory_store
    .get_fact_version(
        FACT_ID,
        1,
    )
)

assert (
    saved_v1[
        "verification_status"
    ]
    == "PROVIDED"
)

print(
    "FACT_V1_PROVIDED_PASS =",
    True
)


# -------------------------------------------------
# 6. No verifier must fail
# -------------------------------------------------

blocked = False

try:
    verify_fact_from_raw_ingestion(
        ingestion_id=
            ingestion_id,
        fact_id=
            FACT_ID,
        base_version=1,
        verified_by="",
        verification_note=
            "Phase 1-M Final invalid verification",
    )

except ValueError as exc:
    print(
        "EXPECTED_NO_VERIFIER_BLOCK =",
        str(exc)
    )

    blocked = (
        str(exc)
        == "VERIFIED_FACT_REQUIRES_VERIFIER"
    )

assert blocked

print(
    "NO_VERIFIER_BLOCK_PASS =",
    True
)


# -------------------------------------------------
# 7. Human verification
# -------------------------------------------------

verified = (
    verify_fact_from_raw_ingestion(
        ingestion_id=
            ingestion_id,
        fact_id=
            FACT_ID,
        base_version=1,
        verified_by=
            "PHASE1M_FINAL_HUMAN_VERIFIER",
        verification_note=
            "Phase 1-M Final explicit human verification",
    )
)

saved_v1 = (
    memory_store
    .get_fact_version(
        FACT_ID,
        1,
    )
)

saved_v2 = (
    memory_store
    .get_fact_version(
        FACT_ID,
        2,
    )
)

assert (
    saved_v1["status"]
    == "SUPERSEDED"
)

assert (
    saved_v2[
        "verification_status"
    ]
    == "VERIFIED"
)

assert (
    saved_v2["status"]
    == "CURRENT"
)

print(
    "HUMAN_VERIFICATION_PASS =",
    True
)


# -------------------------------------------------
# 8. Provenance
# -------------------------------------------------

bindings = (
    memory_store
    .list_ingestion_provenance(
        ingestion_id
    )
)

matching = [
    x
    for x in bindings
    if x.get(
        "fact_id"
    )
    == FACT_ID
]

statuses = {
    (
        int(
            x[
                "fact_version"
            ]
        ),
        str(
            x[
                "verification_status"
            ]
        ),
    )
    for x in matching
}

assert (
    (1, "PROVIDED")
    in statuses
)

assert (
    (2, "VERIFIED")
    in statuses
)

print(
    "PROVENANCE_PASS =",
    True
)


# -------------------------------------------------
# 9. Scheduler safety state
# -------------------------------------------------

state = (
    get_google_sheets_scheduler_state()
)

assert (
    state[
        "enabled"
    ]
    is False
)

assert (
    state[
        "thread_alive"
    ]
    is False
)

print(
    "SCHEDULER_SAFETY_PASS =",
    True
)


# -------------------------------------------------
# FINAL
# -------------------------------------------------

print()
print("FINAL STATE")
print("SOURCE_ID =", SOURCE_ID)
print("FACT_ID =", FACT_ID)
print("RAW_COUNT =", len(raws))
print(
    "FACT_V1_STATUS =",
    saved_v1[
        "verification_status"
    ],
    saved_v1[
        "status"
    ]
)
print(
    "FACT_V2_STATUS =",
    saved_v2[
        "verification_status"
    ],
    saved_v2[
        "status"
    ]
)

print()
print(
    "PHASE1M_FINAL_CORE_E2E_PASS =",
    True
)
