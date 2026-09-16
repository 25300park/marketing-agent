
from datetime import datetime, timedelta, timezone
import os
import unittest

from credential_health_service import (
    CredentialHealthService,
    VALID,
    EXPIRING,
    EXPIRED,
    UNKNOWN,
)


class DummyStore:
    pass


class CredentialHealthLifecycleExtensionTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(
            2026,
            9,
            16,
            10,
            0,
            tzinfo=timezone.utc,
        )
        self.service = CredentialHealthService(
            DummyStore()
        )

    def evaluate(self, **overrides):
        values = {
            "channel": "FACEBOOK",
            "credential_ref": (
                "credential-ref://facebook/"
                "page-publisher-primary"
            ),
            "provider_identity_verified": True,
            "target_binding_verified": True,
            "secret_resolved": True,
            "scope_status": "PROVEN_WRITE_CAPABILITY",
            "expires_at": (
                self.now
                + timedelta(days=30)
            ).isoformat(),
            "expiry_source": "provider",
            "rotation_status": "ACTIVE",
            "checked_at": self.now,
        }
        values.update(overrides)
        return self.service.evaluate_lifecycle(
            **values
        )

    def test_valid_outside_warning_window(self):
        result = self.evaluate()
        self.assertEqual(
            result["health_state"],
            VALID,
        )
        self.assertTrue(
            result["live_allowed"]
        )
        self.assertFalse(
            result["warning_required"]
        )
        self.assertEqual(
            result["block_code"],
            "",
        )

    def test_expiring_inside_default_window(self):
        result = self.evaluate(
            expires_at=(
                self.now
                + timedelta(days=3)
            ).isoformat()
        )
        self.assertEqual(
            result["health_state"],
            EXPIRING,
        )
        self.assertTrue(
            result["live_allowed"]
        )
        self.assertTrue(
            result["warning_required"]
        )

    def test_expired_is_fail_closed(self):
        result = self.evaluate(
            expires_at=(
                self.now
                - timedelta(seconds=1)
            ).isoformat()
        )
        self.assertEqual(
            result["health_state"],
            EXPIRED,
        )
        self.assertFalse(
            result["live_allowed"]
        )
        self.assertEqual(
            result["block_code"],
            "CREDENTIAL_EXPIRED",
        )

        with self.assertRaisesRegex(
            ValueError,
            "CREDENTIAL_EXPIRED",
        ):
            self.service.require_live_allowed(
                result
            )

    def test_unknown_is_fail_closed_when_expiry_missing(self):
        result = self.evaluate(
            expires_at=""
        )
        self.assertEqual(
            result["health_state"],
            UNKNOWN,
        )
        self.assertFalse(
            result["live_allowed"]
        )

        with self.assertRaisesRegex(
            ValueError,
            "CREDENTIAL_HEALTH_UNKNOWN",
        ):
            self.service.require_live_allowed(
                result
            )

    def test_unknown_when_binding_not_verified(self):
        result = self.evaluate(
            target_binding_verified=False
        )
        self.assertEqual(
            result["health_state"],
            UNKNOWN,
        )

    def test_unknown_when_secret_not_resolved(self):
        result = self.evaluate(
            secret_resolved=False
        )
        self.assertEqual(
            result["health_state"],
            UNKNOWN,
        )

    def test_naive_expiry_is_unknown(self):
        result = self.evaluate(
            expires_at="2026-09-20T10:00:00"
        )
        self.assertEqual(
            result["health_state"],
            UNKNOWN,
        )

    def test_warning_threshold_env_override(self):
        old = os.environ.get(
            "FACEBOOK_CREDENTIAL_EXPIRY_WARNING_DAYS"
        )

        try:
            os.environ[
                "FACEBOOK_CREDENTIAL_EXPIRY_WARNING_DAYS"
            ] = "14"

            result = self.service.evaluate_lifecycle(
                channel="FACEBOOK",
                credential_ref=(
                    "credential-ref://facebook/"
                    "page-publisher-primary"
                ),
                provider_identity_verified=True,
                target_binding_verified=True,
                secret_resolved=True,
                scope_status=(
                    "PROVEN_WRITE_CAPABILITY"
                ),
                expires_at=(
                    self.now
                    + timedelta(days=10)
                ).isoformat(),
                expiry_source="provider",
                rotation_status="ACTIVE",
                checked_at=self.now,
            )

            self.assertEqual(
                result["health_state"],
                EXPIRING,
            )
            self.assertEqual(
                result["warning_threshold_days"],
                14,
            )
        finally:
            if old is None:
                os.environ.pop(
                    "FACEBOOK_CREDENTIAL_EXPIRY_WARNING_DAYS",
                    None,
                )
            else:
                os.environ[
                    "FACEBOOK_CREDENTIAL_EXPIRY_WARNING_DAYS"
                ] = old

    def test_result_contains_no_raw_secret_fields(self):
        result = self.evaluate()

        self.assertNotIn(
            "secret",
            result,
        )
        self.assertNotIn(
            "access_token",
            result,
        )
        self.assertNotIn(
            "refresh_token",
            result,
        )

    def test_legacy_public_api_is_preserved(self):
        for method_name in (
            "record_health",
            "get_health",
            "require_healthy",
            "revalidate_local",
        ):
            self.assertTrue(
                callable(
                    getattr(
                        self.service,
                        method_name,
                        None,
                    )
                )
            )


if __name__ == "__main__":
    unittest.main()
