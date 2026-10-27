# -*- coding: utf-8 -*-
"""MVP-4A credential policy narrowing: only WordPress.com OAuth access tokens (OAUTH_ACCESS_TOKEN_REF) may omit
expires_at. App passwords and every other channel keep the mandatory expiry. No network, no real secrets."""
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from credential_policy_registry import CredentialPolicyRegistry  # noqa: E402
from credential_resolver import CredentialResolver  # noqa: E402
from credential_security_service import CredentialSecurityService  # noqa: E402

FUTURE = (datetime.now(timezone.utc) + timedelta(days=30)).isoformat()
PAST = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
WP_REF = "credential-ref://wordpress/production-main"
FB_REF = "credential-ref://facebook/page-main"


def require(condition, marker):
    if not condition:
        raise AssertionError(marker)
    print(marker, '= True')


def _meta(credential_type, expires_at=None, channel="WORDPRESS", scopes=("posts:write",)):
    meta = {"channel": channel, "credential_type": credential_type, "scopes": list(scopes), "rotation_status": "ACTIVE"}
    if expires_at is not None:
        meta["expires_at"] = expires_at
    return meta


def _validate(channel, ref, meta):
    try:
        return CredentialSecurityService().validate(channel=channel, credential_ref=ref, credential_metadata=meta), None
    except ValueError as exc:
        return None, str(exc)


class _Secrets:
    def resolve(self, name):
        if name == "PH22_WORDPRESS_ACCESS_TOKEN":
            return "oauth-test-token"
        raise ValueError("RUNTIME_SECRET_NOT_FOUND")


def test_policy_shape():
    wp = CredentialPolicyRegistry().get_policy("WORDPRESS")
    require(wp["expiry_required"] is True, 'MVP4A_POLICY_WORDPRESS_EXPIRY_STILL_REQUIRED_PASS')
    require(set(wp["expiry_optional_credential_types"]) == {"OAUTH_ACCESS_TOKEN_REF"}, 'MVP4A_POLICY_ONLY_OAUTH_OPTIONAL_PASS')
    others = [c for c in CredentialPolicyRegistry().channels() if c != "WORDPRESS"]
    require(all(CredentialPolicyRegistry().get_policy(c)["expiry_required"] is True
                and not CredentialPolicyRegistry().get_policy(c).get("expiry_optional_credential_types") for c in others),
            'MVP4A_POLICY_OTHER_CHANNELS_UNCHANGED_PASS')


def test_wordpress_oauth():
    ok, err = _validate("WORDPRESS", WP_REF, _meta("OAUTH_ACCESS_TOKEN_REF"))
    require(err is None and ok["valid"], 'MVP4A_OAUTH_WITHOUT_EXPIRY_PASS')
    ok, err = _validate("WORDPRESS", WP_REF, _meta("OAUTH_ACCESS_TOKEN_REF", FUTURE))
    require(err is None and ok["valid"], 'MVP4A_OAUTH_WITH_EXPIRY_PASS')
    _, err = _validate("WORDPRESS", WP_REF, _meta("OAUTH_ACCESS_TOKEN_REF", PAST))
    require(err == "CREDENTIAL_EXPIRED", 'MVP4A_OAUTH_SUPPLIED_EXPIRY_STILL_ENFORCED_PASS')
    resolved = CredentialResolver(secret_provider=_Secrets()).resolve_wordpress_oauth(
        credential_ref=WP_REF, credential_metadata=_meta("OAUTH_ACCESS_TOKEN_REF"))
    require(resolved["access_token"] == "oauth-test-token" and resolved["safe_context"]["secret_resolved"],
            'MVP4A_OAUTH_RESOLVER_PATH_WITHOUT_EXPIRY_PASS')


def test_wordpress_app_password_unchanged():
    _, err = _validate("WORDPRESS", WP_REF, _meta("APP_PASSWORD_REF"))
    require(err is not None, 'MVP4A_APP_PASSWORD_WITHOUT_EXPIRY_FAILS_PASS')
    _, err = _validate("WORDPRESS", WP_REF, _meta("APP_PASSWORD_REF", PAST))
    require(err == "CREDENTIAL_EXPIRED", 'MVP4A_APP_PASSWORD_EXPIRED_FAILS_PASS')
    ok, err = _validate("WORDPRESS", WP_REF, _meta("APP_PASSWORD_REF", FUTURE))
    require(err is None and ok["valid"], 'MVP4A_APP_PASSWORD_WITH_EXPIRY_PASS')
    _, err = _validate("WORDPRESS", WP_REF, _meta("SOME_OTHER_REF"))
    require(err == "CREDENTIAL_TYPE_INVALID", 'MVP4A_UNKNOWN_WORDPRESS_TYPE_STILL_INVALID_PASS')


def test_other_channels_unchanged():
    fb = _meta("PAGE_ACCESS_TOKEN_REF", channel="FACEBOOK", scopes=("pages_manage_posts",))
    _, err = _validate("FACEBOOK", FB_REF, fb)
    require(err is not None, 'MVP4A_FACEBOOK_WITHOUT_EXPIRY_STILL_FAILS_PASS')
    _, err = _validate("FACEBOOK", FB_REF, _meta("OAUTH_ACCESS_TOKEN_REF", channel="FACEBOOK", scopes=("pages_manage_posts",)))
    require(err == "CREDENTIAL_TYPE_INVALID", 'MVP4A_OAUTH_TYPE_NOT_ALLOWED_ON_FACEBOOK_PASS')


if __name__ == '__main__':
    for name, fn in sorted(globals().items()):
        if name.startswith('test_') and callable(fn):
            fn()
