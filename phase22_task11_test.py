from phase22_kill_circuit import (
    KillSwitchRegistry,
    CircuitBreakerRegistry,
    evaluate_delivery_safety_gate,
)


def _delivery():
    return {
        "campaign_id": "campaign-001",
        "provider": "META",
        "channel": "FACEBOOK",
    }


def test_kill_switch_blocks_global_scope():
    kills = KillSwitchRegistry()
    circuits = CircuitBreakerRegistry()

    kills.activate("GLOBAL", "*", reason="incident")

    result = evaluate_delivery_safety_gate(
        delivery=_delivery(),
        kill_switches=kills,
        circuit_breakers=circuits,
    )

    assert result["allowed"] is False
    assert result["reason"] == "KILL_SWITCH_ACTIVE"
    assert result["matched_scope"] == "GLOBAL"


def test_kill_switch_blocks_provider_channel_and_campaign_scopes():
    cases = [
        ("PROVIDER", "META", "PROVIDER"),
        ("CHANNEL", "FACEBOOK", "CHANNEL"),
        ("CAMPAIGN", "campaign-001", "CAMPAIGN"),
    ]

    for scope_type, scope_value, expected_scope in cases:
        kills = KillSwitchRegistry()
        circuits = CircuitBreakerRegistry()
        kills.activate(scope_type, scope_value, reason="safety")

        result = evaluate_delivery_safety_gate(
            delivery=_delivery(),
            kill_switches=kills,
            circuit_breakers=circuits,
        )

        assert result["allowed"] is False
        assert result["reason"] == "KILL_SWITCH_ACTIVE"
        assert result["matched_scope"] == expected_scope


def test_unrelated_kill_switch_does_not_block():
    kills = KillSwitchRegistry()
    circuits = CircuitBreakerRegistry()

    kills.activate("CAMPAIGN", "campaign-other", reason="other incident")

    result = evaluate_delivery_safety_gate(
        delivery=_delivery(),
        kill_switches=kills,
        circuit_breakers=circuits,
    )

    assert result["allowed"] is True
    assert result["reason"] == "SAFETY_GATE_ALLOWED"


def test_circuit_breaker_opens_after_threshold_and_blocks_provider_channel():
    kills = KillSwitchRegistry()
    circuits = CircuitBreakerRegistry(failure_threshold=3)

    circuits.record_failure("META", "FACEBOOK", "TRANSIENT_PROVIDER_5XX")
    circuits.record_failure("META", "FACEBOOK", "TRANSIENT_PROVIDER_5XX")
    assert circuits.get_state("META", "FACEBOOK")["state"] == "CLOSED"

    circuits.record_failure("META", "FACEBOOK", "TRANSIENT_PROVIDER_5XX")
    assert circuits.get_state("META", "FACEBOOK")["state"] == "OPEN"

    result = evaluate_delivery_safety_gate(
        delivery=_delivery(),
        kill_switches=kills,
        circuit_breakers=circuits,
    )

    assert result["allowed"] is False
    assert result["reason"] == "CIRCUIT_BREAKER_OPEN"


def test_success_resets_closed_circuit_failure_count():
    circuits = CircuitBreakerRegistry(failure_threshold=3)

    circuits.record_failure("META", "FACEBOOK", "TRANSIENT_NETWORK")
    circuits.record_failure("META", "FACEBOOK", "RATE_LIMITED")
    state = circuits.get_state("META", "FACEBOOK")
    assert state["failure_count"] == 2
    assert state["state"] == "CLOSED"

    circuits.record_success("META", "FACEBOOK")
    state = circuits.get_state("META", "FACEBOOK")
    assert state["failure_count"] == 0
    assert state["state"] == "CLOSED"


def test_non_retryable_security_failure_opens_immediately_fail_closed():
    kills = KillSwitchRegistry()
    circuits = CircuitBreakerRegistry(failure_threshold=3)

    circuits.record_failure("META", "FACEBOOK", "AUTHENTICATION_FAILED")
    state = circuits.get_state("META", "FACEBOOK")

    assert state["state"] == "OPEN"
    assert state["reason"] == "SECURITY_SENSITIVE_FAILURE"

    result = evaluate_delivery_safety_gate(
        delivery=_delivery(),
        kill_switches=kills,
        circuit_breakers=circuits,
    )

    assert result["allowed"] is False
    assert result["reason"] == "CIRCUIT_BREAKER_OPEN"


def test_gate_preserves_zero_authority_elevation():
    kills = KillSwitchRegistry()
    circuits = CircuitBreakerRegistry()

    result = evaluate_delivery_safety_gate(
        delivery=_delivery(),
        kill_switches=kills,
        circuit_breakers=circuits,
    )

    assert result["allowed"] is True
    assert result["execution_authority"] == "NONE"


if __name__ == "__main__":
    test_kill_switch_blocks_global_scope()
    test_kill_switch_blocks_provider_channel_and_campaign_scopes()
    test_unrelated_kill_switch_does_not_block()
    test_circuit_breaker_opens_after_threshold_and_blocks_provider_channel()
    test_success_resets_closed_circuit_failure_count()
    test_non_retryable_security_failure_opens_immediately_fail_closed()
    test_gate_preserves_zero_authority_elevation()
    print("PHASE22_TASK11 = PASS")
