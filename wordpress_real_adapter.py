# -*- coding: utf-8 -*-
"""Dedicated WordPress LIVE adapter for Phase 3-FINAL-B."""
from __future__ import annotations

import base64
import json
import socket
import ssl
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

from publisher_adapter import PublisherAdapter
from src.foundations.publishing_contracts import EXECUTION_MODE_LIVE, utc_now
from src.foundations.wordpress_adapter_contracts import validate_wordpress_request


POSTS_PATH = "/wp-json/wp/v2/posts"
HEALTH_PATH = "/wp-json/wp/v2/users/me?context=edit"


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def wordpress_urllib_sender(*, method, url, headers, body, verify_tls, allow_redirects,
                            connect_timeout, read_timeout, retry_count, max_response_bytes):
    if not verify_tls or allow_redirects or int(retry_count) != 0:
        raise ValueError("LIVE_TRANSPORT_POLICY_INVALID")
    timeout = max(float(connect_timeout), float(read_timeout))
    request = Request(str(url), data=body, headers=dict(headers or {}), method=str(method).upper())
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
        raise TimeoutError("WORDPRESS_TIMEOUT") from exc
    except URLError as exc:
        reason = getattr(exc, "reason", None)
        if isinstance(reason, (socket.timeout, TimeoutError)):
            raise TimeoutError("WORDPRESS_TIMEOUT") from exc
        raise ConnectionError("WORDPRESS_CONNECTION_ERROR") from exc
    except (ConnectionError, ssl.SSLError, OSError) as exc:
        raise ConnectionError("WORDPRESS_CONNECTION_ERROR") from exc


