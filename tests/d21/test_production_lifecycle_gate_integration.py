
from __future__ import annotations

import unittest

from publishing_execution_service import (
    EXECUTION_MODE_LIVE,
    EXECUTION_MODE_NO_NETWORK,
    PublishingExecutionService,
)


FACEBOOK_REF = (
    "credential-ref://facebook/page-publisher-primary"
)


class FakeStore:
    pass


class FakeAdapter:
    adapter_id = "FACEBOOK_REAL"
    channel = "FACEBOOK"

    def __init__(self, execution_mode):
        self.execution_mode = execution_mode
        self.live_calls = 0
        self.no_network_calls = 0

    def capabilities(self):
        return {
            "network": (
                self.execution_mode == EXECUTION_MODE_LIVE
            ),
        }

    def execute_live(
        self,
        request,
        *,
        credential_ref="",
        credential_metadata=None,
    ):
        self.live_calls += 1

        return {
            "request_id": request["request_id"],
            "adapter_id": self.adapter_id,
            "channel": request["channel"],
            "status": "SUCCESS",
            "execution_mode": EXECUTION_MODE_LIVE,
            "idempotency_key": request["idempotency_key"],
            "provider_reference": "facebook://test-post",
            "message": "FACEBOOK_PAGE_POST_CONFIRMED",
            "error_code": "",
            "retryable": False,
            "executed_at": "2026-09-16T00:00:00+00:00",
            "network_used": True,
        }

    def execute(self, request):
        self.no_network_calls += 1

        return {
            "request_id": request["request_id"],
            "adapter_id": self.adapter_id,
            "channel": request["channel"],
            "status": "SUCCESS",
            "execution_mode": EXECUTION_MODE_NO_NETWORK,
            "idempotency_key": request["idempotency_key"],
            "provider_reference": "",
            "message": "NO_NETWORK",
            "error_code": "",
            "retryable": False,
            "executed_at": "2026-09-16T00:00:00+00:00",
            "network_used": False,
        }


class FakeRegistry:
    def __init__(self, adapter):
        self.adapter = adapter

    def resolve(self, channel, execution_mode):
        self.adapter.execution_mode = execution_mode
        return self.adapter


def evidence(
    *,
    expires_at="2099-12-31T23:59:59+00:00",
    checked_at="2026-09-16T00:00:00+00:00",
    provider_identity_verified=True,
    target_binding_verified=True,
    secret_resolved=True,
    scope_status="VALID",
    rotation_status="ACTIVE",
):
    return {
        "healthy": True,
        "channel": "FACEBOOK",
        "credential_ref": FACEBOOK_REF,
        "secret_resolved": secret_resolved,
        "credential_type": "PAGE_ACCESS_TOKEN_REF",
        "scopes": ["pages_manage_posts"],
        "scope_status": scope_status,
        "expires_at": expires_at,
        "expiry_source": "OPERATOR_VERIFIED",
        "rotation_status": rotation_status,
        "provider_identity_verified": provider_identity_verified,
        "target_binding_verified": target_binding_verified,
        "checked_at": checked_at,
        "network_used": False,
        "safe_error_code": "",
    }


def build_service(execution_mode, health_evidence):
    adapter = FakeAdapter(execution_mode)
    service = object.__new__(PublishingExecutionService)
    service.store = FakeStore()
    service.registry = FakeRegistry(adapter)

    def build_request(
        job_id,
        metadata=None,
        credential_ref="",
        credential_metadata=None,
        execution_mode=EXECUTION_MODE_NO_NETWORK,
    ):
        return {
            "request_id": "req-d21-r5-r3",
            "channel": "FACEBOOK",
            "execution_mode": execution_mode,
            "idempotency_key": "a" * 64,
        }

    service.build_request = build_request

    calls = {"health": 0}

    def check_live_credential_health(
        channel,
        *,
        credential_ref,
        credential_metadata,
    ):
        calls["health"] += 1
        return dict(health_evidence)

    service.check_live_credential_health = (
        check_live_credential_health
    )

    return service, adapter, calls


