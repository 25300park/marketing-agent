from __future__ import annotations

from dataclasses import dataclass
import json
import socket
import ssl
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener


FACEBOOK_PROVIDER = "FACEBOOK"


@dataclass(frozen=True)
class FacebookTransportResult:
    provider: str
    provider_post_id: str
    network_used: bool
    idempotency_key: str
    receipt_metadata: dict[str, Any]


class FacebookTransportError(RuntimeError):
    def __init__(
        self,
        *,
        category: str,
        retryable: bool,
        safe_message: str,
        status_code: int | None = None,
    ):
        super().__init__(safe_message)
        self.category = category
        self.retryable = bool(retryable)
        self.safe_message = safe_message
        self.status_code = status_code


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def facebook_urllib_sender(
    *,
    method,
    url,
    headers,
    body,
    verify_tls,
    allow_redirects,
    connect_timeout,
    read_timeout,
    retry_count,
    max_response_bytes,
):
    if not verify_tls or allow_redirects or int(retry_count) != 0:
        raise ValueError("LIVE_TRANSPORT_POLICY_INVALID")

    timeout = max(float(connect_timeout), float(read_timeout))
    request = Request(
        str(url),
        data=body,
        headers=dict(headers or {}),
        method=str(method or "GET").upper(),
    )
    opener = build_opener(_NoRedirect())

    try:
        with opener.open(request, timeout=timeout) as response:
            raw = response.read(int(max_response_bytes) + 1)
            return {
                "status_code": int(response.status),
                "headers": dict(response.headers.items()),
                "body": raw,
            }
    except HTTPError as exc:
        raw = exc.read(int(max_response_bytes) + 1)
        return {
            "status_code": int(exc.code),
            "headers": dict(exc.headers.items()) if exc.headers else {},
            "body": raw,
        }
    except (socket.timeout, TimeoutError) as exc:
        raise TimeoutError("FACEBOOK_TIMEOUT") from exc
    except URLError as exc:
        reason = getattr(exc, "reason", None)
        if isinstance(reason, (socket.timeout, TimeoutError)):
            raise TimeoutError("FACEBOOK_TIMEOUT") from exc
        raise ConnectionError("FACEBOOK_CONNECTION_ERROR") from exc
    except (ConnectionError, ssl.SSLError, OSError) as exc:
        raise ConnectionError("FACEBOOK_CONNECTION_ERROR") from exc


class FacebookLiveHttpClient:
    """Adapter from LiveHttpTransport.request() to FacebookGraphTransport.post()."""

    def __init__(self, live_transport):
        self.live_transport = live_transport

    def post(self, url, *, data, timeout):
        if float(timeout) <= 0:
            raise ValueError("FACEBOOK_TIMEOUT_INVALID")

        encoded = urlencode(dict(data or {})).encode("utf-8")
        try:
            outcome = self.live_transport.request(
                "POST",
                str(url),
                headers={
                    "Content-Type":
                        "application/x-www-form-urlencoded",
                },
                body=encoded,
            )
        except ValueError as exc:
            if str(exc) == "AMBIGUOUS_NETWORK":
                raise OSError(
                    "Facebook live transport network failure."
                ) from None
            raise

        if not isinstance(outcome, dict):
            raise OSError("Facebook live transport result invalid.")

        raw = outcome.get("body", b"")
        if isinstance(raw, bytes):
            raw = raw.decode("utf-8", errors="replace")
        try:
            payload = json.loads(str(raw or "{}"))
        except Exception:
            payload = {}
        if not isinstance(payload, dict):
            payload = {}

        return {
            "status_code": int(
                outcome.get("status_code", 0) or 0
            ),
            "json": payload,
        }


