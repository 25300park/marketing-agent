from phase22_controlled_orchestrator import ControlledDeliveryOrchestrator
from phase22_preflight_reservation import InMemoryDeliveryReservationStore


class FakeCredentialBoundary:
    def __init__(self, secret="secret-value", allowed=True):
        self.secret = secret
        self.allowed = allowed
        self.resolve_calls = 0

    def validate_scope(self, credential_ref, delivery):
        if not self.allowed:
            return {"allowed": False, "reason": "CREDENTIAL_SCOPE_MISMATCH"}
        return {"allowed": True, "reason": "CREDENTIAL_SCOPE_ALLOWED"}

    def resolve(self, credential_ref):
        self.resolve_calls += 1
        return self.secret


class FakeAdapter:
    def __init__(self, result=None):
        self.result = result or {
            "status": "SUCCEEDED",
            "provider": "META",
            "channel": "FACEBOOK",
            "provider_reference": "post-001",
            "external_delivery": "CONFIRMED",
            "execution_authority": "NONE",
        }
        self.prepare_calls = 0
        self.execute_calls = 0

    def prepare_delivery(self, delivery):
        self.prepare_calls += 1
        return {
            "provider": delivery["provider"],
            "channel": delivery["channel"],
            "asset_id": delivery["asset_id"],
            "credential_ref": delivery["credential_ref"],
            "method": "POST",
            "url": "https://provider.example.invalid/post",
            "json_body": {"message": "test"},
            "execution_authority": "NONE",
        }

    def execute_delivery(self, prepared, secret):
        self.execute_calls += 1
        assert secret == "secret-value"
        return dict(self.result)


def _window():
    return {
        "window_id": "window-001",
        "campaign_id": "campaign-001",
        "status": "ACTIVE",
        "max_publish_count": 2,
        "used_publish_count": 0,
        "budget_ceiling": 100.0,
        "used_budget": 0.0,
    }


def _delivery():
    return {
        "delivery_intent_id": "delivery-001",
        "campaign_id": "campaign-001",
        "content_id": "content-001",
        "channel": "FACEBOOK",
        "provider": "META",
        "asset_id": "page-001",
        "authorization_id": "auth-001",
        "credential_ref": "credref:meta-page-001",
        "idempotency_key": "idem-001",
        "content_fingerprint": "content-fp-001",
        "policy_fingerprint": "policy-fp-001",
        "requested_at": "2026-08-30T00:00:00+09:00",
        "estimated_cost": 1.0,
        "mode": "CANARY",
        "execution_authority": "NONE",
    }


def test_orchestrator_executes_only_after_preflight_and_reservation():
    adapter = FakeAdapter()
    credential_boundary = FakeCredentialBoundary()
    store = InMemoryDeliveryReservationStore()
    orchestrator = ControlledDeliveryOrchestrator(
        adapters={("META", "FACEBOOK"): adapter},
        credential_boundary=credential_boundary,
        reservation_store=store,
    )
    result = orchestrator.execute(window=_window(), delivery=_delivery(), existing_idempotency=None)
    assert result["status"] == "SUCCEEDED"
    assert result["provider_reference"] == "post-001"
    assert result["execution_authority"] == "NONE"
    assert adapter.prepare_calls == 1
    assert adapter.execute_calls == 1
    assert credential_boundary.resolve_calls == 1
    assert store.reservation_count == 1


def test_orchestrator_blocks_idempotent_success_without_provider_call():
    adapter = FakeAdapter()
    credential_boundary = FakeCredentialBoundary()
    store = InMemoryDeliveryReservationStore()
    orchestrator = ControlledDeliveryOrchestrator(
        adapters={("META", "FACEBOOK"): adapter},
        credential_boundary=credential_boundary,
        reservation_store=store,
    )
    existing = {
        "idempotency_key": "idem-001",
        "content_fingerprint": "content-fp-001",
        "status": "SUCCEEDED",
        "provider_reference": "existing-post-001",
    }
    result = orchestrator.execute(window=_window(), delivery=_delivery(), existing_idempotency=existing)
    assert result["status"] == "SUCCEEDED"
    assert result["reason"] == "IDEMPOTENT_SUCCESS_REUSED"
    assert result["provider_reference"] == "existing-post-001"
    assert adapter.prepare_calls == 0
    assert adapter.execute_calls == 0
    assert credential_boundary.resolve_calls == 0
    assert store.reservation_count == 0


