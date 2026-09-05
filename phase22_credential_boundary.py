CREDENTIAL_ENV_MAP = {
    "credref:meta-page-001": "PH22_META_PAGE_001_TOKEN",
    "credref:meta-instagram-001": "PH22_META_INSTAGRAM_001_TOKEN",
    "credref:wordpress-site-001": "PH22_WORDPRESS_SITE_001_SECRET",
}

SENSITIVE_KEY_MARKERS = (
    "token",
    "secret",
    "password",
    "authorization",
    "cookie",
)


def _decision(allowed: bool, reason: str) -> dict:
    return {"allowed": allowed, "reason": reason}


def validate_credential_ref(credential_ref: str) -> bool:
    return (
        isinstance(credential_ref, str)
        and credential_ref.startswith("credref:")
        and credential_ref in CREDENTIAL_ENV_MAP
    )


def resolve_credential(credential_ref: str, env: dict) -> dict:
    if credential_ref not in CREDENTIAL_ENV_MAP:
        raise ValueError("UNKNOWN_CREDENTIAL_REFERENCE")

    env_key = CREDENTIAL_ENV_MAP[credential_ref]
    secret_value = env.get(env_key)
    if not secret_value:
        raise ValueError("CREDENTIAL_SECRET_UNAVAILABLE")

    return {
        "credential_ref": credential_ref,
        "source": "ENVIRONMENT",
        "secret_value": secret_value,
    }


def validate_credential_scope(binding: dict, delivery: dict) -> dict:
    if not isinstance(binding, dict) or not isinstance(delivery, dict):
        return _decision(False, "CREDENTIAL_SCOPE_INVALID")

    if binding.get("credential_ref") != delivery.get("credential_ref"):
        return _decision(False, "CREDENTIAL_REFERENCE_MISMATCH")

    if binding.get("provider") != delivery.get("provider"):
        return _decision(False, "CREDENTIAL_PROVIDER_SCOPE_MISMATCH")

    if binding.get("channel") != delivery.get("channel"):
        return _decision(False, "CREDENTIAL_CHANNEL_SCOPE_MISMATCH")

    if delivery.get("asset_id") not in binding.get("asset_ids", []):
        return _decision(False, "CREDENTIAL_ASSET_SCOPE_MISMATCH")

    if delivery.get("operation") not in binding.get("allowed_operations", []):
        return _decision(False, "CREDENTIAL_OPERATION_SCOPE_MISMATCH")

    return _decision(True, "CREDENTIAL_SCOPE_ALLOWED")


def redact_sensitive(value):
    if isinstance(value, dict):
        redacted = {}
        for key, item in value.items():
            lowered = str(key).lower()
            if any(marker in lowered for marker in SENSITIVE_KEY_MARKERS):
                redacted[key] = "[REDACTED]"
            else:
                redacted[key] = redact_sensitive(item)
        return redacted

    if isinstance(value, list):
        return [redact_sensitive(item) for item in value]

    if isinstance(value, tuple):
        return tuple(redact_sensitive(item) for item in value)

    return value
