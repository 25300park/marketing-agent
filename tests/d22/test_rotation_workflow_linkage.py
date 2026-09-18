
from __future__ import annotations

import unittest
from publishing_dashboard_service import PublishingDashboardService


class RotationWorkflowLinkageTests(unittest.TestCase):
    def setUp(self):
        self.service = object.__new__(PublishingDashboardService)

    def row(self, **overrides):
        item = {
            "provider": "FACEBOOK",
            "channel": "FACEBOOK",
            "credential_ref": "credential-ref://facebook/page-publisher-primary",
            "health_state": "VALID",
            "freshness": "FRESH",
            "alert_state": "NONE",
            "action_required": "NONE",
            "safe_reason_code": "",
            "checked_at": "2026-09-16T00:00:00+00:00",
            "expires_at": "2026-10-16T00:00:00+00:00",
        }
        item.update(overrides)
        return item

    def test_none_has_no_rotation_linkage(self):
        result = self.service._credential_rotation_workflow_link(self.row())
        self.assertEqual(result["rotation_workflow_state"], "NONE")
        self.assertFalse(result["rotation_allowed"])
        self.assertEqual(result["rotation_priority"], "NONE")
        self.assertEqual(result["workflow_type"], "MANUAL_ROTATION")

    def test_recommended_allows_manual_rotation(self):
        result = self.service._credential_rotation_workflow_link(
            self.row(
                health_state="EXPIRING",
                alert_state="WARNING",
                action_required="ROTATION_RECOMMENDED",
                safe_reason_code="CREDENTIAL_EXPIRING",
            )
        )
        self.assertEqual(result["rotation_workflow_state"], "ROTATION_RECOMMENDED")
        self.assertTrue(result["rotation_allowed"])
        self.assertEqual(result["rotation_priority"], "NORMAL")

    def test_required_allows_high_priority_manual_rotation(self):
        result = self.service._credential_rotation_workflow_link(
            self.row(
                health_state="EXPIRED",
                alert_state="CRITICAL",
                action_required="ROTATION_REQUIRED",
                safe_reason_code="CREDENTIAL_EXPIRED",
            )
        )
        self.assertEqual(result["rotation_workflow_state"], "ROTATION_REQUIRED")
        self.assertTrue(result["rotation_allowed"])
        self.assertEqual(result["rotation_priority"], "HIGH")

    def test_investigation_blocks_rotation(self):
        result = self.service._credential_rotation_workflow_link(
            self.row(
                health_state="UNKNOWN",
                freshness="UNKNOWN",
                alert_state="WARNING",
                action_required="INVESTIGATION_REQUIRED",
                safe_reason_code="CREDENTIAL_HEALTH_UNKNOWN",
            )
        )
        self.assertEqual(result["rotation_workflow_state"], "INVESTIGATION_REQUIRED")
        self.assertFalse(result["rotation_allowed"])

    def test_stale_blocks_even_when_recommended(self):
        result = self.service._credential_rotation_workflow_link(
            self.row(
                health_state="EXPIRING",
                freshness="STALE",
                alert_state="WARNING",
                action_required="ROTATION_RECOMMENDED",
                safe_reason_code="CREDENTIAL_HEALTH_STALE",
            )
        )
        self.assertEqual(result["rotation_workflow_state"], "INVESTIGATION_REQUIRED")
        self.assertFalse(result["rotation_allowed"])

    def test_unknown_action_fails_safe(self):
        result = self.service._credential_rotation_workflow_link(
            self.row(action_required="SOMETHING_ELSE")
        )
        self.assertEqual(result["rotation_workflow_state"], "INVESTIGATION_REQUIRED")
        self.assertFalse(result["rotation_allowed"])

    def test_linkage_is_secret_safe(self):
        item = self.row(action_required="ROTATION_REQUIRED")
        item["secret"] = "VERY_SECRET"
        item["access_token"] = "VERY_SECRET"
        item["authorization"] = "Bearer VERY_SECRET"

        result = self.service._credential_rotation_workflow_link(item)
        text = str(result)

        self.assertNotIn("VERY_SECRET", text)
        self.assertNotIn("secret", result)
        self.assertNotIn("access_token", result)
        self.assertNotIn("authorization", result)

    def test_contract_has_exact_safe_fields(self):
        result = self.service._credential_rotation_workflow_link(
            self.row(action_required="ROTATION_RECOMMENDED")
        )
        self.assertEqual(
            set(result),
            {
                "provider",
                "credential_ref",
                "health_state",
                "alert_state",
                "action_required",
                "rotation_workflow_state",
                "rotation_allowed",
                "rotation_priority",
                "workflow_type",
                "workflow_service",
                "safe_reason_code",
                "checked_at",
                "expires_at",
            },
        )


if __name__ == "__main__":
    unittest.main()
