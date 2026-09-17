
from __future__ import annotations

import unittest

from production_health_service import ProductionHealthService


class CredentialExpiryAlertStateTests(unittest.TestCase):
    def setUp(self):
        self.service = object.__new__(ProductionHealthService)

    def snapshot(
        self,
        *,
        provider="FACEBOOK",
        credential_ref="credential-ref://facebook/page-publisher-primary",
        health_state="VALID",
        warning_required=False,
        expires_at="2026-10-16T00:00:00+00:00",
        remaining_seconds=2505600.0,
        rotation_status="ACTIVE",
        checked_at="2026-09-16T00:00:00+00:00",
        freshness="FRESH",
        action_required="NONE",
        safe_reason_code="",
    ):
        return {
            "provider": provider,
            "credential_ref": credential_ref,
            "health_state": health_state,
            "warning_required": warning_required,
            "expires_at": expires_at,
            "remaining_seconds": remaining_seconds,
            "rotation_status": rotation_status,
            "checked_at": checked_at,
            "freshness": freshness,
            "action_required": action_required,
            "safe_reason_code": safe_reason_code,
        }

    def test_valid_fresh_snapshot_has_no_alert(self):
        result = self.service.build_credential_expiry_alert(
            self.snapshot()
        )

        self.assertEqual(result["alert_state"], "NONE")
        self.assertEqual(result["severity"], "NONE")
        self.assertEqual(result["code"], "")
        self.assertEqual(result["action_required"], "NONE")
        self.assertFalse(result["acknowledgement_required"])

    def test_expiring_maps_to_warning(self):
        result = self.service.build_credential_expiry_alert(
            self.snapshot(
                health_state="EXPIRING",
                warning_required=True,
                remaining_seconds=345600.0,
                action_required="ROTATION_RECOMMENDED",
                safe_reason_code="CREDENTIAL_EXPIRING",
            )
        )

        self.assertEqual(result["alert_state"], "WARNING")
        self.assertEqual(result["severity"], "WARNING")
        self.assertEqual(result["code"], "CREDENTIAL_EXPIRING")
        self.assertEqual(
            result["action_required"],
            "ROTATION_RECOMMENDED",
        )
        self.assertTrue(result["acknowledgement_required"])

    def test_expired_maps_to_critical(self):
        result = self.service.build_credential_expiry_alert(
            self.snapshot(
                health_state="EXPIRED",
                remaining_seconds=-60.0,
                action_required="ROTATION_REQUIRED",
                safe_reason_code="CREDENTIAL_EXPIRED",
            )
        )

        self.assertEqual(result["alert_state"], "CRITICAL")
        self.assertEqual(result["severity"], "CRITICAL")
        self.assertEqual(result["code"], "CREDENTIAL_EXPIRED")
        self.assertEqual(
            result["action_required"],
            "ROTATION_REQUIRED",
        )
        self.assertTrue(result["acknowledgement_required"])

    def test_unknown_maps_to_warning_investigation(self):
        result = self.service.build_credential_expiry_alert(
            self.snapshot(
                health_state="UNKNOWN",
                expires_at="",
                remaining_seconds=None,
                action_required="INVESTIGATION_REQUIRED",
                safe_reason_code="CREDENTIAL_HEALTH_UNKNOWN",
            )
        )

        self.assertEqual(result["alert_state"], "WARNING")
        self.assertEqual(result["severity"], "WARNING")
        self.assertEqual(
            result["code"],
            "CREDENTIAL_HEALTH_UNKNOWN",
        )
        self.assertEqual(
            result["action_required"],
            "INVESTIGATION_REQUIRED",
        )

    def test_stale_valid_snapshot_maps_to_stale_warning(self):
        result = self.service.build_credential_expiry_alert(
            self.snapshot(
                freshness="STALE",
            )
        )

        self.assertEqual(result["alert_state"], "WARNING")
        self.assertEqual(result["severity"], "WARNING")
        self.assertEqual(
            result["code"],
            "CREDENTIAL_HEALTH_STALE",
        )
        self.assertEqual(
            result["action_required"],
            "INVESTIGATION_REQUIRED",
        )

    def test_unknown_freshness_maps_to_stale_warning(self):
        result = self.service.build_credential_expiry_alert(
            self.snapshot(
                freshness="UNKNOWN",
            )
        )

        self.assertEqual(result["alert_state"], "WARNING")
        self.assertEqual(
            result["code"],
            "CREDENTIAL_HEALTH_STALE",
        )

    def test_expired_precedes_stale_freshness(self):
        result = self.service.build_credential_expiry_alert(
            self.snapshot(
                health_state="EXPIRED",
                freshness="STALE",
                remaining_seconds=-60.0,
                action_required="ROTATION_REQUIRED",
                safe_reason_code="CREDENTIAL_EXPIRED",
            )
        )

        self.assertEqual(result["alert_state"], "CRITICAL")
        self.assertEqual(result["code"], "CREDENTIAL_EXPIRED")

    def test_invalid_health_state_fails_safe_to_unknown(self):
        result = self.service.build_credential_expiry_alert(
            self.snapshot(
                health_state="BROKEN",
                action_required="NONE",
                safe_reason_code="",
            )
        )

        self.assertEqual(result["alert_state"], "WARNING")
        self.assertEqual(
            result["code"],
            "CREDENTIAL_HEALTH_UNKNOWN",
        )
        self.assertEqual(
            result["action_required"],
            "INVESTIGATION_REQUIRED",
        )

    def test_alert_is_deterministic(self):
        snapshot = self.snapshot(
            health_state="EXPIRING",
            warning_required=True,
            remaining_seconds=345600.0,
            action_required="ROTATION_RECOMMENDED",
            safe_reason_code="CREDENTIAL_EXPIRING",
        )

        first = self.service.build_credential_expiry_alert(snapshot)
        second = self.service.build_credential_expiry_alert(snapshot)

        self.assertEqual(first, second)

    def test_alert_is_secret_safe_by_whitelist(self):
        snapshot = self.snapshot(
            health_state="EXPIRING",
            warning_required=True,
            action_required="ROTATION_RECOMMENDED",
            safe_reason_code="CREDENTIAL_EXPIRING",
        )
        snapshot["secret"] = "VERY_SECRET"
        snapshot["access_token"] = "VERY_SECRET"
        snapshot["authorization"] = "Bearer VERY_SECRET"

        result = self.service.build_credential_expiry_alert(snapshot)
        text = str(result)

        self.assertNotIn("VERY_SECRET", text)
        self.assertNotIn("secret", result)
        self.assertNotIn("access_token", result)
        self.assertNotIn("authorization", result)

    def test_contract_has_exact_safe_fields(self):
        result = self.service.build_credential_expiry_alert(
            self.snapshot()
        )

        self.assertEqual(
            set(result),
            {
                "provider",
                "credential_ref",
                "health_state",
                "freshness",
                "alert_state",
                "severity",
                "code",
                "action_required",
                "warning_required",
                "acknowledgement_required",
                "expires_at",
                "remaining_seconds",
                "rotation_status",
                "checked_at",
            },
        )


if __name__ == "__main__":
    unittest.main()
