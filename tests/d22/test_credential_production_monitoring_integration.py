
from __future__ import annotations

import json
import unittest
from datetime import datetime, timedelta, timezone

import connectors.production_monitoring as monitoring


class FakeCursor:
    def __init__(self, rows):
        self.rows = rows

    def fetchall(self):
        return list(self.rows)


class FakeConnection:
    def __init__(self, rows):
        self.rows = rows

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def execute(self, sql):
        if "marketing_credential_health" not in str(sql):
            raise AssertionError(f"unexpected SQL: {sql}")
        return FakeCursor(self.rows)


class FakeStore:
    def __init__(self, rows):
        self.rows = rows

    def _connect(self):
        return FakeConnection(self.rows)

    def list_connector_failure_events(self, limit=1000):
        return []

    def list_orchestrator_runs(self, limit=100):
        return []


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def expiry_iso(days):
    return (
        datetime.now(timezone.utc)
        + timedelta(days=days)
    ).isoformat()


def make_row(
    *,
    health_state,
    expires_at,
    warning_required=False,
    rotation_status="ACTIVE",
    metadata_extra=None,
):
    metadata = {
        "health_state": health_state,
        "warning_required": warning_required,
        "rotation_status": rotation_status,
    }
    if metadata_extra:
        metadata.update(metadata_extra)

    return {
        "credential_ref": "credential-ref://facebook/page-publisher-primary",
        "channel": "FACEBOOK",
        "status": "HEALTHY",
        "checked_at": now_iso(),
        "expires_at": expires_at,
        "safe_metadata_json": json.dumps(metadata),
        "evidence_hash": "a" * 64,
    }


class CredentialProductionMonitoringIntegrationTests(unittest.TestCase):
    def test_expiring_projects_warning(self):
        alerts = monitoring._build_credential_monitoring_alerts(
            FakeStore([
                make_row(
                    health_state="EXPIRING",
                    expires_at=expiry_iso(3),
                    warning_required=True,
                )
            ])
        )
        self.assertEqual(len(alerts), 1)
        alert = alerts[0]
        self.assertEqual(alert["source"], "CREDENTIAL_HEALTH")
        self.assertEqual(alert["severity"], "WARNING")
        self.assertEqual(alert["code"], "CREDENTIAL_EXPIRING")
        self.assertEqual(alert["action_required"], "ROTATION_RECOMMENDED")
        self.assertEqual(alert["rotation_workflow_state"], "ROTATION_RECOMMENDED")
        self.assertTrue(alert["rotation_allowed"])

    def test_expired_projects_critical(self):
        alerts = monitoring._build_credential_monitoring_alerts(
            FakeStore([
                make_row(
                    health_state="EXPIRED",
                    expires_at=expiry_iso(-1),
                )
            ])
        )
        self.assertEqual(len(alerts), 1)
        alert = alerts[0]
        self.assertEqual(alert["severity"], "CRITICAL")
        self.assertEqual(alert["code"], "CREDENTIAL_EXPIRED")
        self.assertEqual(alert["action_required"], "ROTATION_REQUIRED")
        self.assertEqual(alert["rotation_workflow_state"], "ROTATION_REQUIRED")
        self.assertTrue(alert["rotation_allowed"])

    def test_valid_fresh_credential_creates_no_alert(self):
        alerts = monitoring._build_credential_monitoring_alerts(
            FakeStore([
                make_row(
                    health_state="VALID",
                    expires_at=expiry_iso(30),
                )
            ])
        )
        self.assertEqual(alerts, [])

    def test_unknown_projects_warning_and_blocks_rotation(self):
        alerts = monitoring._build_credential_monitoring_alerts(
            FakeStore([
                make_row(
                    health_state="UNKNOWN",
                    expires_at="",
                )
            ])
        )
        self.assertEqual(len(alerts), 1)
        alert = alerts[0]
        self.assertEqual(alert["severity"], "WARNING")
        self.assertEqual(alert["code"], "CREDENTIAL_HEALTH_UNKNOWN")
        self.assertEqual(alert["action_required"], "INVESTIGATION_REQUIRED")
        self.assertFalse(alert["rotation_allowed"])

    def test_monitoring_alert_is_secret_safe(self):
        alerts = monitoring._build_credential_monitoring_alerts(
            FakeStore([
                make_row(
                    health_state="EXPIRING",
                    expires_at=expiry_iso(3),
                    warning_required=True,
                    metadata_extra={
                        "secret": "VERY_SECRET",
                        "access_token": "VERY_SECRET",
                        "authorization": "Bearer VERY_SECRET",
                    },
                )
            ])
        )
        self.assertEqual(len(alerts), 1)
        self.assertNotIn("VERY_SECRET", str(alerts[0]))
        self.assertNotIn("secret", alerts[0])
        self.assertNotIn("access_token", alerts[0])
        self.assertNotIn("authorization", alerts[0])

    def test_build_monitoring_merges_credential_alerts_before_status(self):
        original_store = monitoring.memory_store
        original_sources = list(monitoring.PRODUCTION_SOURCE_IDS)

        try:
            monitoring.memory_store = FakeStore([
                make_row(
                    health_state="EXPIRED",
                    expires_at=expiry_iso(-1),
                )
            ])
            monitoring.PRODUCTION_SOURCE_IDS = []

            result = monitoring.build_production_connector_monitoring()

            self.assertEqual(result["status"], "CRITICAL")
            self.assertEqual(len(result["credential_alerts"]), 1)
            self.assertTrue(
                any(
                    item.get("code") == "CREDENTIAL_EXPIRED"
                    for item in result["alerts"]
                )
            )
        finally:
            monitoring.memory_store = original_store
            monitoring.PRODUCTION_SOURCE_IDS = original_sources

    def test_contract_has_exact_safe_alert_fields(self):
        alerts = monitoring._build_credential_monitoring_alerts(
            FakeStore([
                make_row(
                    health_state="EXPIRING",
                    expires_at=expiry_iso(3),
                    warning_required=True,
                )
            ])
        )

        self.assertEqual(
            set(alerts[0]),
            {
                "source",
                "provider",
                "credential_ref",
                "severity",
                "code",
                "alert_state",
                "health_state",
                "freshness",
                "action_required",
                "safe_reason_code",
                "rotation_workflow_state",
                "rotation_allowed",
                "rotation_priority",
                "checked_at",
                "expires_at",
            },
        )


if __name__ == "__main__":
    unittest.main()