class ProductionLifecycleGateIntegrationTests(unittest.TestCase):
    def execute_live(self, health_evidence):
        service, adapter, calls = build_service(
            EXECUTION_MODE_LIVE,
            health_evidence,
        )

        result = service.execute(
            "job-1",
            credential_ref=FACEBOOK_REF,
            credential_metadata={
                "credential_type": "PAGE_ACCESS_TOKEN_REF",
            },
            execution_mode=EXECUTION_MODE_LIVE,
        )

        return result, adapter, calls

    def test_valid_allows_existing_live_execution_once(self):
        result, adapter, calls = self.execute_live(
            evidence()
        )

        self.assertEqual(adapter.live_calls, 1)
        self.assertEqual(calls["health"], 1)
        self.assertEqual(
            result["credential_lifecycle"]["health_state"],
            "VALID",
        )
        self.assertFalse(
            result["credential_lifecycle"]["warning_required"]
        )

    def test_expiring_allows_live_execution_with_warning(self):
        result, adapter, calls = self.execute_live(
            evidence(
                expires_at="2026-09-20T00:00:00+00:00",
            )
        )

        self.assertEqual(adapter.live_calls, 1)
        self.assertEqual(calls["health"], 1)
        self.assertEqual(
            result["credential_lifecycle"]["health_state"],
            "EXPIRING",
        )
        self.assertTrue(
            result["credential_lifecycle"]["warning_required"]
        )
        self.assertTrue(
            result["credential_lifecycle"]["live_allowed"]
        )

    def test_expired_blocks_before_execute_live(self):
        service, adapter, calls = build_service(
            EXECUTION_MODE_LIVE,
            evidence(
                expires_at="2026-09-15T00:00:00+00:00",
            ),
        )

        with self.assertRaisesRegex(
            ValueError,
            "CREDENTIAL_EXPIRED",
        ):
            service.execute(
                "job-1",
                credential_ref=FACEBOOK_REF,
                credential_metadata={},
                execution_mode=EXECUTION_MODE_LIVE,
            )

        self.assertEqual(adapter.live_calls, 0)
        self.assertEqual(calls["health"], 1)

    def test_unknown_blocks_before_execute_live(self):
        service, adapter, calls = build_service(
            EXECUTION_MODE_LIVE,
            evidence(
                expires_at="",
            ),
        )

        with self.assertRaisesRegex(
            ValueError,
            "CREDENTIAL_HEALTH_UNKNOWN",
        ):
            service.execute(
                "job-1",
                credential_ref=FACEBOOK_REF,
                credential_metadata={},
                execution_mode=EXECUTION_MODE_LIVE,
            )

        self.assertEqual(adapter.live_calls, 0)
        self.assertEqual(calls["health"], 1)

    def test_missing_binding_evidence_blocks_unknown(self):
        service, adapter, calls = build_service(
            EXECUTION_MODE_LIVE,
            evidence(
                target_binding_verified=False,
            ),
        )

        with self.assertRaisesRegex(
            ValueError,
            "CREDENTIAL_HEALTH_UNKNOWN",
        ):
            service.execute(
                "job-1",
                credential_ref=FACEBOOK_REF,
                credential_metadata={},
                execution_mode=EXECUTION_MODE_LIVE,
            )

        self.assertEqual(adapter.live_calls, 0)
        self.assertEqual(calls["health"], 1)

    def test_no_network_path_does_not_run_lifecycle_gate(self):
        service, adapter, calls = build_service(
            EXECUTION_MODE_NO_NETWORK,
            evidence(
                expires_at="",
            ),
        )

        result = service.execute(
            "job-1",
            credential_ref=FACEBOOK_REF,
            credential_metadata={},
            execution_mode=EXECUTION_MODE_NO_NETWORK,
        )

        self.assertEqual(calls["health"], 0)
        self.assertEqual(adapter.live_calls, 0)
        self.assertEqual(adapter.no_network_calls, 1)
        self.assertNotIn(
            "credential_lifecycle",
            result,
        )

    def test_lifecycle_result_is_secret_safe(self):
        result, adapter, calls = self.execute_live(
            evidence()
        )

        text = str(
            result["credential_lifecycle"]
        ).lower()

        self.assertNotIn("access_token", text)
        self.assertNotIn("authorization", text)
        self.assertNotIn("very_secret", text)


if __name__ == "__main__":
    unittest.main()
