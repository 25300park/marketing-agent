from __future__ import annotations

from facebook_graph_transport import FacebookGraphTransport, FacebookTransportError


class FakeHttpClient:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.calls = []

    def post(self, url, *, data, timeout):
        self.calls.append(
            {
                "url": url,
                "data": dict(data),
                "timeout": timeout,
            }
        )
        if self.error is not None:
            raise self.error
        return self.response


def expect_error(fn, category, retryable):
    try:
        fn()
    except FacebookTransportError as exc:
        assert exc.category == category, (exc.category, category)
        assert exc.retryable is retryable, (exc.retryable, retryable)
        return exc
    raise AssertionError(f"expected FacebookTransportError({category})")


def main():
    secret = "SECRET_TOKEN_VALUE"

    # success / request construction
    client = FakeHttpClient(
        response={"status_code": 200, "json": {"id": "123_456"}}
    )
    transport = FacebookGraphTransport(
        http_client=client,
        graph_base_url="https://graph.facebook.com",
        graph_api_version="vXX.X",
    )
    result = transport.publish_page_post(
        credential=secret,
        page_id="123",
        prepared_payload={"message": "hello"},
        idempotency_key="idem-1",
        timeout_seconds=10.0,
    )
    assert len(client.calls) == 1
    call = client.calls[0]
    assert call["url"] == "https://graph.facebook.com/vXX.X/123/feed"
    assert call["data"]["message"] == "hello"
    assert call["data"]["access_token"] == secret
    assert call["timeout"] == 10.0
    assert result.provider == "FACEBOOK"
    assert result.provider_post_id == "123_456"
    assert result.network_used is True
    assert result.idempotency_key == "idem-1"
    assert secret not in repr(result)
    assert secret not in str(result.receipt_metadata)
    print("D19_R1_SUCCESS_REQUEST_PASS = True")

    # link payload is passed through unchanged apart from access token.
    link_client = FakeHttpClient(
        response={"status_code": 200, "json": {"id": "123_457"}}
    )
    link_transport = FacebookGraphTransport(
        http_client=link_client,
        graph_base_url="https://graph.facebook.com/",
        graph_api_version="/vXX.X/",
    )
    link_transport.publish_page_post(
        credential=secret,
        page_id="123",
        prepared_payload={"message": "hello", "link": "https://example.invalid/item"},
        idempotency_key="idem-link",
        timeout_seconds=3.0,
    )
    assert link_client.calls[0]["data"]["link"] == "https://example.invalid/item"
    print("D19_R1_LINK_PAYLOAD_PASS = True")

    # required fields fail closed before any network call.
    empty_client = FakeHttpClient(
        response={"status_code": 200, "json": {"id": "should-not-run"}}
    )
    empty_transport = FacebookGraphTransport(
        http_client=empty_client,
        graph_base_url="https://graph.facebook.com",
        graph_api_version="vXX.X",
    )
    expect_error(
        lambda: empty_transport.publish_page_post(
            credential="",
            page_id="123",
            prepared_payload={},
            idempotency_key="idem",
            timeout_seconds=2.0,
        ),
        "AUTH_ERROR",
        False,
    )
    expect_error(
        lambda: empty_transport.publish_page_post(
            credential=secret,
            page_id="",
            prepared_payload={},
            idempotency_key="idem",
            timeout_seconds=2.0,
        ),
        "IDENTITY_MISMATCH",
        False,
    )
    expect_error(
        lambda: empty_transport.publish_page_post(
            credential=secret,
            page_id="123",
            prepared_payload={},
            idempotency_key="",
            timeout_seconds=2.0,
        ),
        "INVALID_PAYLOAD",
        False,
    )
    assert len(empty_client.calls) == 0
    print("D19_R1_FAIL_CLOSED_INPUT_PASS = True")

    # timeout / network errors
    timeout_transport = FacebookGraphTransport(
        http_client=FakeHttpClient(error=TimeoutError("socket timeout " + secret)),
        graph_base_url="https://graph.facebook.com",
        graph_api_version="vXX.X",
    )
    exc = expect_error(
        lambda: timeout_transport.publish_page_post(
            credential=secret,
            page_id="123",
            prepared_payload={"message": "hello"},
            idempotency_key="idem-timeout",
            timeout_seconds=1.0,
        ),
        "NETWORK_TIMEOUT",
        True,
    )
    assert secret not in str(exc)
    print("D19_R1_TIMEOUT_PASS = True")

    network_transport = FacebookGraphTransport(
        http_client=FakeHttpClient(error=OSError("connection failed " + secret)),
        graph_base_url="https://graph.facebook.com",
        graph_api_version="vXX.X",
    )
    exc = expect_error(
        lambda: network_transport.publish_page_post(
            credential=secret,
            page_id="123",
            prepared_payload={"message": "hello"},
            idempotency_key="idem-network",
            timeout_seconds=1.0,
        ),
        "NETWORK_ERROR",
        True,
    )
    assert secret not in str(exc)
    print("D19_R1_NETWORK_ERROR_PASS = True")

    def transport_for(status_code, payload):
        return FacebookGraphTransport(
            http_client=FakeHttpClient(
                response={"status_code": status_code, "json": payload}
            ),
            graph_base_url="https://graph.facebook.com",
            graph_api_version="vXX.X",
        )

    def publish(t, key):
        return t.publish_page_post(
            credential=secret,
            page_id="123",
            prepared_payload={"message": "hello"},
            idempotency_key=key,
            timeout_seconds=2.0,
        )

    # auth
    exc = expect_error(
        lambda: publish(
            transport_for(
                401,
                {"error": {"code": 190, "message": "Invalid OAuth " + secret}},
            ),
            "idem-auth",
        ),
        "AUTH_ERROR",
        False,
    )
    assert secret not in str(exc)
    print("D19_R1_AUTH_ERROR_PASS = True")

    # insufficient scope
    exc = expect_error(
        lambda: publish(
            transport_for(
                403,
                {"error": {"code": 200, "message": "Permissions error " + secret}},
            ),
            "idem-scope",
        ),
        "INSUFFICIENT_SCOPE",
        False,
    )
    assert secret not in str(exc)
    print("D19_R1_SCOPE_ERROR_PASS = True")

    # rate limit
    expect_error(
        lambda: publish(
            transport_for(
                429,
                {"error": {"code": 4, "message": "Rate limit"}},
            ),
            "idem-rate",
        ),
        "RATE_LIMIT",
        True,
    )
    print("D19_R1_RATE_LIMIT_PASS = True")

    # provider 5xx
    expect_error(
        lambda: publish(
            transport_for(
                503,
                {"error": {"code": 2, "message": "Temporary failure"}},
            ),
            "idem-5xx",
        ),
        "TRANSIENT_5XX",
        True,
    )
    print("D19_R1_TRANSIENT_5XX_PASS = True")

    # invalid payload
    expect_error(
        lambda: publish(
            transport_for(
                400,
                {"error": {"code": 100, "message": "Invalid parameter"}},
            ),
            "idem-invalid",
        ),
        "INVALID_PAYLOAD",
        False,
    )
    print("D19_R1_INVALID_PAYLOAD_PASS = True")

    # permanent provider rejection
    expect_error(
        lambda: publish(
            transport_for(
                409,
                {"error": {"code": 999, "message": "Provider rejected"}},
            ),
            "idem-permanent",
        ),
        "PERMANENT_PROVIDER_ERROR",
        False,
    )
    print("D19_R1_PERMANENT_ERROR_PASS = True")

    # malformed success
    expect_error(
        lambda: publish(
            transport_for(200, {"unexpected": "shape"}),
            "idem-malformed",
        ),
        "INVALID_PAYLOAD",
        False,
    )
    print("D19_R1_MALFORMED_SUCCESS_PASS = True")

    print("D19_R1_TASK1_TEST = PASS")


if __name__ == "__main__":
    main()
