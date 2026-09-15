# -*- coding: utf-8 -*-
"""Phase 3-B credential reference and secret-safety contracts."""

from __future__ import annotations

from datetime import datetime, timezone
import re


CREDENTIAL_REF_SCHEME = "credential-ref"

_SECRET_KEYS = {
    "token",
    "access_token",
    "refresh_token",
    "password",
    "passwd",
    "secret",
    "client_secret",
    "api_key",
    "apikey",
    "private_key",
    "bot_token",
    "app_password",
}

_PRIVATE_KEY_RE = re.compile(
    r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----",
    re.IGNORECASE,
)
_BEARER_RE = re.compile(
    r"\bBearer\s+[A-Za-z0-9._~+/=-]{16,}",
    re.IGNORECASE,
)
_JWT_RE = re.compile(
    r"\beyJ[A-Za-z0-9_-]{10,}\."
    r"[A-Za-z0-9_-]{10,}\."
    r"[A-Za-z0-9_-]{10,}\b"
)
_COMMON_KEY_RE = re.compile(
    r"\b(?:sk|pk|rk)-[A-Za-z0-9_-]{16,}\b",
    re.IGNORECASE,
)
_REF_RE = re.compile(
    r"^credential-ref://"
    r"(?P<channel>[a-z0-9_-]+)/"
    r"(?P<name>[A-Za-z0-9._-]+)$",
    re.IGNORECASE,
)


def parse_credential_ref(value):
    text = str(value or "").strip()
    match = _REF_RE.fullmatch(text)
    if not match:
        raise ValueError(
            "CREDENTIAL_REFERENCE_INVALID"
        )

    channel = match.group(
        "channel"
    ).strip().upper()
    name = match.group(
        "name"
    ).strip()
    if not channel or not name:
        raise ValueError(
            "CREDENTIAL_REFERENCE_INVALID"
        )

    return {
        "scheme": CREDENTIAL_REF_SCHEME,
        "channel": channel,
        "name": name,
    }


def redact_credential_ref(value):
    parsed = parse_credential_ref(value)
    return (
        f"{CREDENTIAL_REF_SCHEME}://"
        f"{parsed['channel'].lower()}/***"
    )


def _looks_like_secret(value):
    if not isinstance(value, str):
        return False
    text = value.strip()
    if not text:
        return False
    return bool(
        _PRIVATE_KEY_RE.search(text)
        or _BEARER_RE.search(text)
        or _JWT_RE.search(text)
        or _COMMON_KEY_RE.search(text)
    )


def assert_no_raw_secret(value):
    if isinstance(value, dict):
        for key, item in value.items():
            normalized = str(
                key or ""
            ).strip().lower()
            if normalized in _SECRET_KEYS:
                raise ValueError(
                    "RAW_SECRET_FIELD_FORBIDDEN"
                )
            assert_no_raw_secret(item)
        return True

    if isinstance(value, (list, tuple, set)):
        for item in value:
            assert_no_raw_secret(item)
        return True

    if _looks_like_secret(value):
        raise ValueError(
            "RAW_SECRET_VALUE_FORBIDDEN"
        )

    return True


def parse_expiry(value):
    text = str(value or "").strip()
    if not text:
        raise ValueError(
            "CREDENTIAL_EXPIRY_REQUIRED"
        )
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except Exception as exc:
        raise ValueError(
            "CREDENTIAL_EXPIRY_INVALID"
        ) from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(
            tzinfo=timezone.utc
        )
    return parsed.astimezone(
        timezone.utc
    )


def utc_now():
    return datetime.now(
        timezone.utc
    )
