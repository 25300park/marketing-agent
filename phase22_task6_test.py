from phase22_meta_instagram_adapter import MetaInstagramAdapter
from phase22_provider_base import MockProviderTransport


def _request():
    return {
        "mode": "CANARY",
        "provider": "META",
        "channel": "INSTAGRAM",
        "asset_id": "instagram-001",
        "operation": "PUBLISH",
        "content": {
            "caption": "Phase 22 controlled real delivery test",
            "media_url": "https://media.example.invalid/image-001.jpg",
        },
        "credential_ref": "credref:meta-instagram-001",
    }


def _config():
    return {
        "api_base": "https://graph.example.invalid",
        "api_version": "vTEST",
        "asset_registry": {
            "instagram-001": {
                "provider_asset_id": "ig-user-001",
            }
        },
    }


def test_instagram_prepare_is_secret_free_and_asset_bound():
    transport = MockProviderTransport()
    adapter = MetaInstagramAdapter(transport=transport, config=_config())

    prepared = adapter.prepare_delivery(_request())

    assert prepared["provider"] == "META"
    assert prepared["channel"] == "INSTAGRAM"
    assert prepared["asset_id"] == "instagram-001"
    assert prepared["provider_asset_id"] == "ig-user-001"
    assert prepared["operation"] == "PUBLISH"
    assert prepared["media_url"] == "https://media.example.invalid/image-001.jpg"
    rendered = str(prepared).lower()
    assert "super-secret" not in rendered
    assert "bearer " not in rendered


def test_instagram_execute_uses_creation_then_publish_without_secret_leakage():
    transport = MockProviderTransport([
        {"status_code": 200, "json": {"id": "creation-001"}},
        {"status_code": 200, "json": {"id": "ig-post-001"}},
    ])
    adapter = MetaInstagramAdapter(transport=transport, config=_config())

    prepared = adapter.prepare_delivery(_request())
    result = adapter.execute_delivery(prepared, "super-secret-token")

    assert result["status"] == "SUCCEEDED"
    assert result["provider_reference"] == "ig-post-001"
    assert result["creation_reference"] == "creation-001"
    assert transport.request_count == 2

    for recorded in transport.requests:
        assert recorded["headers"]["Authorization"] == "[REDACTED]"
        assert "super-secret-token" not in str(recorded)
    assert "super-secret-token" not in str(result)


def test_instagram_creation_failure_stops_before_publish():
    transport = MockProviderTransport([
        {
            "status_code": 429,
            "body": {
                "message": "rate limited",
                "token": "super-secret-token",
            },
        }
    ])
    adapter = MetaInstagramAdapter(transport=transport, config=_config())

    prepared = adapter.prepare_delivery(_request())
    result = adapter.execute_delivery(prepared, "super-secret-token")

    assert result["status"] == "FAILED"
    assert result["error_code"] == "RATE_LIMITED"
    assert result["stage"] == "MEDIA_CREATION"
    assert transport.request_count == 1
    assert "super-secret-token" not in str(result)


def test_instagram_publish_failure_is_canonical():
    transport = MockProviderTransport([
        {"status_code": 200, "json": {"id": "creation-002"}},
        {
            "status_code": 503,
            "body": {
                "message": "provider unavailable",
                "authorization": "Bearer super-secret-token",
            },
        },
    ])
    adapter = MetaInstagramAdapter(transport=transport, config=_config())

    prepared = adapter.prepare_delivery(_request())
    result = adapter.execute_delivery(prepared, "super-secret-token")

    assert result["status"] == "FAILED"
    assert result["error_code"] == "TRANSIENT_PROVIDER_5XX"
    assert result["stage"] == "MEDIA_PUBLISH"
    assert transport.request_count == 2
    assert "super-secret-token" not in str(result)


def test_instagram_unknown_asset_fails_before_transport():
    transport = MockProviderTransport()
    config = _config()
    config["asset_registry"] = {}
    adapter = MetaInstagramAdapter(transport=transport, config=config)

    try:
        adapter.prepare_delivery(_request())
    except ValueError as exc:
        assert str(exc) == "INSTAGRAM_ASSET_NOT_REGISTERED"
    else:
        raise AssertionError("unknown asset must fail closed")

    assert transport.request_count == 0


if __name__ == "__main__":
    test_instagram_prepare_is_secret_free_and_asset_bound()
    test_instagram_execute_uses_creation_then_publish_without_secret_leakage()
    test_instagram_creation_failure_stops_before_publish()
    test_instagram_publish_failure_is_canonical()
    test_instagram_unknown_asset_fails_before_transport()
    print("PHASE22_TASK6 = PASS")
