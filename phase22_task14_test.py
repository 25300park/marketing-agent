from phase22_real_canary_harness import (
    RealCanaryHarness,
    validate_real_canary_request,
)


CONFIRMATION = "I_AUTHORIZE_PHASE22_REAL_CANARY"


def _request():
    return {
        "mode": "CANARY",
        "provider": "META",
        "channel": "FACEBOOK",
        "campaign_id": "campaign-001",
        "delivery_intent_id": "delivery-001",
        "credential_ref": "credref:meta-page-001",
        "human_confirmation": CONFIRMATION,
        "execution_authority": "NONE",
    }


def test_default_environment_blocks_real_canary():
    result = validate_real_canary_request(
        request=_request(),
        env={},
        allow_network=True,
    )
    assert result["allowed"] is False
    assert result["reason"] == "REAL_CANARY_NOT_EXPLICITLY_ENABLED"
    assert result["execution_authority"] == "NONE"


def test_human_confirmation_is_mandatory():
    request = _request()
    request["human_confirmation"] = "yes"

    result = validate_real_canary_request(
        request=request,
        env={"PHASE22_REAL_CANARY_ENABLED": "1"},
        allow_network=True,
    )

    assert result["allowed"] is False
    assert result["reason"] == "EXPLICIT_HUMAN_CONFIRMATION_REQUIRED"


def test_live_mode_is_forbidden():
    request = _request()
    request["mode"] = "LIVE"

    result = validate_real_canary_request(
        request=request,
        env={"PHASE22_REAL_CANARY_ENABLED": "1"},
        allow_network=True,
    )

    assert result["allowed"] is False
    assert result["reason"] == "CANARY_MODE_REQUIRED"


def test_network_permission_is_explicit_and_separate():
    result = validate_real_canary_request(
        request=_request(),
        env={"PHASE22_REAL_CANARY_ENABLED": "1"},
        allow_network=False,
    )

    assert result["allowed"] is False
    assert result["reason"] == "REAL_NETWORK_NOT_EXPLICITLY_AUTHORIZED"


def test_supported_real_canary_targets_are_bounded():
    valid_targets = [
        ("META", "FACEBOOK"),
        ("META", "INSTAGRAM"),
        ("WORDPRESS", "WORDPRESS"),
    ]

    for provider, channel in valid_targets:
        request = _request()
        request["provider"] = provider
        request["channel"] = channel
        if provider == "WORDPRESS":
            request["credential_ref"] = "credref:wordpress-site-001"

        result = validate_real_canary_request(
            request=request,
            env={"PHASE22_REAL_CANARY_ENABLED": "1"},
            allow_network=True,
        )
        assert result["allowed"] is True, (provider, channel, result)

    request = _request()
    request["provider"] = "YOUTUBE"
    request["channel"] = "YOUTUBE"
    result = validate_real_canary_request(
        request=request,
        env={"PHASE22_REAL_CANARY_ENABLED": "1"},
        allow_network=True,
    )
    assert result["allowed"] is False
    assert result["reason"] == "REAL_CANARY_TARGET_NOT_ALLOWED"


def test_raw_secret_in_request_is_rejected():
    request = _request()
    request["token"] = "raw-secret-token"

    result = validate_real_canary_request(
        request=request,
        env={"PHASE22_REAL_CANARY_ENABLED": "1"},
        allow_network=True,
    )

    assert result["allowed"] is False
    assert result["reason"] == "RAW_SECRET_INPUT_FORBIDDEN"
    assert "raw-secret-token" not in repr(result)


def test_harness_uses_injected_executor_and_never_elevates_authority():
    calls = []

    def fake_executor(request):
        calls.append(dict(request))
        return {
            "status": "SUCCEEDED",
            "provider_reference": "fake-post-001",
            "external_delivery": "CONFIRMED",
            "execution_authority": "NONE",
        }

    harness = RealCanaryHarness(
        env={"PHASE22_REAL_CANARY_ENABLED": "1"},
        allow_network=True,
        executor=fake_executor,
    )

    result = harness.execute(_request())

    assert result["status"] == "SUCCEEDED"
    assert result["provider_reference"] == "fake-post-001"
    assert result["execution_authority"] == "NONE"
    assert len(calls) == 1


def test_blocked_request_never_calls_executor():
    calls = []

    def fake_executor(request):
        calls.append(dict(request))
        return {"status": "SUCCEEDED"}

    harness = RealCanaryHarness(
        env={},
        allow_network=True,
        executor=fake_executor,
    )

    result = harness.execute(_request())

    assert result["status"] == "BLOCKED"
    assert result["reason"] == "REAL_CANARY_NOT_EXPLICITLY_ENABLED"
    assert calls == []


if __name__ == "__main__":
    test_default_environment_blocks_real_canary()
    test_human_confirmation_is_mandatory()
    test_live_mode_is_forbidden()
    test_network_permission_is_explicit_and_separate()
    test_supported_real_canary_targets_are_bounded()
    test_raw_secret_in_request_is_rejected()
    test_harness_uses_injected_executor_and_never_elevates_authority()
    test_blocked_request_never_calls_executor()
    print("PHASE22_TASK14 = PASS")
