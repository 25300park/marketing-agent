from src.foundations.phase22_contracts import (
    PHASE22_CONTRACT_VERSION,
    canonical_fingerprint,
    build_delivery_intent,
)


def test_phase22_contract_is_canary_only_and_deterministic():
    intent = build_delivery_intent({
        "delivery_intent_id": "di-001",
        "campaign_id": "cmp-001",
        "content_id": "content-001",
        "channel": "FACEBOOK",
        "provider": "META",
        "asset_id": "page-001",
        "authorization_id": "auth-001",
        "window_id": None,
        "credential_ref": "credref:meta-page-001",
        "idempotency_key": "idem-001",
        "content_fingerprint": "content-fp",
        "policy_fingerprint": "policy-fp",
        "requested_at": "2026-08-29T08:00:00Z",
    })

    assert PHASE22_CONTRACT_VERSION == "PHASE22_CONTROLLED_REAL_DELIVERY/v1"
    assert intent["mode"] == "CANARY"
    assert intent["ai_execution_authority"] == "NONE"
    assert intent["external_delivery"] == "HUMAN_AUTHORIZED_CANARY"
    assert intent["fingerprint"] == canonical_fingerprint({
        k: v for k, v in intent.items() if k != "fingerprint"
    })


if __name__ == "__main__":
    test_phase22_contract_is_canary_only_and_deterministic()
    print("PHASE22_TASK1 = PASS")
