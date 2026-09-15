from phase22_authorization_window import (
    build_canary_window,
    validate_canary_window,
    validate_single_delivery_authorization,
)


def _base_window():
    return {
        "window_id": "win-001",
        "campaign_id": "cmp-001",
        "authorization_id": "auth-001",
        "authorized_by": "human-001",
        "allowed_channels": ["FACEBOOK"],
        "allowed_providers": ["META"],
        "allowed_asset_ids": ["page-001"],
        "max_publish_count": 2,
        "used_publish_count": 0,
        "budget_ceiling": 100.0,
        "used_budget": 0.0,
        "valid_from": "2026-08-29T00:00:00Z",
        "expires_at": "2026-08-30T00:00:00Z",
        "status": "ACTIVE",
        "evidence_refs": ["ev-001"],
    }


def _delivery():
    return {
        "campaign_id": "cmp-001",
        "channel": "FACEBOOK",
        "provider": "META",
        "asset_id": "page-001",
    }


def _base_auth():
    return {
        "authorization_id": "auth-001",
        "authorized_by": "human-001",
        "actor_type": "HUMAN",
        "content_id": "content-001",
        "provider": "META",
        "channel": "FACEBOOK",
        "asset_id": "page-001",
        "issued_at": "2026-08-29T07:00:00Z",
        "expires_at": "2026-08-29T09:00:00Z",
        "status": "ACTIVE",
        "revoked": False,
        "evidence_refs": ["ev-auth-001"],
    }


def test_single_delivery_authorization_requires_human_active_evidence():
    result = validate_single_delivery_authorization(
        _base_auth(),
        "2026-08-29T08:00:00Z",
    )
    assert result["allowed"] is True
    assert result["reason"] == "AUTHORIZATION_ALLOWED"

    expired = _base_auth()
    expired["expires_at"] = "2026-08-29T07:30:00Z"
    assert validate_single_delivery_authorization(
        expired,
        "2026-08-29T08:00:00Z",
    )["reason"] == "AUTHORIZATION_EXPIRED"

    revoked = _base_auth()
    revoked["revoked"] = True
    assert validate_single_delivery_authorization(
        revoked,
        "2026-08-29T08:00:00Z",
    )["reason"] == "AUTHORIZATION_REVOKED"

    non_human = _base_auth()
    non_human["actor_type"] = "AI"
    assert validate_single_delivery_authorization(
        non_human,
        "2026-08-29T08:00:00Z",
    )["reason"] == "HUMAN_AUTHORIZATION_REQUIRED"

    missing_evidence = _base_auth()
    missing_evidence["evidence_refs"] = []
    assert validate_single_delivery_authorization(
        missing_evidence,
        "2026-08-29T08:00:00Z",
    )["reason"] == "AUTHORIZATION_EVIDENCE_REQUIRED"


def test_window_allows_only_bounded_active_scope():
    window = build_canary_window(_base_window())
    result = validate_canary_window(
        window,
        _delivery(),
        "2026-08-29T08:00:00Z",
    )
    assert result["allowed"] is True
    assert result["reason"] == "WINDOW_ALLOWED"


def test_window_fail_closed_for_expired_exhausted_and_scope_mismatch():
    expired = _base_window()
    expired["expires_at"] = "2026-08-29T07:00:00Z"
    assert validate_canary_window(
        build_canary_window(expired),
        _delivery(),
        "2026-08-29T08:00:00Z",
    )["reason"] == "WINDOW_EXPIRED"

    exhausted = _base_window()
    exhausted["used_publish_count"] = exhausted["max_publish_count"]
    assert validate_canary_window(
        build_canary_window(exhausted),
        _delivery(),
        "2026-08-29T08:00:00Z",
    )["reason"] == "WINDOW_EXHAUSTED"

    wrong_scope = _delivery()
    wrong_scope["asset_id"] = "page-999"
    assert validate_canary_window(
        build_canary_window(_base_window()),
        wrong_scope,
        "2026-08-29T08:00:00Z",
    )["reason"] == "ASSET_SCOPE_MISMATCH"


def test_window_requires_evidence_and_valid_fingerprint():
    no_evidence = _base_window()
    no_evidence["evidence_refs"] = []
    try:
        build_canary_window(no_evidence)
    except ValueError as exc:
        assert str(exc) == "MISSING_WINDOW_EVIDENCE"
    else:
        raise AssertionError("missing evidence must fail closed")

    window = build_canary_window(_base_window())
    window["used_budget"] = 1.0
    result = validate_canary_window(
        window,
        _delivery(),
        "2026-08-29T08:00:00Z",
    )
    assert result["allowed"] is False
    assert result["reason"] == "WINDOW_FINGERPRINT_MISMATCH"


if __name__ == "__main__":
    test_single_delivery_authorization_requires_human_active_evidence()
    test_window_allows_only_bounded_active_scope()
    test_window_fail_closed_for_expired_exhausted_and_scope_mismatch()
    test_window_requires_evidence_and_valid_fingerprint()
    print("PHASE22_TASK2 = PASS")
