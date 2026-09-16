
from __future__ import annotations

import unittest

from facebook_real_publisher_adapter import FacebookRealPublisherAdapter


class FakeCredentialResolver:
    def __init__(self, result=None, error=None):
        self.result = result
        self.error = error
        self.calls = []

    def resolve(self, channel, credential_ref, credential_metadata):
        self.calls.append(
            (channel, credential_ref, credential_metadata)
        )
        if self.error is not None:
            raise ValueError(self.error)
        return self.result


class ExplodingTransport:
    def __getattr__(self, name):
        raise AssertionError(
            "health_check must not use provider transport"
        )


def make_adapter(resolver):
    adapter = object.__new__(FacebookRealPublisherAdapter)
    adapter.credential_resolver = resolver
    adapter.transport = ExplodingTransport()
    adapter.timeout_seconds = 30
    return adapter


class FacebookRealPublisherAdapterHealthCheckTests(unittest.TestCase):
    def metadata(self, **overrides):
        item = {
            "credential_type": "PAGE_ACCESS_TOKEN_REF",
            "scopes": ["pages_manage_posts"],
            "expires_at": "2026-12-31T23:59:59+00:00",
            "expiry_source": "OPERATOR_VERIFIED",
            "rotation_status": "ACTIVE",
            "provider_identity_verified": True,
            "target_binding_verified": True,
            "scope_status": "VALID",
        }
        item.update(overrides)
        return item

    def test_health_check_returns_safe_lifecycle_evidence(self):
        resolver = FakeCredentialResolver(
            result={
                "secret": "VERY_SECRET_TOKEN",
            }
        )
        adapter = make_adapter(resolver)

        result = adapter.health_check(
            "credential-ref://facebook/page-publisher-primary",
            self.metadata(),
        )

        self.assertTrue(result["healthy"])
        self.assertEqual(result["channel"], "FACEBOOK")
        self.assertTrue(result["secret_resolved"])
        self.assertEqual(
            result["credential_type"],
            "PAGE_ACCESS_TOKEN_REF",
        )
        self.assertEqual(
            result["scopes"],
            ["pages_manage_posts"],
        )
        self.assertEqual(result["scope_status"], "VALID")
        self.assertEqual(
            result["expires_at"],
            "2026-12-31T23:59:59+00:00",
        )
        self.assertEqual(
            result["expiry_source"],
            "OPERATOR_VERIFIED",
        )
        self.assertEqual(
            result["rotation_status"],
            "ACTIVE",
        )
        self.assertTrue(
            result["provider_identity_verified"]
        )
        self.assertTrue(
            result["target_binding_verified"]
        )
        self.assertFalse(result["network_used"])
        self.assertNotIn(
            "VERY_SECRET_TOKEN",
            str(result),
        )
        self.assertNotIn("secret", result)
        self.assertNotIn("access_token", result)
        self.assertNotIn("authorization", result)

    def test_health_check_uses_existing_resolver_contract(self):
        metadata = self.metadata()
        resolver = FakeCredentialResolver(
            result={"secret": "TOKEN"}
        )
        adapter = make_adapter(resolver)

        adapter.health_check(
            "credential-ref://facebook/page-publisher-primary",
            metadata,
        )

        self.assertEqual(len(resolver.calls), 1)
        channel, ref, supplied_metadata = resolver.calls[0]
        self.assertEqual(channel, "FACEBOOK")
        self.assertEqual(
            ref,
            "credential-ref://facebook/page-publisher-primary",
        )
        self.assertEqual(
            supplied_metadata,
            metadata,
        )

    def test_missing_resolved_secret_fails_closed_safely(self):
        resolver = FakeCredentialResolver(
            result={}
        )
        adapter = make_adapter(resolver)

        result = adapter.health_check(
            "credential-ref://facebook/page-publisher-primary",
            self.metadata(),
        )

        self.assertFalse(result["healthy"])
        self.assertFalse(result["secret_resolved"])
        self.assertEqual(
            result["safe_error_code"],
            "CREDENTIAL_RESOLUTION_FAILED",
        )
        self.assertFalse(result["network_used"])

    def test_resolver_validation_error_fails_closed_safely(self):
        resolver = FakeCredentialResolver(
            error="CREDENTIAL_METADATA_INVALID"
        )
        adapter = make_adapter(resolver)

        result = adapter.health_check(
            "credential-ref://facebook/page-publisher-primary",
            self.metadata(),
        )

        self.assertFalse(result["healthy"])
        self.assertFalse(result["secret_resolved"])
        self.assertEqual(
            result["safe_error_code"],
            "CREDENTIAL_METADATA_INVALID",
        )
        self.assertFalse(result["network_used"])

    def test_missing_credential_reference_fails_closed(self):
        resolver = FakeCredentialResolver(
            result={"secret": "TOKEN"}
        )
        adapter = make_adapter(resolver)

        result = adapter.health_check(
            "",
            self.metadata(),
        )

        self.assertFalse(result["healthy"])
        self.assertEqual(
            result["safe_error_code"],
            "CREDENTIAL_REFERENCE_REQUIRED",
        )
        self.assertEqual(resolver.calls, [])

    def test_invalid_metadata_shape_fails_closed(self):
        resolver = FakeCredentialResolver(
            result={"secret": "TOKEN"}
        )
        adapter = make_adapter(resolver)

        result = adapter.health_check(
            "credential-ref://facebook/page-publisher-primary",
            ["not", "a", "mapping"],
        )

        self.assertFalse(result["healthy"])
        self.assertEqual(
            result["safe_error_code"],
            "CREDENTIAL_METADATA_INVALID",
        )
        self.assertEqual(resolver.calls, [])

    def test_health_check_never_calls_transport(self):
        resolver = FakeCredentialResolver(
            result={"secret": "TOKEN"}
        )
        adapter = make_adapter(resolver)

        result = adapter.health_check(
            "credential-ref://facebook/page-publisher-primary",
            self.metadata(),
        )

        self.assertTrue(result["healthy"])
        self.assertFalse(result["network_used"])


if __name__ == "__main__":
    unittest.main()
