from __future__ import annotations

from facebook_graph_transport import FacebookTransportError, FacebookTransportResult
from facebook_real_publisher_adapter import FacebookRealPublisherAdapter
from src.foundations.publishing_contracts import EXECUTION_MODE_LIVE, sha256_json


class FakeTransport:
    def __init__(self, result=None, error=None):
        self.result = result
        self.error = error
        self.calls = []

    def publish_page_post(self, **kwargs):
        self.calls.append(dict(kwargs))
        if self.error is not None:
            raise self.error
        return self.result


class FakeCredentialResolver:
    def __init__(self, secret="FAKE_SECRET"):
        self.secret = secret
        self.calls = []

    def resolve(self, channel, credential_ref, credential_metadata=None):
        self.calls.append(
            {
                "channel": channel,
                "credential_ref": credential_ref,
                "credential_metadata": credential_metadata,
            }
        )
        return {"secret": self.secret}


def request_fixture():
    preview = {
        "adapter": "META_FACEBOOK",
        "target_ref": "123456789",
        "method": "POST",
        "resource": "/{page-id}/feed",
        "body": {
            "message": "hello from governed runtime",
            "published": False,
        },
        "asset_ids": [],
        "execute": False,
    }
    return {
        "request_id": "EXEC-" + ("a" * 64),
        "execution_mode": EXECUTION_MODE_LIVE,
        "channel": "FACEBOOK",
        "job_id": "JOB-1",
        "campaign_id": "CAMPAIGN-1",
        "content_id": "CONTENT-1",
        "content_version": 1,
        "content_hash": "b" * 64,
        "approval_id": "APPROVAL-1",
        "target_ref": "123456789",
        "preview_payload": preview,
        "preview_payload_hash": sha256_json(preview),
        "idempotency_key": "c" * 64,
        "publisher_agent_id": "10",
        "asset_snapshot": [],
        "credential_ref": "credential-ref://facebook/page-publisher-primary",
        "credential_context": {
            "valid": True,
            "secret_resolved": False,
            "network_used": False,
        },
        "metadata": {},
    }


def assert_canonical_success(result):
    required = {
        "request_id",
        "adapter_id",
        "channel",
        "status",
        "execution_mode",
        "idempotency_key",
        "provider_reference",
        "message",
        "error_code",
        "retryable",
        "executed_at",
        "network_used",
    }
    assert required.issubset(result.keys()), result.keys()
    assert result["status"] == "SUCCESS"
    assert result["execution_mode"] == "LIVE"
    assert result["channel"] == "FACEBOOK"
    assert result["network_used"] is True
    assert result["retryable"] is False
    assert result["error_code"] == ""


