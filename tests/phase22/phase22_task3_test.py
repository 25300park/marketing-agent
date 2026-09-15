from phase22_credential_boundary import (
    redact_sensitive,
    resolve_credential,
    validate_credential_ref,
    validate_credential_scope,
)


def test_credential_reference_is_opaque_and_resolves_only_server_side():
    env = {"PH22_META_PAGE_001_TOKEN": "super-secret-token"}
    assert validate_credential_ref("credref:meta-page-001") is True

    resolved = resolve_credential("credref:meta-page-001", env)
    assert resolved["credential_ref"] == "credref:meta-page-001"
    assert resolved["secret_value"] == "super-secret-token"
    assert resolved["source"] == "ENVIRONMENT"


def test_unknown_or_missing_credential_reference_fails_closed():
    assert validate_credential_ref("plain-secret") is False
    assert validate_credential_ref("") is False

    try:
        resolve_credential("credref:unknown", {})
    except ValueError as exc:
        assert str(exc) == "UNKNOWN_CREDENTIAL_REFERENCE"
    else:
        raise AssertionError("unknown credential ref must fail closed")

    try:
        resolve_credential(
            "credref:meta-page-001",
            {},
        )
    except ValueError as exc:
        assert str(exc) == "CREDENTIAL_SECRET_UNAVAILABLE"
    else:
        raise AssertionError("missing secret must fail closed")


def test_credential_scope_is_provider_channel_asset_and_operation_bound():
    binding = {
        "credential_ref": "credref:meta-page-001",
        "provider": "META",
        "channel": "FACEBOOK",
        "asset_ids": ["page-001"],
        "allowed_operations": ["PUBLISH"],
    }

    allowed = validate_credential_scope(
        binding,
        {
            "credential_ref": "credref:meta-page-001",
            "provider": "META",
            "channel": "FACEBOOK",
            "asset_id": "page-001",
            "operation": "PUBLISH",
        },
    )
    assert allowed["allowed"] is True
    assert allowed["reason"] == "CREDENTIAL_SCOPE_ALLOWED"

    mismatch = validate_credential_scope(
        binding,
        {
            "credential_ref": "credref:meta-page-001",
            "provider": "META",
            "channel": "FACEBOOK",
            "asset_id": "page-999",
            "operation": "PUBLISH",
        },
    )
    assert mismatch["allowed"] is False
    assert mismatch["reason"] == "CREDENTIAL_ASSET_SCOPE_MISMATCH"


def test_redaction_removes_secret_bearing_fields_recursively():
    value = {
        "credential_ref": "credref:meta-page-001",
        "token": "super-secret-token",
        "nested": {
            "password": "pw",
            "authorization": "Bearer abc",
            "safe": "visible",
        },
    }
    redacted = redact_sensitive(value)

    rendered = str(redacted)
    assert "super-secret-token" not in rendered
    assert "Bearer abc" not in rendered
    assert "'pw'" not in rendered
    assert redacted["token"] == "[REDACTED]"
    assert redacted["nested"]["safe"] == "visible"


if __name__ == "__main__":
    test_credential_reference_is_opaque_and_resolves_only_server_side()
    test_unknown_or_missing_credential_reference_fails_closed()
    test_credential_scope_is_provider_channel_asset_and_operation_bound()
    test_redaction_removes_secret_bearing_fields_recursively()
    print("PHASE22_TASK3 = PASS")
