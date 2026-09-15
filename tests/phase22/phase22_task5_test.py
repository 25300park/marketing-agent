from phase22_meta_facebook_adapter import MetaFacebookAdapter
from phase22_provider_base import MockProviderTransport


def _request():
    return {
        "mode": "CANARY",
        "provider": "META",
        "channel": "FACEBOOK",
        "asset_id": "page-001",
        "operation": "PUBLISH",
        "content": {
            "message": "Phase 22 controlled real delivery test",
        },
        "credential_ref": "credref:meta-page-001",
    }


def test_facebook_prepare_is_secret_free_and_asset_bound():
    transport = MockProviderTransport()
    adapter = MetaFacebookAdapter(
        transport=transport,
        config={
            "api_base": "https://graph.example.invalid",
            "api_version": "vTEST",
            "asset_registry": {
                "page-001": {"provider_asset_id": "provider-page-001"}
            },
        },
    )

    prepared = adapter.prepare_delivery(_request())

    assert prepared["provider"] == "META"
    assert prepared["channel"] == "FACEBOOK"
    assert prepared["asset_id"] == "page-001"
    assert prepared["provider_asset_id"] == "provider-page-001"
    assert prepared["method"] == "POST"
    assert "secret" not in str(prepared).lower()
    assert "token" not in str(prepared).lower()


def test_facebook_execute_injects_secret_only_at_transport_boundary():
    transport = MockProviderTransport([
        {"status_code": 200, "json": {"id": "fb-post-001"}}
    ])
    adapter = MetaFacebookAdapter(
        transport=transport,
        config={
            "api_base": "https://graph.example.invalid",
            "api_version": "vTEST",
            "asset_registry": {
                "page-001": {"provider_asset_id": "provider-page-001"}
            },
        },
    )

    prepared = adapter.prepare_delivery(_request())
    result = adapter.execute_delivery(prepared, "super-secret-token")

    assert result["status"] == "SUCCEEDED"
    assert result["provider_reference"] == "fb-post-001"
    assert transport.request_count == 1

    recorded = transport.requests[0]
    assert recorded["headers"]["Authorization"] == "[REDACTED]"
    assert "super-secret-token" not in str(recorded)
    assert "super-secret-token" not in str(result)


def test_facebook_errors_normalize_to_canonical_codes():
    cases = [
        (401, "AUTHENTICATION_FAILED"),
        (403, "AUTHORIZATION_FAILED"),
        (429, "RATE_LIMITED"),
        (500, "TRANSIENT_PROVIDER_5XX"),
        (503, "TRANSIENT_PROVIDER_5XX"),
    ]

    for status_code, expected_code in cases:
        transport = MockProviderTransport([
            {
                "status_code": status_code,
                "body": {
                    "message": "provider failure",
                    "token": "super-secret-token",
                },
            }
        ])
        adapter = MetaFacebookAdapter(
            transport=transport,
            config={
                "api_base": "https://graph.example.invalid",
                "api_version": "vTEST",
                "asset_registry": {
                    "page-001": {"provider_asset_id": "provider-page-001"}
                },
            },
        )

        prepared = adapter.prepare_delivery(_request())
        result = adapter.execute_delivery(prepared, "super-secret-token")

        assert result["status"] == "FAILED"
        assert result["error_code"] == expected_code
        assert "super-secret-token" not in str(result)


def test_facebook_unknown_asset_fails_before_transport():
    transport = MockProviderTransport()
    adapter = MetaFacebookAdapter(
        transport=transport,
        config={
            "api_base": "https://graph.example.invalid",
            "api_version": "vTEST",
            "asset_registry": {},
        },
    )

    try:
        adapter.prepare_delivery(_request())
    except ValueError as exc:
        assert str(exc) == "FACEBOOK_ASSET_NOT_REGISTERED"
    else:
        raise AssertionError("unknown asset must fail closed")

    assert transport.request_count == 0


if __name__ == "__main__":
    test_facebook_prepare_is_secret_free_and_asset_bound()
    test_facebook_execute_injects_secret_only_at_transport_boundary()
    test_facebook_errors_normalize_to_canonical_codes()
    test_facebook_unknown_asset_fails_before_transport()
    print("PHASE22_TASK5 = PASS")
