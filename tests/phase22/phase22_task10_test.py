from phase22_retry_reconciliation import (
    RetryPolicy,
    classify_retry_decision,
    reconcile_unknown_outcome,
)


def test_retry_policy_allows_only_network_5xx_429_and_caps_at_three_attempts():
    policy = RetryPolicy(max_attempts=3)

    allowed = [
        ("TRANSIENT_NETWORK", 1, True),
        ("TRANSIENT_PROVIDER_5XX", 1, True),
        ("RATE_LIMITED", 1, True),
        ("TRANSIENT_NETWORK", 2, True),
        ("TRANSIENT_NETWORK", 3, False),
    ]
    for error_code, attempt_number, expected in allowed:
        decision = classify_retry_decision(
            error_code=error_code,
            attempt_number=attempt_number,
            policy=policy,
        )
        assert decision["retry_allowed"] is expected

    blocked_codes = [
        "AUTHENTICATION_FAILED",
        "AUTHORIZATION_FAILED",
        "CONTENT_REJECTED",
        "CREDENTIAL_SCOPE_MISMATCH",
        "UNKNOWN_PROVIDER_ERROR",
    ]
    for error_code in blocked_codes:
        decision = classify_retry_decision(
            error_code=error_code,
            attempt_number=1,
            policy=policy,
        )
        assert decision["retry_allowed"] is False
        assert decision["reason"] == "NON_RETRYABLE_ERROR"


def test_retry_decision_requires_revalidation_before_each_retry():
    policy = RetryPolicy(max_attempts=3)

    decision = classify_retry_decision(
        error_code="TRANSIENT_NETWORK",
        attempt_number=1,
        policy=policy,
    )

    assert decision["retry_allowed"] is True
    assert decision["revalidation_required"] is True
    assert decision["required_checks"] == [
        "AUTHORIZATION",
        "WINDOW",
        "KILL_SWITCH",
        "IDEMPOTENCY",
        "PROVIDER_HEALTH",
        "RATE_LIMIT",
        "BUDGET",
    ]


def test_unknown_external_outcome_never_allows_blind_repost():
    result = reconcile_unknown_outcome(
        {
            "status": "UNKNOWN_EXTERNAL_OUTCOME",
            "provider": "META",
            "channel": "FACEBOOK",
            "idempotency_key": "idem-001",
            "provider_reference": None,
        },
        provider_lookup_result=None,
    )

    assert result["status"] == "REQUIRES_HUMAN_REVIEW"
    assert result["requires_reconciliation"] is True
    assert result["blind_repost_allowed"] is False
    assert result["retry_allowed"] is False


def test_unknown_outcome_reconciles_to_success_when_provider_confirms():
    result = reconcile_unknown_outcome(
        {
            "status": "UNKNOWN_EXTERNAL_OUTCOME",
            "provider": "WORDPRESS",
            "channel": "WORDPRESS",
            "idempotency_key": "idem-001",
            "provider_reference": None,
        },
        provider_lookup_result={
            "found": True,
            "provider_reference": "101",
            "provider_url": "https://cms.example.invalid/post-101",
        },
    )

    assert result["status"] == "SUCCEEDED"
    assert result["reason"] == "RECONCILED_PROVIDER_CONFIRMED"
    assert result["provider_reference"] == "101"
    assert result["blind_repost_allowed"] is False
    assert result["execution_authority"] == "NONE"


def test_unknown_outcome_stays_human_review_when_provider_lookup_is_inconclusive():
    result = reconcile_unknown_outcome(
        {
            "status": "UNKNOWN_EXTERNAL_OUTCOME",
            "provider": "META",
            "channel": "INSTAGRAM",
            "idempotency_key": "idem-002",
        },
        provider_lookup_result={
            "found": False,
            "definitive": False,
        },
    )

    assert result["status"] == "REQUIRES_HUMAN_REVIEW"
    assert result["reason"] == "RECONCILIATION_INCONCLUSIVE"
    assert result["retry_allowed"] is False
    assert result["blind_repost_allowed"] is False


def test_definitive_provider_absence_can_allow_fresh_human_authorized_attempt_only():
    result = reconcile_unknown_outcome(
        {
            "status": "UNKNOWN_EXTERNAL_OUTCOME",
            "provider": "META",
            "channel": "FACEBOOK",
            "idempotency_key": "idem-003",
        },
        provider_lookup_result={
            "found": False,
            "definitive": True,
        },
    )

    assert result["status"] == "REQUIRES_HUMAN_REVIEW"
    assert result["reason"] == "PROVIDER_CONFIRMED_ABSENCE"
    assert result["retry_allowed"] is False
    assert result["blind_repost_allowed"] is False
    assert result["fresh_human_authorization_required"] is True
    assert result["execution_authority"] == "NONE"


if __name__ == "__main__":
    test_retry_policy_allows_only_network_5xx_429_and_caps_at_three_attempts()
    test_retry_decision_requires_revalidation_before_each_retry()
    test_unknown_external_outcome_never_allows_blind_repost()
    test_unknown_outcome_reconciles_to_success_when_provider_confirms()
    test_unknown_outcome_stays_human_review_when_provider_lookup_is_inconclusive()
    test_definitive_provider_absence_can_allow_fresh_human_authorized_attempt_only()
    print("PHASE22_TASK10 = PASS")
