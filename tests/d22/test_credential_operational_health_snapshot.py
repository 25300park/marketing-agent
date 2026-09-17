
from __future__ import annotations

import unittest

from production_health_service import ProductionHealthService


class CredentialOperationalHealthSnapshotTests(unittest.TestCase):
    def setUp(self):
        self.service = object.__new__(ProductionHealthService)

    def build(self, lifecycle, **kwargs):
        return self.service.build_credential_operational_snapshot(
            provider="facebook",
            credential_ref=(
                "credential-ref://facebook/page-publisher-primary"
            ),
            lifecycle=lifecycle,
            now="2026-09-16T00:00:00+00:00",
            freshness_ttl_seconds=900,
            **kwargs,
        )

    def lifecycle(
        self,
        *,
        state="VALID",
        checked_at="2026-09-15T23:55:00+00:00",
        expires_at="2026-10-16T00:00:00+00:00",
        rotation_status="ACTIVE",
        warning_required=False,
    ):
        return {
            "health_state": state,
            "checked_at": checked_at,
            "expires_at": expires_at,
            "rotation_status": rotation_status,
            "warning_required": warning_required,
        }

    def test_valid_maps_to_no_action(self):
        result = self.build(self.lifecycle())
        self.assertEqual(result["provider"], "FACEBOOK")
        self.assertEqual(result["health_state"], "VALID")
        self.assertEqual(result["action_required"], "NONE")
        self.assertEqual(result["safe_reason_code"], "")
        self.assertFalse(result["warning_required"])
        self.assertEqual(result["freshness"], "FRESH")
        self.assertGreater(result["remaining_seconds"], 0)

    def test_expiring_maps_to_rotation_recommended(self):
        result = self.build(
            self.lifecycle(
                state="EXPIRING",
                expires_at="2026-09-20T00:00:00+00:00",
                warning_required=True,
            )
        )
        self.assertEqual(result["health_state"], "EXPIRING")
        self.assertEqual(
            result["action_required"],
            "ROTATION_RECOMMENDED",
        )
        self.assertEqual(
            result["safe_reason_code"],
            "CREDENTIAL_EXPIRING",
        )
        self.assertTrue(result["warning_required"])

    def test_expired_maps_to_rotation_required(self):
        result = self.build(
            self.lifecycle(
                state="EXPIRED",
                expires_at="2026-09-15T00:00:00+00:00",
            )
        )
        self.assertEqual(result["health_state"], "EXPIRED")
        self.assertEqual(
            result["action_required"],
            "ROTATION_REQUIRED",
        )
        self.assertEqual(
            result["safe_reason_code"],
            "CREDENTIAL_EXPIRED",
        )
        self.assertLessEqual(result["remaining_seconds"], 0)

    def test_unknown_maps_to_investigation_required(self):
        result = self.build(
            self.lifecycle(
                state="UNKNOWN",
                expires_at="",
            )
        )
        self.assertEqual(result["health_state"], "UNKNOWN")
        self.assertEqual(
            result["action_required"],
            "INVESTIGATION_REQUIRED",
        )
        self.assertEqual(
            result["safe_reason_code"],
            "CREDENTIAL_HEALTH_UNKNOWN",
        )
        self.assertIsNone(result["remaining_seconds"])

    def test_invalid_state_fails_safe_to_unknown(self):
        result = self.build(
            self.lifecycle(
                state="BROKEN",
            )
        )
        self.assertEqual(result["health_state"], "UNKNOWN")
        self.assertEqual(
            result["action_required"],
            "INVESTIGATION_REQUIRED",
        )

    def test_missing_checked_at_is_unknown_freshness(self):
        result = self.build(
            self.lifecycle(
                checked_at="",
            )
        )
        self.assertEqual(result["freshness"], "UNKNOWN")

    def test_old_checked_at_is_stale(self):
        result = self.build(
            self.lifecycle(
                checked_at="2026-09-15T20:00:00+00:00",
            )
        )
        self.assertEqual(result["freshness"], "STALE")

    def test_future_checked_at_is_unknown_freshness(self):
        result = self.build(
            self.lifecycle(
                checked_at="2026-09-17T00:00:00+00:00",
            )
        )
        self.assertEqual(result["freshness"], "UNKNOWN")

    def test_snapshot_is_secret_safe_by_whitelist(self):
        lifecycle = self.lifecycle()
        lifecycle["secret"] = "VERY_SECRET"
        lifecycle["access_token"] = "VERY_SECRET"
        lifecycle["authorization"] = "Bearer VERY_SECRET"

        result = self.build(lifecycle)
        text = str(result)

        self.assertNotIn("VERY_SECRET", text)
        self.assertNotIn("secret", result)
        self.assertNotIn("access_token", result)
        self.assertNotIn("authorization", result)

    def test_contract_has_exact_safe_fields(self):
        result = self.build(self.lifecycle())
        self.assertEqual(
            set(result),
            {
                "provider",
                "credential_ref",
                "health_state",
                "warning_required",
                "expires_at",
                "remaining_seconds",
                "rotation_status",
                "checked_at",
                "freshness",
                "action_required",
                "safe_reason_code",
            },
        )


if __name__ == "__main__":
    unittest.main()
