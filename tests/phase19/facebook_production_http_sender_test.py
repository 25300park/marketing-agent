from __future__ import annotations

import os
import tempfile
from pathlib import Path
from unittest.mock import patch

from memory_store import MemoryStore
from publishing_execution_service import PublishingExecutionService
from facebook_real_publisher_adapter import FacebookRealPublisherAdapter
from facebook_graph_transport import facebook_urllib_sender


class FakeResponse:
    def __init__(self, *, status=200, body=b'{"id":"123_456"}', headers=None):
        self.status = status
        self._body = body
        self.headers = headers or {"x-fb-request-id": "REQ-1"}

    def read(self, limit):
        return self._body[:limit]

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class FakeOpener:
    def __init__(self, response):
        self.response = response
        self.calls = []

    def open(self, request, timeout):
        self.calls.append({"request": request, "timeout": timeout})
        return self.response


def main():
    opener = FakeOpener(FakeResponse())

    with patch("facebook_graph_transport.build_opener", return_value=opener):
        result = facebook_urllib_sender(
            method="POST",
            url="https://graph.facebook.com/v99.0/123/feed",
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            body=b"message=hello&access_token=FAKE_SECRET",
            verify_tls=True,
            allow_redirects=False,
            connect_timeout=5,
            read_timeout=15,
            retry_count=0,
            max_response_bytes=1048576,
        )

    assert result["status_code"] == 200
    assert result["body"] == b'{"id":"123_456"}'
    assert len(opener.calls) == 1
    req = opener.calls[0]["request"]
    assert req.full_url == "https://graph.facebook.com/v99.0/123/feed"
    assert req.get_method() == "POST"
    assert opener.calls[0]["timeout"] == 15.0

    print("D19_R4_SENDER_SUCCESS_PASS = True")

    for kwargs in [
        {"verify_tls": False, "allow_redirects": False, "retry_count": 0},
        {"verify_tls": True, "allow_redirects": True, "retry_count": 0},
        {"verify_tls": True, "allow_redirects": False, "retry_count": 1},
    ]:
        try:
            facebook_urllib_sender(
                method="POST",
                url="https://graph.facebook.com/v99.0/123/feed",
                headers={},
                body=b"",
                verify_tls=kwargs["verify_tls"],
                allow_redirects=kwargs["allow_redirects"],
                connect_timeout=5,
                read_timeout=15,
                retry_count=kwargs["retry_count"],
                max_response_bytes=1024,
            )
        except ValueError as exc:
            assert str(exc) == "LIVE_TRANSPORT_POLICY_INVALID"
        else:
            raise AssertionError("sender policy must fail closed")

    print("D19_R4_SENDER_POLICY_PASS = True")

    original = os.environ.get("META_GRAPH_API_VERSION")
    try:
        os.environ["META_GRAPH_API_VERSION"] = "v99.0"
        os.environ["META_GRAPH_BASE_URL"] = "https://graph.facebook.com"
        with tempfile.TemporaryDirectory() as td:
            store = MemoryStore(str(Path(td) / "r4.db"))
            service = PublishingExecutionService(store)
            adapter = service.registry.resolve("FACEBOOK", "LIVE")
            assert isinstance(adapter, FacebookRealPublisherAdapter)
            live_http_client = adapter.transport.http_client
            generic_transport = live_http_client.live_transport
            assert generic_transport.sender is facebook_urllib_sender
    finally:
        if original is None:
            os.environ.pop("META_GRAPH_API_VERSION", None)
        else:
            os.environ["META_GRAPH_API_VERSION"] = original
        os.environ.pop("META_GRAPH_BASE_URL", None)

    print("D19_R4_RUNTIME_SENDER_WIRING_PASS = True")
    print("D19_R4_TEST = PASS")


if __name__ == "__main__":
    main()
