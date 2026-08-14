from dotenv import load_dotenv

load_dotenv(dotenv_path=".env")

from connectors.google_sheets_connector import (
    get_google_sheets_config,
    build_google_sheet_connector_result,
)

from connectors.rest_api_connector import (
    get_rest_api_config,
    build_rest_api_connector_result,
)

from connectors.source_conflict_detector import (
    detect_cross_source_relationship,
)

from connectors.source_trust_policy import (
    compare_sources,
)

from connectors.multi_source_verification import (
    evaluate_multi_source_evidence,
    authorize_multi_source_verification,
)

from connectors.source_orchestrator import (
    run_multi_source_once,
)

from connectors.source_health import (
    get_source_health,
)


# -------------------------------------------------
# 1. Both real connector paths
# -------------------------------------------------

google_config = get_google_sheets_config()
rest_config = get_rest_api_config()

google_result = build_google_sheet_connector_result(
    connector_id="CONNECTOR_PHASE1N_FINAL_GOOGLE",
    source_id="SOURCE_GOOGLE_SHEETS",
    config=google_config,
)

rest_result = build_rest_api_connector_result(
    connector_id="CONNECTOR_PHASE1N_FINAL_REST",
    source_id="SOURCE_REST_API",
    config=rest_config,
)

assert google_result["ok"] is True
assert rest_result["ok"] is True
assert google_result["record_count"] > 0
assert rest_result["record_count"] > 0

print(
    "MULTI_SOURCE_CONNECTORS_PASS =",
    True
)


# -------------------------------------------------
# 2. Canonical schema equality
# -------------------------------------------------

google_payload = (
    google_result["records"][0]["payload"]
)

rest_payload = (
    rest_result["records"][0]["payload"]
)

assert (
    set(google_payload.keys())
    ==
    set(rest_payload.keys())
)

assert (
    google_payload["verification_status"]
    == "PROVIDED"
)

assert (
    rest_payload["verification_status"]
    == "PROVIDED"
)

print(
    "CROSS_SOURCE_SCHEMA_PASS =",
    True
)


# -------------------------------------------------
# 3. Duplicate / conflict engine
# -------------------------------------------------

duplicate_google = {
    "source_id": "SOURCE_GOOGLE_SHEETS",
    "payload": {
        "property_name": "Phase 1N Final Condo",
        "location": "BGC",
        "bedrooms": 2,
        "monthly_rent": 90000,
        "currency": "PHP",
    },
}

duplicate_rest = {
    "source_id": "SOURCE_REST_API",
    "payload": {
        "property_name": "Phase 1N Final Condo",
        "location": "BGC",
        "bedrooms": 2,
        "monthly_rent": 90000,
        "currency": "PHP",
    },
}

duplicate = detect_cross_source_relationship(
    duplicate_google,
    duplicate_rest,
)

assert duplicate["relationship"] == "DUPLICATE"
assert duplicate["auto_merge"] is False
assert duplicate["auto_verified"] is False

print(
    "DUPLICATE_DETECTION_PASS =",
    True
)


conflict_rest = {
    "source_id": "SOURCE_REST_API",
    "payload": {
        "property_name": "Phase 1N Final Condo",
        "location": "BGC",
        "bedrooms": 2,
        "monthly_rent": 95000,
        "currency": "PHP",
    },
}

conflict = detect_cross_source_relationship(
    duplicate_google,
    conflict_rest,
)

assert conflict["relationship"] == "CONFLICT"
assert "monthly_rent" in conflict["conflicts"]

print(
    "CONFLICT_DETECTION_PASS =",
    True
)


# -------------------------------------------------
# 4. Trust policy
# -------------------------------------------------

google_source = {
    "source_type": "GOOGLE_SHEET",
    "trust_level": "PROVIDED",
    "enabled": True,
}

rest_source = {
    "source_type": "API",
    "trust_level": "PROVIDED",
    "enabled": True,
}

priority = compare_sources(
    google_source,
    rest_source,
)

assert priority["winner"] == "B"

print(
    "SOURCE_PRIORITY_PASS =",
    True
)


# -------------------------------------------------
# 5. Multi-source human verification gate
# -------------------------------------------------

evaluation = evaluate_multi_source_evidence(
    duplicate_google,
    google_source,
    duplicate_rest,
    rest_source,
)

assert evaluation["relationship"] == "DUPLICATE"
assert evaluation["auto_verified"] is False
assert (
    evaluation["human_verification_required"]
    is True
)

blocked = False

try:
    authorize_multi_source_verification(
        evaluation,
        verified_by="",
    )
except ValueError as exc:
    blocked = (
        str(exc)
        == "MULTI_SOURCE_VERIFIER_REQUIRED"
    )

assert blocked

authorized = authorize_multi_source_verification(
    evaluation,
    verified_by="PHASE1N_FINAL_HUMAN",
)

assert authorized["authorized"] is True
assert authorized["verification_status"] == "VERIFIED"
assert authorized["automatic"] is False

print(
    "MULTI_SOURCE_VERIFICATION_PASS =",
    True
)


# -------------------------------------------------
# 6. Production orchestrator
# -------------------------------------------------

orchestrated = run_multi_source_once()

assert orchestrated["source_count"] == 2
assert orchestrated["successful_sources"] == 2
assert orchestrated["failed_sources"] == 0
assert orchestrated["auto_verified"] is False

google_health = get_source_health(
    "SOURCE_GOOGLE_SHEETS"
)

rest_health = get_source_health(
    "SOURCE_REST_API"
)

assert google_health["status"] == "HEALTHY"
assert rest_health["status"] == "HEALTHY"

print(
    "MULTI_SOURCE_ORCHESTRATION_PASS =",
    True
)

print(
    "SOURCE_HEALTH_PASS =",
    True
)


# -------------------------------------------------
# FINAL
# -------------------------------------------------

print()
print(
    "PHASE1N_FINAL_MULTI_SOURCE_E2E_PASS =",
    True
)
