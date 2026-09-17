
from __future__ import annotations

import json
import unittest

from publishing_dashboard_service import PublishingDashboardService


class FakeCursor:
    def __init__(self, rows):
        self._rows = rows

    def fetchall(self):
        return list(self._rows)


class FakeConnection:
    def __init__(self, health_rows):
        self.health_rows = health_rows

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def execute(self, sql):
        text = str(sql)

        if "marketing_provider_activation" in text:
            return FakeCursor([])

        if "marketing_credential_health" in text:
            return FakeCursor(self.health_rows)

        if "marketing_live_publish_confirms" in text:
            return FakeCursor([])

        if "marketing_publish_reconciliations" in text:
            return FakeCursor([])

        raise AssertionError(f"unexpected SQL: {text}")


class FakeStore:
    def __init__(self, health_rows):
        self.health_rows = health_rows

    def _connect(self):
        return FakeConnection(self.health_rows)


class EmptyQueue:
    def list_items(self, *, limit):
        return []


class EmptyReceipts:
    def list_receipts(self, *, limit):
        return []


class EmptyStates:
    def get_state(self, **kwargs):
        return None


class EmptyPublisher:
    def get_job(self, job_id):
        return None


class EmptyRecovery:
    def list_recoveries(self, *, limit):
        return []


def build_service(health_rows):
    return PublishingDashboardService(
        FakeStore(health_rows),
        queue_service=EmptyQueue(),
        receipt_service=EmptyReceipts(),
        state_service=EmptyStates(),
        publisher_service=EmptyPublisher(),
        recovery_service=EmptyRecovery(),
    )


def metadata(**overrides):
    item = {
        "health_state": "EXPIRING",
        "warning_required": True,
        "rotation_status": "ACTIVE",
    }
    item.update(overrides)
    return item


def health_row(**overrides):
    row = {
        "credential_ref": (
            "credential-ref://facebook/page-publisher-primary"
        ),
        "channel": "FACEBOOK",
        "status": "HEALTHY",
        "checked_at": "2026-09-16T00:00:00+00:00",
        "expires_at": "2026-09-20T00:00:00+00:00",
        "safe_metadata_json": json.dumps(metadata()),
        "evidence_hash": "a" * 64,
    }
    row.update(overrides)
    return row


class CredentialDashboardVisibilityTests(unittest.TestCase):
    def test_projection_maps_expiring_to_warning(self):
        service = build_service([])

        result = service._credential_health_projection(
            health_row(),
            metadata(),
            now="2026-09-16T00:00:00+00:00",
        )

        self.assertEqual(result["health_state"], "EXPIRING")
        self.assertEqual(result["alert_state"], "WARNING")
        self.assertEqual(result["severity"], "WARNING")
        self.assertEqual(
            result["action_required"],
            "ROTATION_RECOMMENDED",
        )
        self.assertEqual(
            result["safe_reason_code"],
            "CREDENTIAL_EXPIRING",
        )

    def test_projection_maps_expired_to_critical(self):
        service = build_service([])

        result = service._credential_health_projection(
            health_row(
                expires_at="2026-09-15T00:00:00+00:00",
            ),
            metadata(
                health_state="EXPIRED",
                warning_required=False,
            ),
            now="2026-09-16T00:00:00+00:00",
        )

        self.assertEqual(result["health_state"], "EXPIRED")
        self.assertEqual(result["alert_state"], "CRITICAL")
        self.assertEqual(
            result["action_required"],
            "ROTATION_REQUIRED",
        )
        self.assertEqual(
            result["safe_reason_code"],
            "CREDENTIAL_EXPIRED",
        )

    def test_missing_explicit_lifecycle_fails_safe_to_unknown(self):
        service = build_service([])

        result = service._credential_health_projection(
            health_row(),
            {},
            now="2026-09-16T00:00:00+00:00",
        )

        self.assertEqual(result["health_state"], "UNKNOWN")
        self.assertEqual(result["alert_state"], "WARNING")
        self.assertEqual(
            result["action_required"],
            "INVESTIGATION_REQUIRED",
        )

    def test_projection_preserves_legacy_fields(self):
        service = build_service([])

        result = service._credential_health_projection(
            health_row(),
            metadata(),
            now="2026-09-16T00:00:00+00:00",
        )

        self.assertEqual(result["status"], "HEALTHY")
        self.assertEqual(result["channel"], "FACEBOOK")
        self.assertEqual(result["evidence_hash"], "a" * 64)
        self.assertIn("safe_metadata", result)

    def test_projection_scrubs_known_secret_keys_from_metadata(self):
        service = build_service([])

        unsafe = metadata()
        unsafe.update({
            "secret": "VERY_SECRET",
            "access_token": "VERY_SECRET",
            "refresh_token": "VERY_SECRET",
            "authorization": "Bearer VERY_SECRET",
            "client_secret": "VERY_SECRET",
            "raw_response": "VERY_SECRET",
        })

        result = service._credential_health_projection(
            health_row(),
            unsafe,
            now="2026-09-16T00:00:00+00:00",
        )

        text = str(result)

        self.assertNotIn("VERY_SECRET", text)
        for key in (
            "secret",
            "access_token",
            "refresh_token",
            "authorization",
            "client_secret",
            "raw_response",
        ):
            self.assertNotIn(
                key,
                result["safe_metadata"],
            )

    def test_build_dashboard_exposes_d22_credential_visibility(self):
        service = build_service([
            health_row()
        ])

        dashboard = service.build_dashboard()
        row = dashboard["credential_health"][0]

        self.assertEqual(row["health_state"], "EXPIRING")
        self.assertEqual(row["alert_state"], "WARNING")
        self.assertEqual(row["severity"], "WARNING")
        self.assertEqual(
            row["action_required"],
            "ROTATION_RECOMMENDED",
        )
        self.assertEqual(
            row["safe_reason_code"],
            "CREDENTIAL_EXPIRING",
        )
        self.assertIn("freshness", row)
        self.assertIn("remaining_seconds", row)
        self.assertIn("rotation_status", row)

    def test_dashboard_projection_contains_only_safe_d22_fields(self):
        service = build_service([
            health_row(
                safe_metadata_json=json.dumps(
                    metadata(
                        secret="VERY_SECRET",
                        access_token="VERY_SECRET",
                    )
                )
            )
        ])

        dashboard = service.build_dashboard()
        row = dashboard["credential_health"][0]

        self.assertNotIn(
            "VERY_SECRET",
            str(row),
        )

        expected_d22 = {
            "health_state",
            "freshness",
            "alert_state",
            "severity",
            "action_required",
            "safe_reason_code",
            "warning_required",
            "remaining_seconds",
            "rotation_status",
        }

        self.assertTrue(
            expected_d22.issubset(set(row))
        )


if __name__ == "__main__":
    unittest.main()
