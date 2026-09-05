import json
import urllib.error
import urllib.request

from phase22_credential_boundary import redact_sensitive


RETRYABLE_ERROR_CODES = {
    "TRANSIENT_NETWORK",
    "TRANSIENT_PROVIDER_5XX",
    "RATE_LIMITED",
}


def assert_real_canary_enabled(env: dict) -> None:
    if env.get("PHASE22_REAL_CANARY_ENABLED") != "1":
        raise RuntimeError("REAL_CANARY_NOT_EXPLICITLY_ENABLED")


def normalize_transport_error(exc_or_response) -> dict:
    status_code = None
    body = None

    if isinstance(exc_or_response, dict):
        status_code = exc_or_response.get("status_code")
        body = exc_or_response.get("body")
        if body is None:
            body = exc_or_response.get("detail")
    elif isinstance(exc_or_response, urllib.error.HTTPError):
        status_code = exc_or_response.code
        raw = b""
        try:
            raw = exc_or_response.read()
        except Exception:
            raw = b""

        if raw:
            try:
                body = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                body = {"message": raw.decode("utf-8", errors="replace")}
        else:
            body = {"message": str(exc_or_response)}
    else:
        return {
            "error_code": "TRANSIENT_NETWORK",
            "retryable": True,
            "status_code": None,
            "detail": redact_sensitive({"message": str(exc_or_response)}),
        }

    if status_code == 429:
        error_code = "RATE_LIMITED"
    elif status_code in (500, 502, 503, 504):
        error_code = "TRANSIENT_PROVIDER_5XX"
    elif status_code == 401:
        error_code = "AUTHENTICATION_FAILED"
    elif status_code == 403:
        error_code = "AUTHORIZATION_FAILED"
    else:
        error_code = "UNKNOWN_PROVIDER_ERROR"

    return {
        "error_code": error_code,
        "retryable": error_code in RETRYABLE_ERROR_CODES,
        "status_code": status_code,
        "detail": redact_sensitive(body or {}),
    }


class ProviderTransport:
    def request(
        self,
        method: str,
        url: str,
        headers: dict,
        json_body: dict | None,
    ) -> dict:
        raise NotImplementedError


class MockProviderTransport(ProviderTransport):
    def __init__(self, queued_responses=None):
        self._queued_responses = list(queued_responses or [])
        self.request_count = 0
        self.network_used = False
        self.requests = []

    def request(
        self,
        method: str,
        url: str,
        headers: dict,
        json_body: dict | None,
    ) -> dict:
        self.request_count += 1
        self.requests.append({
            "method": method,
            "url": url,
            "headers": redact_sensitive(headers),
            "json_body": redact_sensitive(json_body),
        })

        if not self._queued_responses:
            return {
                "status_code": 200,
                "json": {},
            }

        return self._queued_responses.pop(0)


class RealProviderTransport(ProviderTransport):
    def __init__(self, env: dict):
        assert_real_canary_enabled(env)
        self.env = dict(env)
        self.execution_authority = "NONE"
        self.mode = "CANARY"

    def request(
        self,
        method: str,
        url: str,
        headers: dict,
        json_body: dict | None,
    ) -> dict:
        assert_real_canary_enabled(self.env)

        data = None
        request_headers = dict(headers or {})
        if json_body is not None:
            data = json.dumps(json_body).encode("utf-8")
            request_headers.setdefault("Content-Type", "application/json")

        request = urllib.request.Request(
            url=url,
            data=data,
            headers=request_headers,
            method=method,
        )

        try:
            with urllib.request.urlopen(request, timeout=15) as response:
                raw = response.read().decode("utf-8")
                parsed = json.loads(raw) if raw else {}
                return {
                    "status_code": response.status,
                    "json": parsed,
                }
        except urllib.error.HTTPError as exc:
            return normalize_transport_error(exc)
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            return normalize_transport_error(exc)
