import tempfile
from pathlib import Path

from phase21_human_authorization import build_human_authorization, validate_human_authorization
from phase21_channel_allowlist import build_allowlist_entry, is_delivery_allowed
from phase21_provider_capability import build_provider_capability, evaluate_provider_capability
from phase21_canary_policy import build_canary_policy, evaluate_canary_request
from phase21_secret_boundary import scan_for_secret_exposure
from phase21_budget_rate import build_budget_rate_policy, evaluate_budget_rate_policy
from phase21_kill_switch import KillSwitchStore
from phase21_live_readiness import evaluate_live_readiness
from phase21_idempotency import IdempotencyRegistry, canonical_delivery_identity
from phase21_live_receipt import LiveReceiptStore
from phase21_audit_evidence import AuditEvidenceStore

PHASE21_CANARY_SIMULATION_VERSION = "PHASE21_CANARY_SIMULATION/v1"

def _blocked(reason, stage, details=None):
    return {
        "status": "BLOCKED",
        "reason": reason,
        "stage": stage,
        "details": details,
        "mode": "CANARY",
        "simulated": True,
        "network_used": False,
        "external_delivery": "NO_EXTERNAL_DELIVERY",
        "execution_authority": "NONE",
    }

def run_canary_simulation(input_bundle: dict) -> dict:
    data = dict(input_bundle or {})
    if data.get("mode") != "CANARY":
        return _blocked("CANARY_MODE_REQUIRED", "mode")

    auth = build_human_authorization(**dict(data.get("authorization") or {}))
    auth_state = validate_human_authorization(auth, data["now_iso"])
    if not auth_state.get("authorized"):
        state = auth_state.get("state", "UNKNOWN")
        reason = "AUTHORIZATION_EXPIRED" if state == "EXPIRED" else "AUTHORIZATION_INVALID"
        return _blocked(reason, "human_authorization", auth_state)

    allow_entry = build_allowlist_entry(**dict(data.get("allowlist") or {}))
    allow = is_delivery_allowed(
        allow_entry,
        requested_mode="CANARY",
        channel=data["channel"],
        provider=data["provider"],
        now_iso=data["now_iso"],
        content_class=data["content_class"],
        scope_id=data["scope_id"],
    )
    if not allow.get("allowed"):
        return _blocked(allow.get("reason", "ALLOWLIST_BLOCKED"), "allowlist", allow)

    provider_record = build_provider_capability(**dict(data.get("provider_capability") or {}))
    provider = evaluate_provider_capability(provider_record, "CANARY")
    if not provider.get("ready"):
        return _blocked(provider.get("reason", "PROVIDER_NOT_READY"), "provider_capability", provider)

    canary_policy = build_canary_policy(**dict(data.get("canary_policy") or {}))
    canary = evaluate_canary_request(
        canary_policy,
        attempt_count=data["attempt_count"],
        attempts_in_window=data["attempts_in_window"],
        requested_cost=data["requested_cost"],
        now_iso=data["now_iso"],
        requested_channel=data["channel"],
        requested_scope=data["scope_id"],
    )
    if not canary.get("allowed"):
        return _blocked(canary.get("reason", "CANARY_POLICY_BLOCKED"), "canary_policy", canary)

    secret = scan_for_secret_exposure(data.get("payload"))
    if not secret.get("safe"):
        return _blocked("SECRET_EXPOSURE", "secret_boundary", secret)

    budget_policy = build_budget_rate_policy(**dict(data.get("budget_rate_policy") or {}))
    budget = evaluate_budget_rate_policy(
        budget_policy,
        requested_cost=data["requested_cost"],
        attempts_in_window=data["attempts_in_window"],
    )
    if not budget.get("allowed"):
        return _blocked(budget.get("reason", "BUDGET_RATE_BLOCKED"), "budget_rate", budget)

    with tempfile.TemporaryDirectory() as td:
        kill_store = KillSwitchStore(Path(td) / "phase21_task18_kill_switch.json")
        if data.get("kill_switch_state") == "KILLED":
            kill_store.activate_kill_switch(
                reason="task18 simulated kill",
                authorized_by="CEO",
                evidence_refs=["EV-KILL-18"],
            )
        kill = kill_store.evaluate_delivery_attempt(mode="CANARY")
    if not kill.get("allowed"):
        return _blocked(kill.get("reason", "KILL_SWITCH_ACTIVE"), "kill_switch", kill)

    request_identity = {
        "mode": "CANARY",
        "channel": data["channel"],
        "provider": data["provider"],
        "campaign_id": data["campaign_id"],
        "scope_id": data["scope_id"],
        "authorization_id": auth["authorization_id"],
        "content_identity": data["content_identity"],
    }
    fingerprint = canonical_delivery_identity(request_identity)
    registry = data.get("idempotency_registry") or IdempotencyRegistry()
    idem = registry.register_delivery_attempt(
        idempotency_key=data["idempotency_key"],
        request_fingerprint=fingerprint,
    )
    if not idem.get("accepted"):
        return _blocked("IDEMPOTENCY_CONFLICT", "idempotency", idem)

    readiness = evaluate_live_readiness({
        "mode": "CANARY",
        "human_authorization": auth_state,
        "channel_allowlist": allow,
        "provider_capability": provider,
        "canary_policy": canary,
        "kill_switch": {"state": "DISABLED", "active": False},
        "rollback": {"state": "READY"},
        "idempotency": idem,
        "lineage_valid": bool(data.get("lineage_refs")),
        "audit_chain_valid": True,
        "data_safe": secret.get("safe") is True and budget.get("allowed") is True,
    })
    if readiness.get("state") != "READY":
        return _blocked(readiness.get("reason", "READINESS_BLOCKED"), "readiness", readiness)

    receipt = LiveReceiptStore().create_live_receipt(
        campaign_id=data["campaign_id"],
        scope_id=data["scope_id"],
        mode="CANARY",
        channel=data["channel"],
        provider=data["provider"],
        authorization_id=auth["authorization_id"],
        idempotency_key=data["idempotency_key"],
        requested_at=data["requested_at"],
        completed_at=data["completed_at"],
        external_delivery="NO_EXTERNAL_DELIVERY",
        provider_reference=None,
        safety_policy_version=PHASE21_CANARY_SIMULATION_VERSION,
        lineage_refs=list(data.get("lineage_refs") or []),
        evidence_refs=list(data.get("evidence_refs") or []),
    )

    audit = AuditEvidenceStore().append_audit_evidence({
        "event_id": "AUD-" + receipt["receipt_id"],
        "timestamp": data["completed_at"],
        "event_type": "CANARY_SIMULATION_COMPLETED",
        "payload": {
            "receipt_id": receipt["receipt_id"],
            "mode": "CANARY",
            "external_delivery": "NO_EXTERNAL_DELIVERY",
        },
        "evidence_refs": list(data.get("evidence_refs") or []),
    })

    return {
        "status": "COMPLETED",
        "mode": "CANARY",
        "simulated": True,
        "network_used": False,
        "external_delivery": "NO_EXTERNAL_DELIVERY",
        "execution_authority": "NONE",
        "authorization": auth_state,
        "allowlist": allow,
        "provider_capability": provider,
        "canary_policy": canary,
        "secret_boundary": secret,
        "budget_rate": budget,
        "kill_switch": kill,
        "readiness": readiness,
        "idempotency": idem,
        "receipt": receipt,
        "audit": audit,
        "version": PHASE21_CANARY_SIMULATION_VERSION,
    }
