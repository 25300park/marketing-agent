from src.foundations.phase22_final_gate_contracts import (
    PHASE22_FINAL_GATE_VERSION,
    REQUIRED_PHASE22_DOMAINS,
    build_phase22_final_gate_evidence,
)
from src.stores.phase22_final_gate_store import AppendOnlyPhase22FinalGateStore
from phase22_final_gate_service import evaluate_phase22_final_gate


def _all_true_domains():
    return {name: True for name in REQUIRED_PHASE22_DOMAINS}


def test_final_gate_contract_version_and_required_domains():
    assert PHASE22_FINAL_GATE_VERSION == "PHASE22_FINAL_GATE/v1"
    required = set(REQUIRED_PHASE22_DOMAINS)
    assert "FACEBOOK_REAL_CANARY" in required
    assert "INSTAGRAM_REAL_CANARY" in required
    assert "WORDPRESS_REAL_CANARY" in required
    assert "ZERO_AI_AUTHORITY" in required
    assert "NO_AUTO_LIVE" in required


def test_all_true_domains_pass():
    result = evaluate_phase22_final_gate(_all_true_domains())
    assert result["phase22_pass"] is True
    assert result["completion_ready"] is True
    assert result["ai_execution_authority"] == "NONE"
    assert result["automatic_live_enablement"] is False
    assert result["automatic_window_extension"] is False
    assert result["real_external_delivery_capability"] == "CANARY_ONLY"


def test_missing_domain_fails_closed():
    domains = _all_true_domains()
    domains.pop("FACEBOOK_REAL_CANARY")

    result = evaluate_phase22_final_gate(domains)

    assert result["phase22_pass"] is False
    assert result["completion_ready"] is False
    assert "FACEBOOK_REAL_CANARY" in result["missing_domains"]


def test_false_domain_fails_closed():
    domains = _all_true_domains()
    domains["WORDPRESS_REAL_CANARY"] = False

    result = evaluate_phase22_final_gate(domains)

    assert result["phase22_pass"] is False
    assert result["completion_ready"] is False
    assert "WORDPRESS_REAL_CANARY" in result["failed_domains"]


def test_evidence_fingerprint_is_deterministic_and_safety_locked():
    domains = _all_true_domains()

    first = build_phase22_final_gate_evidence(domains)
    second = build_phase22_final_gate_evidence(domains)

    assert first["fingerprint"] == second["fingerprint"]
    assert first["completion_ready"] is True
    assert first["human_authorization_required"] is True
    assert first["ai_execution_authority"] == "NONE"
    assert first["automatic_live_enablement"] is False
    assert first["automatic_window_extension"] is False
    assert first["real_external_delivery_capability"] == "CANARY_ONLY"
    assert first["credential_leak_detected"] is False


def test_no_evidence_persisted_on_failure():
    store = AppendOnlyPhase22FinalGateStore()
    domains = _all_true_domains()
    domains["META_FACEBOOK_ADAPTER"] = False

    result = evaluate_phase22_final_gate(domains, store=store)

    assert result["phase22_pass"] is False
    assert store.count() == 0


def test_success_evidence_persists_once_and_duplicate_is_idempotent():
    store = AppendOnlyPhase22FinalGateStore()
    domains = _all_true_domains()

    first = evaluate_phase22_final_gate(domains, store=store)
    second = evaluate_phase22_final_gate(domains, store=store)

    assert first["phase22_pass"] is True
    assert second["phase22_pass"] is True
    assert store.count() == 1
    assert second["evidence_persisted"] is False
    assert second["evidence_persistence_reason"] == "FINAL_GATE_EVIDENCE_ALREADY_EXISTS"


def test_conflicting_duplicate_evidence_fails_closed():
    store = AppendOnlyPhase22FinalGateStore()
    domains = _all_true_domains()

    first = evaluate_phase22_final_gate(domains, store=store)
    assert first["phase22_pass"] is True
    assert store.count() == 1

    stored = store.list_evidence()[0]
    conflicting = dict(stored)
    conflicting["fingerprint"] = "conflicting-fingerprint"

    append = store.append(conflicting)
    assert append["persisted"] is False
    assert append["reason"] == "IMMUTABLE_FINAL_GATE_EVIDENCE_CONFLICT"
    assert store.count() == 1


def test_final_gate_never_creates_live_or_ai_authority():
    domains = _all_true_domains()
    result = evaluate_phase22_final_gate(domains)

    assert result["human_authorization_required"] is True
    assert result["ai_execution_authority"] == "NONE"
    assert result["automatic_live_enablement"] is False
    assert result["automatic_window_extension"] is False
    assert result["real_external_delivery_capability"] == "CANARY_ONLY"


if __name__ == "__main__":
    test_final_gate_contract_version_and_required_domains()
    test_all_true_domains_pass()
    test_missing_domain_fails_closed()
    test_false_domain_fails_closed()
    test_evidence_fingerprint_is_deterministic_and_safety_locked()
    test_no_evidence_persisted_on_failure()
    test_success_evidence_persists_once_and_duplicate_is_idempotent()
    test_conflicting_duplicate_evidence_fails_closed()
    test_final_gate_never_creates_live_or_ai_authority()
    print("PHASE22_TASK15 = PASS")
