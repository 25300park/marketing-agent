from phase22_provider_base import (
    MockProviderTransport,
    RealProviderTransport,
    assert_real_canary_enabled,
    normalize_transport_error,
)


def test_mock_transport_is_zero_network_and_deterministic():
    transport = MockProviderTransport([
        {"status_code": 200, "json": {"id": "provider-001"}}
    ])
    result = transport.request(
        "POST",
        "https://provider.invalid/test",
        {"Authorization": "Bearer secret"},
        {"message": "hello"},
    )
    assert result["status_code"] == 200
    assert result["json"]["id"] == "provider-001"
    assert transport.request_count == 1
    assert transport.network_used is False


def test_real_transport_requires_explicit_real_canary_enablement():
    try:
        assert_real_canary_enabled({})
    except RuntimeError as exc:
        assert str(exc) == "REAL_CANARY_NOT_EXPLICITLY_ENABLED"
    else:
        raise AssertionError("real canary must fail closed by default")

    assert_real_canary_enabled({"PHASE22_REAL_CANARY_ENABLED": "1"})


def test_transport_error_taxonomy_is_canonical_and_secret_safe():
    cases = [
        (429, "RATE_LIMITED"),
        (500, "TRANSIENT_PROVIDER_5XX"),
        (503, "TRANSIENT_PROVIDER_5XX"),
        (401, "AUTHENTICATION_FAILED"),
        (403, "AUTHORIZATION_FAILED"),
    ]
    for status_code, expected in cases:
        normalized = normalize_transport_error({
            "status_code": status_code,
            "body": {
                "message": "provider failure",
                "token": "super-secret-token",
                "authorization": "Bearer abc",
            },
        })
        assert normalized["error_code"] == expected
        rendered = str(normalized)
        assert "super-secret-token" not in rendered
        assert "Bearer abc" not in rendered


def test_real_transport_constructor_does_not_imply_authority():
    transport = RealProviderTransport(
        env={"PHASE22_REAL_CANARY_ENABLED": "1"}
    )
    assert transport.execution_authority == "NONE"
    assert transport.mode == "CANARY"


if __name__ == "__main__":
    test_mock_transport_is_zero_network_and_deterministic()
    test_real_transport_requires_explicit_real_canary_enablement()
    test_transport_error_taxonomy_is_canonical_and_secret_safe()
    test_real_transport_constructor_does_not_imply_authority()
    print("PHASE22_TASK4 = PASS")