class WordPressRealAdapter(PublisherAdapter):
    adapter_id = "LIVE_WORDPRESS"
    channel = "WORDPRESS"
    execution_mode = EXECUTION_MODE_LIVE

    def __init__(self, *, credential_resolver, transport, base_url, safety_service=None):
        self.credential_resolver = credential_resolver
        self.transport = transport
        self.base_url = str(base_url or "").strip().rstrip("/")
        self.safety_service = safety_service

    def capabilities(self):
        return {
            "adapter_id": self.adapter_id,
            "channel": self.channel,
            "execution_mode": self.execution_mode,
            "mock_only": False,
            "network_allowed": True,
            "draft_only_canary": True,
            "supports_production_promotion": True,
            "supports_idempotency": True,
            "resolves_credentials": True,
            "uploads_media": False,
        }

    def validate_configuration(self):
        parsed = urlparse(self.base_url)
        if parsed.scheme.lower() != "https" or not parsed.netloc:
            raise ValueError("WORDPRESS_BASE_URL_INVALID")
        if parsed.query or parsed.fragment:
            raise ValueError("WORDPRESS_BASE_URL_INVALID")
        return True

    def posts_url(self):
        self.validate_configuration()
        return f"{self.base_url}{POSTS_PATH}"

    def health_url(self):
        self.validate_configuration()
        return f"{self.base_url}{HEALTH_PATH}"

    def post_url(self, post_id):
        value = str(post_id or "").strip()
        if not value:
            raise ValueError("WORDPRESS_POST_ID_REQUIRED")
        if not value.isdigit():
            raise ValueError("WORDPRESS_POST_ID_INVALID")
        return f"{self.posts_url()}/{value}"

    def _activation_state(self):
        if self.safety_service is None:
            raise ValueError("LIVE_SAFETY_SERVICE_REQUIRED")
        state = str(self.safety_service.get_activation(self.channel).get("activation_state", "")).upper()
        if state not in {"CANARY", "PRODUCTION"}:
            raise ValueError("LIVE_PROVIDER_NOT_ACTIVATED")
        return state

    def _credentials(self, credential_ref, credential_metadata):
        return self.credential_resolver.resolve_wordpress(
            credential_ref=credential_ref,
            credential_metadata=credential_metadata,
        )

    @staticmethod
    def _auth_header(username, application_password):
        token = base64.b64encode(
            f"{username}:{application_password}".encode("utf-8")
        ).decode("ascii")
        return f"Basic {token}"

    @staticmethod
    def _json_body(raw):
        try:
            if isinstance(raw, bytes):
                raw = raw.decode("utf-8")
            return json.loads(raw or "{}")
        except Exception:
            return {}

    @staticmethod
    def _request_id(headers):
        normalized = {str(k).lower(): str(v) for k, v in dict(headers or {}).items()}
        return normalized.get("x-request-id") or normalized.get("x-wp-request-id") or ""

    def _headers(self, credentials):
        return {
            "Authorization": self._auth_header(
                credentials["username"], credentials["application_password"]
            ),
            "Content-Type": "application/json; charset=utf-8",
            "Accept": "application/json",
        }

    def health_check(self, credential_ref, credential_metadata):
        credentials = self._credentials(credential_ref, credential_metadata)
        try:
            outcome = self.transport.request(
                "GET", self.health_url(), headers=self._headers(credentials), body=None
            )
        except ValueError as exc:
            if str(exc) == "AMBIGUOUS_NETWORK":
                return {
                    "healthy": False,
                    "channel": self.channel,
                    "failure_class": "AMBIGUOUS_NETWORK",
                    "http_status": None,
                    "safe_error_code": "WORDPRESS_AMBIGUOUS_NETWORK",
                    "checked_at": utc_now(),
                }
            raise
        status = int(outcome.get("status_code", 0) or 0)
        if status in {401, 403}:
            return {
                "healthy": False,
                "channel": self.channel,
                "failure_class": "AUTH_FAILURE",
                "http_status": status,
                "safe_error_code": "WORDPRESS_AUTH_FAILURE",
                "checked_at": utc_now(),
            }
        if not 200 <= status < 300:
            return {
                "healthy": False,
                "channel": self.channel,
                "failure_class": "PROVIDER_FAILURE" if status >= 500 else "PROVIDER_REJECTED",
                "http_status": status,
                "safe_error_code": "WORDPRESS_HEALTH_FAILED",
                "checked_at": utc_now(),
            }
        payload = self._json_body(outcome.get("body"))
        return {
            "healthy": True,
            "channel": self.channel,
            "http_status": status,
            "provider_user_id": str(payload.get("id", "") or ""),
            "checked_at": utc_now(),
        }

    def execute(self, request):
        raise ValueError("LIVE_RUNTIME_CONTEXT_REQUIRED")

    def _failed(self, request, *, failure_class, retryable, safe_error_code,
                http_status=None, provider_request_id="", message=""):
        if failure_class == "AUTH_FAILURE":
            error_code = "AUTHORIZATION_INVALID"
        elif failure_class == "RATE_LIMITED":
            error_code = "RATE_LIMIT"
        elif failure_class == "AMBIGUOUS_NETWORK":
            error_code = "TIMEOUT"
        else:
            error_code = "PROVIDER_ERROR"
        return {
            "request_id": request["request_id"],
            "adapter_id": self.adapter_id,
            "channel": self.channel,
            "status": "FAILED",
            "execution_mode": EXECUTION_MODE_LIVE,
            "idempotency_key": request["idempotency_key"],
            "provider_reference": "",
            "message": str(message or safe_error_code),
            "error_code": error_code,
            "retryable": bool(retryable),
            "executed_at": utc_now(),
            "network_used": True,
            "provider_request_id": str(provider_request_id or ""),
            "provider_http_status": http_status,
            "published_at": "",
            "permalink": "",
            "failure_class": failure_class,
            "safe_error_code": safe_error_code,
            "safe_error_message": str(message or safe_error_code),
        }

    def _normalize_http_failure(self, request, outcome):
        status = int(outcome.get("status_code", 0) or 0)
        request_id = self._request_id(outcome.get("headers"))
        if status in {401, 403}:
            return self._failed(request, failure_class="AUTH_FAILURE", retryable=False,
                                safe_error_code="WORDPRESS_AUTH_FAILURE", http_status=status,
                                provider_request_id=request_id)
        if status == 429:
            return self._failed(request, failure_class="RATE_LIMITED", retryable=True,
                                safe_error_code="WORDPRESS_RATE_LIMITED", http_status=status,
                                provider_request_id=request_id)
        if status >= 500:
            return self._failed(request, failure_class="PROVIDER_FAILURE", retryable=True,
                                safe_error_code="WORDPRESS_PROVIDER_FAILURE", http_status=status,
                                provider_request_id=request_id)
        return self._failed(request, failure_class="PROVIDER_REJECTED", retryable=False,
                            safe_error_code="WORDPRESS_PROVIDER_REJECTED", http_status=status,
                            provider_request_id=request_id)

    def execute_live(self, request, *, credential_ref, credential_metadata):
        item = validate_wordpress_request(request)
        state = self._activation_state()
        preview_body = item["preview_payload"]["body"]
        credentials = self._credentials(credential_ref, credential_metadata)

        if state == "CANARY":
            url = self.posts_url()
            payload = {
                "title": preview_body["title"],
                "content": preview_body["content"],
                "status": "draft",
            }
            expected_post_id = ""
        else:
            expected_post_id = str(item.get("metadata", {}).get("canary_post_id", "") or "").strip()
            if not expected_post_id:
                raise ValueError("WORDPRESS_CANARY_POST_ID_REQUIRED")
            url = self.post_url(expected_post_id)
            payload = {"status": "publish"}

        try:
            outcome = self.transport.request(
                "POST",
                url,
                headers=self._headers(credentials),
                body=json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8"),
            )
        except ValueError as exc:
            if str(exc) == "AMBIGUOUS_NETWORK":
                return self._failed(item, failure_class="AMBIGUOUS_NETWORK", retryable=False,
                                    safe_error_code="WORDPRESS_AMBIGUOUS_NETWORK")
            raise

        status = int(outcome.get("status_code", 0) or 0)
        if not 200 <= status < 300:
            return self._normalize_http_failure(item, outcome)

        data = self._json_body(outcome.get("body"))
        post_id = str(data.get("id", "") or "").strip()
        if not post_id:
            return self._failed(item, failure_class="PROVIDER_REJECTED", retryable=False,
                                safe_error_code="WORDPRESS_POST_ID_REQUIRED", http_status=status,
                                provider_request_id=self._request_id(outcome.get("headers")))
        if expected_post_id and post_id != expected_post_id:
            return self._failed(item, failure_class="PROVIDER_REJECTED", retryable=False,
                                safe_error_code="WORDPRESS_POST_ID_MISMATCH", http_status=status,
                                provider_request_id=self._request_id(outcome.get("headers")))

        provider_status = str(data.get("status", "") or "").strip().lower()
        if state == "CANARY" and provider_status and provider_status != "draft":
            return self._failed(item, failure_class="PROVIDER_REJECTED", retryable=False,
                                safe_error_code="WORDPRESS_CANARY_NOT_DRAFT", http_status=status)
        if state == "PRODUCTION" and provider_status and provider_status != "publish":
            return self._failed(item, failure_class="PROVIDER_REJECTED", retryable=False,
                                safe_error_code="WORDPRESS_PRODUCTION_NOT_PUBLISHED", http_status=status)

        published_at = str(data.get("date_gmt", "") or data.get("date", "") or "").strip()
        return {
            "request_id": item["request_id"],
            "adapter_id": self.adapter_id,
            "channel": self.channel,
            "status": "SUCCESS",
            "execution_mode": EXECUTION_MODE_LIVE,
            "idempotency_key": item["idempotency_key"],
            "provider_reference": post_id,
            "message": "WORDPRESS_CANARY_DRAFT_CREATED" if state == "CANARY" else "WORDPRESS_PRODUCTION_PROMOTED",
            "error_code": "",
            "retryable": False,
            "executed_at": utc_now(),
            "network_used": True,
            "provider_request_id": self._request_id(outcome.get("headers")),
            "provider_http_status": status,
            "published_at": published_at,
            "permalink": str(data.get("link", "") or "").strip(),
            "failure_class": "",
            "safe_error_code": "",
            "safe_error_message": "",
            "wordpress_status": "draft" if state == "CANARY" else "publish",
        }
