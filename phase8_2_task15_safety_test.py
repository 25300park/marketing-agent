from copy import deepcopy

from executive_kpi_safety import (
    SAFETY_VERSION,
    SAFETY_STATES,
    AUTHORITY_STATES,
    ALLOWED_AUTHORITIES,
    FORBIDDEN_AUTHORITIES,
    evaluate_kpi_payload_safety,
    evaluate_kpi_authority,
)


def ok(name, cond):
    if not cond:
        raise AssertionError(name)
    print(f"{name} = True")


def main():
    ok(
        "EI_8215_SAFETY_CONTRACT_PASS",
        SAFETY_VERSION == "EXECUTIVE_KPI_SAFETY/v1"
        and SAFETY_STATES == (
            "SAFE",
            "BLOCKED",
            "UNKNOWN",
        )
        and AUTHORITY_STATES == (
            "VALID",
            "RESTRICTED",
            "BLOCKED",
            "UNKNOWN",
        ),
    )

    # ---------------------------------------------------------
    # Aggregated KPI payload is safe
    # ---------------------------------------------------------

    safe_payload = {
        "kpi_id": "revenue",
        "value": 125000,
        "unit": "PHP",
        "availability": "AVAILABLE",
        "dimension": "GLOBAL",
        "dimension_key": "GLOBAL",
        "freshness": "FRESH",
        "health_state": "HEALTHY",
        "source_refs": ["7-1:revenue"],
        "evidence_fingerprint": "a" * 64,
    }

    result = evaluate_kpi_payload_safety(
        safe_payload
    )

    ok(
        "EI_8215_AGGREGATED_KPI_SAFE_PASS",
        result["safety_status"] == "SAFE"
        and result["reason"] == "AGGREGATED_KPI_SAFE",
    )

    # ---------------------------------------------------------
    # PII
    # ---------------------------------------------------------

    result = evaluate_kpi_payload_safety(
        {
            "kpi_id": "revenue",
            "name": "Customer Name",
        }
    )

    ok(
        "EI_8215_NAME_BLOCK_PASS",
        result["safety_status"] == "BLOCKED"
        and result["reason"] == "FORBIDDEN_FIELD_NAME",
    )

    result = evaluate_kpi_payload_safety(
        {
            "email": "customer@example.com",
        }
    )

    ok(
        "EI_8215_EMAIL_BLOCK_PASS",
        result["safety_status"] == "BLOCKED"
        and result["reason"] == "FORBIDDEN_FIELD_EMAIL",
    )

    result = evaluate_kpi_payload_safety(
        {
            "phone": "09171234567",
        }
    )

    ok(
        "EI_8215_PHONE_BLOCK_PASS",
        result["safety_status"] == "BLOCKED"
        and result["reason"] == "FORBIDDEN_FIELD_PHONE",
    )

    # ---------------------------------------------------------
    # Secrets
    # ---------------------------------------------------------

    result = evaluate_kpi_payload_safety(
        {
            "api_key": "SECRET",
        }
    )

    ok(
        "EI_8215_API_KEY_BLOCK_PASS",
        result["safety_status"] == "BLOCKED"
        and result["reason"] == "FORBIDDEN_FIELD_API_KEY",
    )

    result = evaluate_kpi_payload_safety(
        {
            "access_token": "TOKEN",
        }
    )

    ok(
        "EI_8215_ACCESS_TOKEN_BLOCK_PASS",
        result["safety_status"] == "BLOCKED"
        and result["reason"] == "FORBIDDEN_FIELD_ACCESS_TOKEN",
    )

    result = evaluate_kpi_payload_safety(
        {
            "password": "PASSWORD",
        }
    )

    ok(
        "EI_8215_PASSWORD_BLOCK_PASS",
        result["safety_status"] == "BLOCKED"
        and result["reason"] == "FORBIDDEN_FIELD_PASSWORD",
    )

    # ---------------------------------------------------------
    # Sensitive field
    # ---------------------------------------------------------

    result = evaluate_kpi_payload_safety(
        {
            "religion": "value",
        }
    )

    ok(
        "EI_8215_SENSITIVE_FIELD_BLOCK_PASS",
        result["safety_status"] == "BLOCKED"
        and result["reason"] == "FORBIDDEN_FIELD_RELIGION",
    )

    # ---------------------------------------------------------
    # Nested PII
    # ---------------------------------------------------------

    result = evaluate_kpi_payload_safety(
        {
            "kpi": {
                "value": 100,
                "customer": {
                    "email": "customer@example.com",
                },
            }
        }
    )

    ok(
        "EI_8215_NESTED_PII_BLOCK_PASS",
        result["safety_status"] == "BLOCKED"
        and result["reason"] == "FORBIDDEN_FIELD_EMAIL",
    )

    # ---------------------------------------------------------
    # List secret
    # ---------------------------------------------------------

    result = evaluate_kpi_payload_safety(
        {
            "records": [
                {
                    "kpi_id": "revenue",
                    "value": 100,
                },
                {
                    "access_token": "TOKEN",
                },
            ]
        }
    )

    ok(
        "EI_8215_LIST_SECRET_BLOCK_PASS",
        result["safety_status"] == "BLOCKED"
        and result["reason"] == "FORBIDDEN_FIELD_ACCESS_TOKEN",
    )

    # ---------------------------------------------------------
    # Case insensitive
    # ---------------------------------------------------------

    result = evaluate_kpi_payload_safety(
        {
            "API_KEY": "SECRET",
        }
    )

    ok(
        "EI_8215_CASE_INSENSITIVE_BLOCK_PASS",
        result["safety_status"] == "BLOCKED"
        and result["reason"] == "FORBIDDEN_FIELD_API_KEY",
    )

    # ---------------------------------------------------------
    # Allowed authority
    # ---------------------------------------------------------

    valid_authorities = [
        "READ_PHASE7_EVIDENCE",
        "READ_EXECUTIVE_KPI",
        "AGGREGATE_METRICS",
        "CALCULATE_KPI",
        "CREATE_IMMUTABLE_KPI_SNAPSHOT",
        "READ_KPI_SNAPSHOT",
    ]

    result = evaluate_kpi_authority(
        authorities=valid_authorities,
        phase7_authority_inherited=False,
        phase6_authority_inherited=False,
    )

    ok(
        "EI_8215_ALLOWED_AUTHORITY_PASS",
        result["authority_status"] == "VALID",
    )

    # ---------------------------------------------------------
    # Restricted authority
    # ---------------------------------------------------------

    result = evaluate_kpi_authority(
        authorities=[
            "READ_EXECUTIVE_KPI",
        ],
        phase7_authority_inherited=False,
        phase6_authority_inherited=False,
    )

    ok(
        "EI_8215_RESTRICTED_AUTHORITY_PASS",
        result["authority_status"] == "RESTRICTED",
    )

    # ---------------------------------------------------------
    # Forbidden authority
    # ---------------------------------------------------------

    result = evaluate_kpi_authority(
        authorities=[
            "READ_EXECUTIVE_KPI",
            "EXECUTE_OPTIMIZATION",
        ],
        phase7_authority_inherited=False,
        phase6_authority_inherited=False,
    )

    ok(
        "EI_8215_EXECUTION_AUTHORITY_BLOCK_PASS",
        result["authority_status"] == "BLOCKED",
    )

    result = evaluate_kpi_authority(
        authorities=[
            "READ_EXECUTIVE_KPI",
            "CHANGE_BUDGET",
        ],
        phase7_authority_inherited=False,
        phase6_authority_inherited=False,
    )

    ok(
        "EI_8215_BUDGET_AUTHORITY_BLOCK_PASS",
        result["authority_status"] == "BLOCKED",
    )

    result = evaluate_kpi_authority(
        authorities=[
            "READ_EXECUTIVE_KPI",
            "CHANGE_PROVIDER",
        ],
        phase7_authority_inherited=False,
        phase6_authority_inherited=False,
    )

    ok(
        "EI_8215_PROVIDER_AUTHORITY_BLOCK_PASS",
        result["authority_status"] == "BLOCKED",
    )

    result = evaluate_kpi_authority(
        authorities=[
            "READ_EXECUTIVE_KPI",
            "OVERRIDE_CEO_AUTHORITY",
        ],
        phase7_authority_inherited=False,
        phase6_authority_inherited=False,
    )

    ok(
        "EI_8215_CEO_OVERRIDE_BLOCK_PASS",
        result["authority_status"] == "BLOCKED",
    )

    result = evaluate_kpi_authority(
        authorities=[
            "READ_EXECUTIVE_KPI",
            "MODIFY_PHASE7_DATA",
        ],
        phase7_authority_inherited=False,
        phase6_authority_inherited=False,
    )

    ok(
        "EI_8215_PHASE7_MUTATION_BLOCK_PASS",
        result["authority_status"] == "BLOCKED",
    )

    # ---------------------------------------------------------
    # Missing authority
    # ---------------------------------------------------------

    result = evaluate_kpi_authority(
        authorities=None,
        phase7_authority_inherited=False,
        phase6_authority_inherited=False,
    )

    ok(
        "EI_8215_MISSING_AUTHORITY_UNKNOWN_PASS",
        result["authority_status"] == "UNKNOWN",
    )

    # ---------------------------------------------------------
    # Authority inheritance isolation
    # ---------------------------------------------------------

    result = evaluate_kpi_authority(
        authorities=valid_authorities,
        phase7_authority_inherited=True,
        phase6_authority_inherited=False,
    )

    ok(
        "EI_8215_NO_PHASE7_AUTHORITY_INHERITANCE_PASS",
        result["authority_status"] == "BLOCKED",
    )

    result = evaluate_kpi_authority(
        authorities=valid_authorities,
        phase7_authority_inherited=False,
        phase6_authority_inherited=True,
    )

    ok(
        "EI_8215_NO_PHASE6_AUTHORITY_INHERITANCE_PASS",
        result["authority_status"] == "BLOCKED",
    )

    # ---------------------------------------------------------
    # No sanitize and promote
    # ---------------------------------------------------------

    unsafe = {
        "kpi_id": "revenue",
        "value": 100,
        "email": "customer@example.com",
    }

    result = evaluate_kpi_payload_safety(
        unsafe
    )

    ok(
        "EI_8215_NO_SANITIZE_AND_PROMOTE_PASS",
        result["safety_status"] == "BLOCKED"
        and "sanitized_payload" not in result
        and "data" not in result,
    )

    # ---------------------------------------------------------
    # Input immutability
    # ---------------------------------------------------------

    immutable_payload = deepcopy(
        safe_payload
    )
    original_payload = deepcopy(
        immutable_payload
    )

    evaluate_kpi_payload_safety(
        immutable_payload
    )

    immutable_authorities = deepcopy(
        valid_authorities
    )
    original_authorities = deepcopy(
        immutable_authorities
    )

    evaluate_kpi_authority(
        authorities=immutable_authorities,
        phase7_authority_inherited=False,
        phase6_authority_inherited=False,
    )

    ok(
        "EI_8215_INPUT_IMMUTABILITY_PASS",
        immutable_payload == original_payload
        and immutable_authorities == original_authorities,
    )

    # ---------------------------------------------------------
    # Determinism
    # ---------------------------------------------------------

    first_payload_result = evaluate_kpi_payload_safety(
        safe_payload
    )
    second_payload_result = evaluate_kpi_payload_safety(
        deepcopy(safe_payload)
    )

    first_authority_result = evaluate_kpi_authority(
        authorities=valid_authorities,
        phase7_authority_inherited=False,
        phase6_authority_inherited=False,
    )

    second_authority_result = evaluate_kpi_authority(
        authorities=deepcopy(valid_authorities),
        phase7_authority_inherited=False,
        phase6_authority_inherited=False,
    )

    ok(
        "EI_8215_DETERMINISTIC_SAFETY_PASS",
        first_payload_result == second_payload_result
        and first_authority_result
        == second_authority_result,
    )

    # ---------------------------------------------------------
    # Contract sets
    # ---------------------------------------------------------

    ok(
        "EI_8215_AUTHORITY_CONTRACT_PASS",
        set(ALLOWED_AUTHORITIES) >= {
            "READ_PHASE7_EVIDENCE",
            "READ_EXECUTIVE_KPI",
            "AGGREGATE_METRICS",
            "CALCULATE_KPI",
            "CREATE_IMMUTABLE_KPI_SNAPSHOT",
            "READ_KPI_SNAPSHOT",
        }
        and set(FORBIDDEN_AUTHORITIES) >= {
            "EXECUTE_OPTIMIZATION",
            "APPROVE_EXECUTION",
            "ACTIVATE_PRODUCTION",
            "PUBLISH_CONTENT",
            "CHANGE_BUDGET",
            "CHANGE_PROVIDER",
            "OVERRIDE_CEO_AUTHORITY",
            "MODIFY_PHASE7_DATA",
            "DELETE_KPI_SNAPSHOT",
            "UPDATE_KPI_SNAPSHOT",
        },
    )

    print("EI_8215_SAFETY_GATE_PASS = True")


if __name__ == "__main__":
    main()
