from phase22_provider_base import MockProviderTransport
from phase22_wordpress_adapter import WordPressAdapter


def _request():
    return {
        "mode": "CANARY",
        "provider": "WORDPRESS",
        "channel": "WORDPRESS",
        "asset_id": "wordpress-site-001",
        "operation": "PUBLISH",
        "content": {
            "title": "Phase 22 controlled real delivery test",
            "content": "<p>Controlled WordPress CANARY post.</p>",
            "excerpt": "Phase 22 canary",
        },
        "credential_ref": "credref:wordpress-site-001",
    }


def _config():
    return {
        "asset_registry": {
            "wordpress-site-001": {
                "site_origin": "https://cms.example.invalid",
                "posts_path": "/wp-json/wp/v2/posts",
            }
        }
    }


def test_wordpress_prepare_is_origin_bound_and_secret_free():
    transport = MockProviderTransport()
    adapter = WordPressAdapter(transport=transport, config=_config())

    prepared = adapter.prepare_delivery(_request())

    assert prepared["provider"] == "WORDPRESS"
    assert prepared["channel"] == "WORDPRESS"
    assert prepared["asset_id"] == "wordpress-site-001"
    assert prepared["method"] == "POST"
    assert prepared["url"] == "https://cms.example.invalid/wp-json/wp/v2/posts"
    assert prepared["json_body"]["status"] == "publish"
    rendered = str(prepared).lower()
    assert "super-secret" not in rendered
    assert "bearer " not in rendered


def test_wordpress_execute_injects_secret_only_at_transport_boundary():
    transport = MockProviderTransport([
        {
            "status_code": 201,
            "json": {
                "id": 101,
                "link": "https://cms.example.invalid/post-101",
            },
        }
    ])
    adapter = WordPressAdapter(transport=transport, config=_config())

    prepared = adapter.prepare_delivery(_request())
    result = adapter.execute_delivery(prepared, "super-secret-token")

    assert result["status"] == "SUCCEEDED"
    assert result["provider_reference"] == "101"
    assert result["provider_url"] == "https://cms.example.invalid/post-101"
    assert transport.request_count == 1

    recorded = transport.requests[0]
    assert recorded["headers"]["Authorization"] == "[REDACTED]"
    assert "super-secret-token" not in str(recorded)
    assert "super-secret-token" not in str(result)


def test_wordpress_provider_errors_are_canonical_and_secret_safe():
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
                    "message": "wordpress failure",
                    "password": "super-secret-token",
                },
            }
        ])
        adapter = WordPressAdapter(transport=transport, config=_config())

        prepared = adapter.prepare_delivery(_request())
        result = adapter.execute_delivery(prepared, "super-secret-token")

        assert result["status"] == "FAILED"
        assert result["error_code"] == expected_code
        assert "super-secret-token" not in str(result)


def test_wordpress_unknown_asset_fails_before_transport():
    transport = MockProviderTransport()
    adapter = WordPressAdapter(
        transport=transport,
        config={"asset_registry": {}},
    )

    try:
        adapter.prepare_delivery(_request())
    except ValueError as exc:
        assert str(exc) == "WORDPRESS_SITE_NOT_REGISTERED"
    else:
        raise AssertionError("unknown WordPress site must fail closed")

    assert transport.request_count == 0


def test_wordpress_rejects_non_canary_execution():
    transport = MockProviderTransport()
    adapter = WordPressAdapter(transport=transport, config=_config())
    request = _request()
    request["mode"] = "LIVE"

    try:
        adapter.prepare_delivery(request)
    except ValueError as exc:
        assert str(exc) == "WORDPRESS_CANARY_MODE_REQUIRED"
    else:
        raise AssertionError("WordPress LIVE must not be enabled by adapter")

    assert transport.request_count == 0


if __name__ == "__main__":
    test_wordpress_prepare_is_origin_bound_and_secret_free()
    test_wordpress_execute_injects_secret_only_at_transport_boundary()
    test_wordpress_provider_errors_are_canonical_and_secret_safe()
    test_wordpress_unknown_asset_fails_before_transport()
    test_wordpress_rejects_non_canary_execution()
    print("PHASE22_TASK7 = PASS")