def main():
    request = request_fixture()
    secret = "FAKE_SECRET_NEVER_PERSIST"

    transport = FakeTransport(
        result=FacebookTransportResult(
            provider="FACEBOOK",
            provider_post_id="123_456",
            network_used=True,
            idempotency_key=request["idempotency_key"],
            receipt_metadata={
                "provider": "FACEBOOK",
                "provider_post_id": "123_456",
                "status_code": 200,
            },
        )
    )
    resolver = FakeCredentialResolver(secret=secret)
    adapter = FacebookRealPublisherAdapter(
        transport=transport,
        credential_resolver=resolver,
        timeout_seconds=8.0,
    )

    caps = adapter.capabilities()
    assert caps["adapter_id"] == "LIVE_FACEBOOK"
    assert caps["channel"] == "FACEBOOK"
    assert caps["execution_mode"] == "LIVE"
    assert caps["network_allowed"] is True
    assert caps["mock_only"] is False
    assert caps["supports_idempotency"] is True
    assert caps["resolves_credentials"] is True
    print("D19_R2_C_CAPABILITIES_PASS = True")

    # Base execute() must not silently perform live work.
    try:
        adapter.execute(request)
    except ValueError as exc:
        assert str(exc) == "NETWORK_MODE_FORBIDDEN"
    else:
        raise AssertionError("execute(request) must fail closed for live adapter")
    print("D19_R2_C_BASE_EXECUTE_FAIL_CLOSED_PASS = True")

    result = adapter.execute_live(
        request,
        credential_ref="credential-ref://facebook/page-publisher-primary",
        credential_metadata={"source": "test-only"},
    )
    assert_canonical_success(result)
    assert result["request_id"] == request["request_id"]
    assert result["idempotency_key"] == request["idempotency_key"]
    assert result["provider_reference"] == "facebook://123_456"
    assert len(transport.calls) == 1
    call = transport.calls[0]
    assert call["credential"] == secret
    assert call["page_id"] == request["target_ref"]
    assert call["prepared_payload"] == {
        "message": "hello from governed runtime",
    }
    assert "published" not in call["prepared_payload"]
    assert "execute" not in call["prepared_payload"]
    assert "adapter" not in call["prepared_payload"]
    assert call["idempotency_key"] == request["idempotency_key"]
    assert call["timeout_seconds"] == 8.0
    assert len(resolver.calls) == 1
    assert secret not in repr(result)
    assert secret not in str(result)
    print("D19_R2_C_SUCCESS_MAPPING_PASS = True")

    # No internal retry.
    retry_transport = FakeTransport(
        error=FacebookTransportError(
            category="RATE_LIMIT",
            retryable=True,
            safe_message="safe rate limit",
            status_code=429,
        )
    )
    retry_adapter = FacebookRealPublisherAdapter(
        transport=retry_transport,
        credential_resolver=FakeCredentialResolver(secret=secret),
    )
    retry_result = retry_adapter.execute_live(
        request,
        credential_ref="credential-ref://facebook/page-publisher-primary",
        credential_metadata=None,
    )
    assert len(retry_transport.calls) == 1
    assert retry_result["status"] == "FAILED"
    assert retry_result["error_code"] == "RATE_LIMIT"
    assert retry_result["retryable"] is True
    assert retry_result["network_used"] is True
    assert secret not in str(retry_result)
    print("D19_R2_C_RATE_LIMIT_MAPPING_PASS = True")

    # timeout maps to canonical TIMEOUT.
    timeout_transport = FakeTransport(
        error=FacebookTransportError(
            category="NETWORK_TIMEOUT",
            retryable=True,
            safe_message="safe timeout",
        )
    )
    timeout_adapter = FacebookRealPublisherAdapter(
        transport=timeout_transport,
        credential_resolver=FakeCredentialResolver(secret=secret),
    )
    timeout_result = timeout_adapter.execute_live(
        request,
        credential_ref="credential-ref://facebook/page-publisher-primary",
        credential_metadata=None,
    )
    assert timeout_result["status"] == "FAILED"
    assert timeout_result["error_code"] == "TIMEOUT"
    assert timeout_result["retryable"] is True
    print("D19_R2_C_TIMEOUT_MAPPING_PASS = True")

    # auth/scope/provider errors normalize to canonical allowed codes.
    for category, expected_code in [
        ("AUTH_ERROR", "AUTHORIZATION_INVALID"),
        ("INSUFFICIENT_SCOPE", "AUTHORIZATION_INVALID"),
        ("INVALID_PAYLOAD", "PROVIDER_ERROR"),
        ("IDENTITY_MISMATCH", "PROVIDER_ERROR"),
        ("PERMANENT_PROVIDER_ERROR", "PROVIDER_ERROR"),
        ("NETWORK_ERROR", "PROVIDER_ERROR"),
        ("TRANSIENT_5XX", "PROVIDER_ERROR"),
    ]:
        error_transport = FakeTransport(
            error=FacebookTransportError(
                category=category,
                retryable=category in {"NETWORK_ERROR", "TRANSIENT_5XX"},
                safe_message=f"safe {category}",
            )
        )
        error_adapter = FacebookRealPublisherAdapter(
            transport=error_transport,
            credential_resolver=FakeCredentialResolver(secret=secret),
        )
        result = error_adapter.execute_live(
            request,
            credential_ref="credential-ref://facebook/page-publisher-primary",
            credential_metadata=None,
        )
        assert result["status"] == "FAILED"
        assert result["error_code"] == expected_code
        assert secret not in str(result)
    print("D19_R2_C_CANONICAL_ERROR_MAPPING_PASS = True")

    # Missing credential reference fails before transport.
    missing_ref_transport = FakeTransport(
        result=FacebookTransportResult(
            provider="FACEBOOK",
            provider_post_id="should-not-run",
            network_used=True,
            idempotency_key=request["idempotency_key"],
            receipt_metadata={},
        )
    )
    missing_ref_adapter = FacebookRealPublisherAdapter(
        transport=missing_ref_transport,
        credential_resolver=FakeCredentialResolver(secret=secret),
    )
    try:
        missing_ref_adapter.execute_live(
            request,
            credential_ref="",
            credential_metadata=None,
        )
    except ValueError as exc:
        assert str(exc) == "CREDENTIAL_REFERENCE_REQUIRED"
    else:
        raise AssertionError("missing credential_ref must fail closed")
    assert len(missing_ref_transport.calls) == 0
    print("D19_R2_C_MISSING_CREDENTIAL_FAIL_CLOSED_PASS = True")

    # Missing target/page id fails before transport.
    no_target = dict(request)
    no_target["target_ref"] = ""
    no_target_transport = FakeTransport()
    no_target_adapter = FacebookRealPublisherAdapter(
        transport=no_target_transport,
        credential_resolver=FakeCredentialResolver(secret=secret),
    )
    try:
        no_target_adapter.execute_live(
            no_target,
            credential_ref="credential-ref://facebook/page-publisher-primary",
            credential_metadata=None,
        )
    except ValueError as exc:
        assert str(exc) == "FACEBOOK_PAGE_ID_REQUIRED"
    else:
        raise AssertionError("missing target_ref must fail closed")
    assert len(no_target_transport.calls) == 0
    print("D19_R2_C_MISSING_PAGE_FAIL_CLOSED_PASS = True")

    # Outer request target and governed preview target must remain bound.
    drift_request = request_fixture()
    drift_request["target_ref"] = "999999999"
    drift_transport = FakeTransport()
    drift_adapter = FacebookRealPublisherAdapter(
        transport=drift_transport,
        credential_resolver=FakeCredentialResolver(secret=secret),
    )
    try:
        drift_adapter.execute_live(
            drift_request,
            credential_ref="credential-ref://facebook/page-publisher-primary",
            credential_metadata=None,
        )
    except ValueError as exc:
        assert str(exc) == "FACEBOOK_TARGET_DRIFT"
    else:
        raise AssertionError("target drift must fail closed")
    assert len(drift_transport.calls) == 0
    print("D19_R2_C_TARGET_DRIFT_PASS = True")

    print("D19_R2_C_TEST = PASS")


if __name__ == "__main__":
    main()