def test_orchestrator_blocks_preflight_failure_before_secret_resolution():
    adapter = FakeAdapter()
    credential_boundary = FakeCredentialBoundary()
    store = InMemoryDeliveryReservationStore()
    window = _window()
    window["used_publish_count"] = window["max_publish_count"]
    orchestrator = ControlledDeliveryOrchestrator(
        adapters={("META", "FACEBOOK"): adapter},
        credential_boundary=credential_boundary,
        reservation_store=store,
    )
    result = orchestrator.execute(window=window, delivery=_delivery(), existing_idempotency=None)
    assert result["status"] == "PREFLIGHT_BLOCKED"
    assert result["reason"] == "WINDOW_COUNT_EXHAUSTED"
    assert adapter.prepare_calls == 0
    assert adapter.execute_calls == 0
    assert credential_boundary.resolve_calls == 0


def test_orchestrator_blocks_unknown_provider_channel_fail_closed():
    adapter = FakeAdapter()
    credential_boundary = FakeCredentialBoundary()
    store = InMemoryDeliveryReservationStore()
    orchestrator = ControlledDeliveryOrchestrator(
        adapters={("META", "FACEBOOK"): adapter},
        credential_boundary=credential_boundary,
        reservation_store=store,
    )
    delivery = _delivery()
    delivery["channel"] = "UNKNOWN"
    result = orchestrator.execute(window=_window(), delivery=delivery, existing_idempotency=None)
    assert result["status"] == "PREFLIGHT_BLOCKED"
    assert result["reason"] == "PROVIDER_CHANNEL_NOT_REGISTERED"
    assert adapter.execute_calls == 0
    assert credential_boundary.resolve_calls == 0


def test_orchestrator_blocks_credential_scope_before_secret_resolution():
    adapter = FakeAdapter()
    credential_boundary = FakeCredentialBoundary(allowed=False)
    store = InMemoryDeliveryReservationStore()
    orchestrator = ControlledDeliveryOrchestrator(
        adapters={("META", "FACEBOOK"): adapter},
        credential_boundary=credential_boundary,
        reservation_store=store,
    )
    result = orchestrator.execute(window=_window(), delivery=_delivery(), existing_idempotency=None)
    assert result["status"] == "PREFLIGHT_BLOCKED"
    assert result["reason"] == "CREDENTIAL_SCOPE_MISMATCH"
    assert adapter.execute_calls == 0
    assert credential_boundary.resolve_calls == 0


def test_orchestrator_preserves_unknown_external_outcome_for_reconciliation():
    adapter = FakeAdapter({
        "status": "UNKNOWN_EXTERNAL_OUTCOME",
        "provider": "META",
        "channel": "FACEBOOK",
        "error_code": "TRANSIENT_NETWORK",
        "retryable": True,
        "execution_authority": "NONE",
    })
    credential_boundary = FakeCredentialBoundary()
    store = InMemoryDeliveryReservationStore()
    orchestrator = ControlledDeliveryOrchestrator(
        adapters={("META", "FACEBOOK"): adapter},
        credential_boundary=credential_boundary,
        reservation_store=store,
    )
    result = orchestrator.execute(window=_window(), delivery=_delivery(), existing_idempotency=None)
    assert result["status"] == "UNKNOWN_EXTERNAL_OUTCOME"
    assert result["requires_reconciliation"] is True
    assert result["blind_repost_allowed"] is False
    assert result["execution_authority"] == "NONE"


if __name__ == "__main__":
    test_orchestrator_executes_only_after_preflight_and_reservation()
    test_orchestrator_blocks_idempotent_success_without_provider_call()
    test_orchestrator_blocks_preflight_failure_before_secret_resolution()
    test_orchestrator_blocks_unknown_provider_channel_fail_closed()
    test_orchestrator_blocks_credential_scope_before_secret_resolution()
    test_orchestrator_preserves_unknown_external_outcome_for_reconciliation()
    print("PHASE22_TASK9 = PASS")
