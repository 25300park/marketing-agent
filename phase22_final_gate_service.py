from src.foundations.phase22_final_gate_contracts import (
    REQUIRED_PHASE22_DOMAINS,
    build_phase22_final_gate_evidence,
)


def evaluate_phase22_final_gate(domains, store=None):
    domains = dict(domains or {})
    missing = [name for name in REQUIRED_PHASE22_DOMAINS if name not in domains]
    failed = [name for name in REQUIRED_PHASE22_DOMAINS if domains.get(name) is not True]
    phase22_pass = not missing and not failed

    result = {
        "phase22_pass": phase22_pass,
        "completion_ready": phase22_pass,
        "missing_domains": missing,
        "failed_domains": failed,
        "human_authorization_required": True,
        "ai_execution_authority": "NONE",
        "automatic_live_enablement": False,
        "automatic_window_extension": False,
        "real_external_delivery_capability": "CANARY_ONLY",
        "evidence_persisted": False,
        "evidence_persistence_reason": "FINAL_GATE_NOT_PASSED",
    }

    if not phase22_pass:
        return result

    evidence = build_phase22_final_gate_evidence(domains)
    result["fingerprint"] = evidence["fingerprint"]

    if store is not None:
        persisted = store.append(evidence)
        result["evidence_persisted"] = bool(persisted.get("persisted"))
        result["evidence_persistence_reason"] = persisted.get("reason")
    else:
        result["evidence_persistence_reason"] = "NO_STORE_CONFIGURED"

    return result
