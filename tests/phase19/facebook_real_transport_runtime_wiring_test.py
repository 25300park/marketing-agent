from __future__ import annotations

import os
import tempfile
from pathlib import Path

from memory_store import MemoryStore
from publishing_execution_service import PublishingExecutionService
from facebook_mock_publisher_adapter import FacebookMockPublisherAdapter
from facebook_real_publisher_adapter import FacebookRealPublisherAdapter
from facebook_graph_transport import FacebookLiveHttpClient


class FakeLiveTransport:
    def __init__(self):
        self.calls = []

    def request(self, method, url, *, headers=None, body=None):
        self.calls.append(
            {
                "method": method,
                "url": url,
                "headers": dict(headers or {}),
                "body": body,
            }
        )
        return {
            "status_code": 200,
            "failure_class": "",
            "body": b'{"id":"123_456"}',
            "headers": {},
        }


def main():
    original_version = os.environ.get("META_GRAPH_API_VERSION")

    try:
        os.environ.pop("META_GRAPH_API_VERSION", None)
        with tempfile.TemporaryDirectory() as td:
            store = MemoryStore(str(Path(td) / "r3c.db"))
            service = PublishingExecutionService(store)

            mock_adapter = service.registry.resolve("FACEBOOK", "NO_NETWORK")
            assert isinstance(mock_adapter, FacebookMockPublisherAdapter)

            try:
                service.registry.resolve("FACEBOOK", "LIVE")
            except ValueError as exc:
                assert str(exc) == "ADAPTER_NOT_FOUND"
            else:
                raise AssertionError(
                    "Facebook LIVE must remain unregistered when Graph version is absent"
                )

        print("D19_R3_C_FAIL_CLOSED_DEFAULT_PASS = True")

        os.environ["META_GRAPH_API_VERSION"] = "v99.0"

        # Version alone must remain fail-closed without an explicit base URL.
        os.environ.pop("META_GRAPH_BASE_URL", None)
        with tempfile.TemporaryDirectory() as td:
            store = MemoryStore(str(Path(td) / "r3c-version-only.db"))
            service = PublishingExecutionService(store)
            try:
                service.registry.resolve("FACEBOOK", "LIVE")
            except ValueError as exc:
                assert str(exc) == "ADAPTER_NOT_FOUND"
            else:
                raise AssertionError(
                    "Facebook LIVE must require META_GRAPH_BASE_URL"
                )

        os.environ["META_GRAPH_BASE_URL"] = "https://graph.facebook.com"
        with tempfile.TemporaryDirectory() as td:
            store = MemoryStore(str(Path(td) / "r3c-live.db"))
            service = PublishingExecutionService(store)

            mock_adapter = service.registry.resolve("FACEBOOK", "NO_NETWORK")
            live_adapter = service.registry.resolve("FACEBOOK", "LIVE")

            assert isinstance(mock_adapter, FacebookMockPublisherAdapter)
            assert isinstance(live_adapter, FacebookRealPublisherAdapter)
            assert live_adapter.adapter_id == "LIVE_FACEBOOK"
            assert live_adapter.execution_mode == "LIVE"

            caps = service.registry.list_capabilities()
            assert "FACEBOOK" in caps
            assert "FACEBOOK:LIVE" in caps
            assert caps["FACEBOOK"]["mock_only"] is True
            assert caps["FACEBOOK:LIVE"]["mock_only"] is False
            assert caps["FACEBOOK:LIVE"]["network_allowed"] is True

        print("D19_R3_C_DEFAULT_REGISTRATION_PASS = True")

        fake_live = FakeLiveTransport()
        client = FacebookLiveHttpClient(fake_live)
        response = client.post(
            "https://graph.facebook.com/v99.0/123/feed",
            data={
                "message": "hello",
                "access_token": "FAKE_SECRET",
            },
            timeout=8.0,
        )

        assert response["status_code"] == 200
        assert response["json"]["id"] == "123_456"
        assert len(fake_live.calls) == 1
        call = fake_live.calls[0]
        assert call["method"] == "POST"
        assert call["url"].startswith("https://graph.facebook.com/")
        assert call["headers"]["Content-Type"] == (
            "application/x-www-form-urlencoded"
        )
        body = call["body"].decode("utf-8")
        assert "message=hello" in body
        assert "access_token=FAKE_SECRET" in body

        print("D19_R3_C_HTTP_WRAPPER_PASS = True")
        print("D19_R3_C_TEST = PASS")

    finally:
        if original_version is None:
            os.environ.pop("META_GRAPH_API_VERSION", None)
        else:
            os.environ["META_GRAPH_API_VERSION"] = original_version
        os.environ.pop("META_GRAPH_BASE_URL", None)


if __name__ == "__main__":
    main()
