from src.ops.phase22_receipt_audit import (
    ImmutableReceiptStore,
    AppendOnlyAuditLog,
    build_delivery_receipt,
    verify_receipt_integrity,
)


def _delivery():
    return {
        "delivery_intent_id": "delivery-001",
        "campaign_id": "campaign-001",
        "content_id": "content-001",
        "provider": "META",
        "channel": "FACEBOOK",
        "asset_id": "page-001",
        "authorization_id": "auth-001",
        "credential_ref": "credref:meta-page-001",
        "idempotency_key": "idem-001",
        "content_fingerprint": "content-fp-001",
        "policy_fingerprint": "policy-fp-001",
        "execution_authority": "NONE",
    }


def _result():
    return {
        "status": "SUCCEEDED",
        "provider": "META",
        "channel": "FACEBOOK",
        "provider_reference": "post-001",
        "provider_url": "https://provider.example.invalid/post-001",
        "external_delivery": "CONFIRMED",
        "execution_authority": "NONE",
        "request_headers": {
            "Authorization": "Bearer raw-secret-token",
            "X-Test": "ok",
        },
    }


def test_receipt_is_secret_safe_and_integrity_verifiable():
    receipt = build_delivery_receipt(
        delivery=_delivery(),
        result=_result(),
        recorded_at="2026-08-30T00:30:00+09:00",
    )

    assert receipt["delivery_intent_id"] == "delivery-001"
    assert receipt["status"] == "SUCCEEDED"
    assert receipt["provider_reference"] == "post-001"
    assert receipt["execution_authority"] == "NONE"
    assert "raw-secret-token" not in repr(receipt)
    assert receipt["fingerprint"]
    assert verify_receipt_integrity(receipt)["valid"] is True


def test_receipt_tamper_is_detected():
    receipt = build_delivery_receipt(
        delivery=_delivery(),
        result=_result(),
        recorded_at="2026-08-30T00:30:00+09:00",
    )
    tampered = dict(receipt)
    tampered["status"] = "FAILED"

    result = verify_receipt_integrity(tampered)

    assert result["valid"] is False
    assert result["reason"] == "RECEIPT_FINGERPRINT_MISMATCH"


def test_receipt_store_is_append_only_and_rejects_conflicting_duplicate():
    store = ImmutableReceiptStore()
    receipt = build_delivery_receipt(
        delivery=_delivery(),
        result=_result(),
        recorded_at="2026-08-30T00:30:00+09:00",
    )

    first = store.append(receipt)
    assert first["appended"] is True

    same = store.append(dict(receipt))
    assert same["appended"] is False
    assert same["reason"] == "RECEIPT_ALREADY_EXISTS"

    conflicting = dict(receipt)
    conflicting["fingerprint"] = "different-fingerprint"
    conflict = store.append(conflicting)
    assert conflict["appended"] is False
    assert conflict["reason"] == "IMMUTABLE_RECEIPT_CONFLICT"

    assert store.count == 1


def test_audit_log_is_append_only_secret_safe_and_hash_chained():
    log = AppendOnlyAuditLog()

    first = log.append(
        event_type="DELIVERY_RESERVED",
        subject_id="delivery-001",
        payload={
            "credential_ref": "credref:meta-page-001",
            "authorization": "Bearer raw-secret-token",
        },
        recorded_at="2026-08-30T00:30:01+09:00",
    )
    second = log.append(
        event_type="DELIVERY_SUCCEEDED",
        subject_id="delivery-001",
        payload={"provider_reference": "post-001"},
        recorded_at="2026-08-30T00:30:02+09:00",
    )

    assert first["appended"] is True
    assert second["appended"] is True
    assert log.count == 2

    events = log.list_events()
    assert "raw-secret-token" not in repr(events)
    assert events[0]["previous_hash"] is None
    assert events[1]["previous_hash"] == events[0]["event_hash"]
    assert log.verify_chain()["valid"] is True


def test_audit_chain_tamper_is_detected():
    log = AppendOnlyAuditLog()
    log.append(
        event_type="DELIVERY_RESERVED",
        subject_id="delivery-001",
        payload={"value": 1},
        recorded_at="2026-08-30T00:30:01+09:00",
    )
    log.append(
        event_type="DELIVERY_SUCCEEDED",
        subject_id="delivery-001",
        payload={"value": 2},
        recorded_at="2026-08-30T00:30:02+09:00",
    )

    log._events[0]["payload"]["value"] = 999
    verification = log.verify_chain()

    assert verification["valid"] is False
    assert verification["reason"] == "AUDIT_CHAIN_TAMPER_DETECTED"


def test_receipt_and_audit_never_elevate_execution_authority():
    receipt = build_delivery_receipt(
        delivery=_delivery(),
        result=_result(),
        recorded_at="2026-08-30T00:30:00+09:00",
    )
    assert receipt["execution_authority"] == "NONE"

    log = AppendOnlyAuditLog()
    log.append(
        event_type="DELIVERY_SUCCEEDED",
        subject_id="delivery-001",
        payload={"execution_authority": "NONE"},
        recorded_at="2026-08-30T00:30:02+09:00",
    )
    assert log.list_events()[0]["payload"]["execution_authority"] == "NONE"


if __name__ == "__main__":
    test_receipt_is_secret_safe_and_integrity_verifiable()
    test_receipt_tamper_is_detected()
    test_receipt_store_is_append_only_and_rejects_conflicting_duplicate()
    test_audit_log_is_append_only_secret_safe_and_hash_chained()
    test_audit_chain_tamper_is_detected()
    test_receipt_and_audit_never_elevate_execution_authority()
    print("PHASE22_TASK12 = PASS")
