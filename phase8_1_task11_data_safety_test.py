from copy import deepcopy

from executive_intelligence_data_safety import (
    SAFETY_STATES,
    evaluate_data_safety,
)


def ok(name, cond):
    if not cond:
        raise AssertionError(name)
    print(f"{name} = True")


def main():
    ok(
        "EI_811_SAFETY_CONTRACT_PASS",
        SAFETY_STATES == (
            "SAFE",
            "BLOCKED",
            "UNKNOWN",
        ),
    )

    safe_payload = {
        "qualified_leads": 27,
        "conversion_rate": 8.4,
        "revenue": 125000.0,
        "spend": 25000.0,
        "roi": 4.0,
        "campaign_count": 12,
        "channel_performance": {
            "facebook": 0.82,
            "instagram": 0.76,
        },
    }

    result = evaluate_data_safety(safe_payload)

    ok(
        "EI_811_AGGREGATED_DATA_SAFE_PASS",
        result["safety_status"] == "SAFE"
        and result["reason"] == "AGGREGATED_DATA_SAFE",
    )

    # ---------------------------------------------------------
    # PII
    # ---------------------------------------------------------

    result = evaluate_data_safety(
        {
            "name": "Customer Name",
            "revenue": 100,
        }
    )

    ok(
        "EI_811_NAME_BLOCK_PASS",
        result["safety_status"] == "BLOCKED"
        and result["reason"] == "FORBIDDEN_FIELD_NAME",
    )

    result = evaluate_data_safety(
        {
            "email": "customer@example.com",
        }
    )

    ok(
        "EI_811_EMAIL_BLOCK_PASS",
        result["safety_status"] == "BLOCKED"
        and result["reason"] == "FORBIDDEN_FIELD_EMAIL",
    )

    result = evaluate_data_safety(
        {
            "phone": "09171234567",
        }
    )

    ok(
        "EI_811_PHONE_BLOCK_PASS",
        result["safety_status"] == "BLOCKED"
        and result["reason"] == "FORBIDDEN_FIELD_PHONE",
    )

    result = evaluate_data_safety(
        {
            "exact_address": "BGC Taguig",
        }
    )

    ok(
        "EI_811_EXACT_ADDRESS_BLOCK_PASS",
        result["safety_status"] == "BLOCKED"
        and result["reason"] == "FORBIDDEN_FIELD_EXACT_ADDRESS",
    )

    # ---------------------------------------------------------
    # Secrets
    # ---------------------------------------------------------

    result = evaluate_data_safety(
        {
            "api_key": "SECRET",
        }
    )

    ok(
        "EI_811_API_KEY_BLOCK_PASS",
        result["safety_status"] == "BLOCKED"
        and result["reason"] == "FORBIDDEN_FIELD_API_KEY",
    )

    result = evaluate_data_safety(
        {
            "access_token": "TOKEN",
        }
    )

    ok(
        "EI_811_ACCESS_TOKEN_BLOCK_PASS",
        result["safety_status"] == "BLOCKED"
        and result["reason"] == "FORBIDDEN_FIELD_ACCESS_TOKEN",
    )

    result = evaluate_data_safety(
        {
            "password": "PASSWORD",
        }
    )

    ok(
        "EI_811_PASSWORD_BLOCK_PASS",
        result["safety_status"] == "BLOCKED"
        and result["reason"] == "FORBIDDEN_FIELD_PASSWORD",
    )

    result = evaluate_data_safety(
        {
            "credential": "SECRET",
        }
    )

    ok(
        "EI_811_CREDENTIAL_BLOCK_PASS",
        result["safety_status"] == "BLOCKED"
        and result["reason"] == "FORBIDDEN_FIELD_CREDENTIAL",
    )

    # ---------------------------------------------------------
    # Sensitive attributes
    # ---------------------------------------------------------

    result = evaluate_data_safety(
        {
            "religion": "value",
        }
    )

    ok(
        "EI_811_SENSITIVE_FIELD_BLOCK_PASS",
        result["safety_status"] == "BLOCKED"
        and result["reason"] == "FORBIDDEN_FIELD_RELIGION",
    )

    # ---------------------------------------------------------
    # Nested PII
    # ---------------------------------------------------------

    result = evaluate_data_safety(
        {
            "business_metrics": {
                "qualified_leads": 10,
                "owner": {
                    "email": "owner@example.com",
                },
            },
        }
    )

    ok(
        "EI_811_NESTED_PII_BLOCK_PASS",
        result["safety_status"] == "BLOCKED"
        and result["reason"] == "FORBIDDEN_FIELD_EMAIL",
    )

    # ---------------------------------------------------------
    # List secret
    # ---------------------------------------------------------

    result = evaluate_data_safety(
        {
            "records": [
                {
                    "metric": "revenue",
                    "value": 100,
                },
                {
                    "access_token": "TOKEN",
                },
            ]
        }
    )

    ok(
        "EI_811_LIST_SECRET_BLOCK_PASS",
        result["safety_status"] == "BLOCKED"
        and result["reason"] == "FORBIDDEN_FIELD_ACCESS_TOKEN",
    )

    # ---------------------------------------------------------
    # Case-insensitive detection
    # ---------------------------------------------------------

    result = evaluate_data_safety(
        {
            "API_KEY": "SECRET",
        }
    )

    ok(
        "EI_811_CASE_INSENSITIVE_BLOCK_PASS",
        result["safety_status"] == "BLOCKED"
        and result["reason"] == "FORBIDDEN_FIELD_API_KEY",
    )

    # ---------------------------------------------------------
    # Empty / missing payload
    # ---------------------------------------------------------

    result_none = evaluate_data_safety(None)
    result_empty = evaluate_data_safety({})

    ok(
        "EI_811_EMPTY_PAYLOAD_UNKNOWN_PASS",
        result_none["safety_status"] == "UNKNOWN"
        and result_empty["safety_status"] == "UNKNOWN",
    )

    # ---------------------------------------------------------
    # Input immutability
    # ---------------------------------------------------------

    payload = deepcopy(safe_payload)
    original = deepcopy(payload)

    evaluate_data_safety(payload)

    ok(
        "EI_811_INPUT_IMMUTABILITY_PASS",
        payload == original,
    )

    # ---------------------------------------------------------
    # No sanitize-and-promote
    # ---------------------------------------------------------

    unsafe = {
        "revenue": 100,
        "email": "customer@example.com",
    }

    result = evaluate_data_safety(unsafe)

    ok(
        "EI_811_NO_SANITIZE_AND_PROMOTE_PASS",
        result["safety_status"] == "BLOCKED"
        and "sanitized_payload" not in result
        and "data" not in result,
    )

    # ---------------------------------------------------------
    # Determinism
    # ---------------------------------------------------------

    result_a = evaluate_data_safety(safe_payload)
    result_b = evaluate_data_safety(safe_payload)

    ok(
        "EI_811_DETERMINISTIC_SAFETY_PASS",
        result_a == result_b,
    )

    print("EI_811_DATA_SAFETY_GATE_PASS = True")


if __name__ == "__main__":
    main()
