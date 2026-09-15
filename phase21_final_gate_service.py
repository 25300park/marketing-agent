from __future__ import annotations

from src.foundations.phase21_final_gate_contracts import build_phase21_final_gate_evidence


def evaluate_and_persist_phase21_final_gate(domain_results: dict, store) -> dict:
    evidence = build_phase21_final_gate_evidence(domain_results)
    if not evidence["completion_ready"]:
        return {
            "evidence": evidence,
            "persisted": False,
            "reason": "FINAL_GATE_NOT_READY",
        }

    persisted = store.append(evidence)
    return {
        "evidence": evidence,
        "persisted": persisted["persisted"],
        "reason": persisted["reason"],
    }