class FacebookGraphTransport:
    _AUTH_CODES = {102, 190}
    _SCOPE_CODES = {10, 200}
    _RATE_LIMIT_CODES = {4, 17, 32, 613}

    def __init__(
        self,
        *,
        http_client,
        graph_base_url: str,
        graph_api_version: str,
    ):
        base = str(graph_base_url or "").strip().rstrip("/")
        version = str(graph_api_version or "").strip().strip("/")
        if not base:
            raise ValueError("graph_base_url is required")
        if not version:
            raise ValueError("graph_api_version is required")
        self.http_client = http_client
        self.graph_base_url = base
        self.graph_api_version = version

    def publish_page_post(
        self,
        *,
        credential: str,
        page_id: str,
        prepared_payload: dict,
        idempotency_key: str,
        timeout_seconds: float,
    ) -> FacebookTransportResult:
        credential = str(credential or "").strip()
        page_id = str(page_id or "").strip()
        idempotency_key = str(idempotency_key or "").strip()

        if not credential:
            raise FacebookTransportError(
                category="AUTH_ERROR",
                retryable=False,
                safe_message="Facebook credential is required.",
            )
        if not page_id:
            raise FacebookTransportError(
                category="IDENTITY_MISMATCH",
                retryable=False,
                safe_message="Facebook Page identity is required.",
            )
        if not idempotency_key:
            raise FacebookTransportError(
                category="INVALID_PAYLOAD",
                retryable=False,
                safe_message="Idempotency key is required.",
            )
        if not isinstance(prepared_payload, dict):
            raise FacebookTransportError(
                category="INVALID_PAYLOAD",
                retryable=False,
                safe_message="Facebook prepared payload must be a dictionary.",
            )

        url = (
            f"{self.graph_base_url}/"
            f"{self.graph_api_version}/{page_id}/feed"
        )
        data = dict(prepared_payload)
        data["access_token"] = credential

        try:
            response = self.http_client.post(
                url,
                data=data,
                timeout=float(timeout_seconds),
            )
        except TimeoutError:
            raise FacebookTransportError(
                category="NETWORK_TIMEOUT",
                retryable=True,
                safe_message="Facebook transport timed out.",
            ) from None
        except OSError:
            raise FacebookTransportError(
                category="NETWORK_ERROR",
                retryable=True,
                safe_message="Facebook transport network failure.",
            ) from None

        return self._normalize_response(
            response=response,
            idempotency_key=idempotency_key,
        )

    @staticmethod
    def _response_status(response) -> int:
        if isinstance(response, dict):
            return int(response.get("status_code", 0) or 0)
        return int(getattr(response, "status_code", 0) or 0)

    @staticmethod
    def _response_json(response) -> dict[str, Any]:
        if isinstance(response, dict):
            payload = response.get("json", {})
            return payload if isinstance(payload, dict) else {}
        json_member = getattr(response, "json", None)
        if callable(json_member):
            try:
                payload = json_member()
            except Exception:
                return {}
            return payload if isinstance(payload, dict) else {}
        return {}

    def _normalize_response(
        self,
        *,
        response,
        idempotency_key: str,
    ) -> FacebookTransportResult:
        status_code = self._response_status(response)
        payload = self._response_json(response)

        if 200 <= status_code < 300:
            provider_post_id = str(payload.get("id") or "").strip()
            if not provider_post_id:
                raise FacebookTransportError(
                    category="INVALID_PAYLOAD",
                    retryable=False,
                    safe_message="Facebook success response did not contain a post id.",
                    status_code=status_code,
                )
            return FacebookTransportResult(
                provider=FACEBOOK_PROVIDER,
                provider_post_id=provider_post_id,
                network_used=True,
                idempotency_key=idempotency_key,
                receipt_metadata={
                    "provider": FACEBOOK_PROVIDER,
                    "provider_post_id": provider_post_id,
                    "status_code": status_code,
                },
            )

        error = payload.get("error", {})
        if not isinstance(error, dict):
            error = {}
        try:
            provider_code = int(error.get("code", 0) or 0)
        except (TypeError, ValueError):
            provider_code = 0

        if status_code == 401 or provider_code in self._AUTH_CODES:
            category, retryable = "AUTH_ERROR", False
        elif status_code == 403 or provider_code in self._SCOPE_CODES:
            category, retryable = "INSUFFICIENT_SCOPE", False
        elif status_code == 429 or provider_code in self._RATE_LIMIT_CODES:
            category, retryable = "RATE_LIMIT", True
        elif 500 <= status_code <= 599:
            category, retryable = "TRANSIENT_5XX", True
        elif status_code == 400:
            category, retryable = "INVALID_PAYLOAD", False
        else:
            category, retryable = "PERMANENT_PROVIDER_ERROR", False

        raise FacebookTransportError(
            category=category,
            retryable=retryable,
            safe_message=f"Facebook provider request failed ({category}).",
            status_code=status_code or None,
        )
