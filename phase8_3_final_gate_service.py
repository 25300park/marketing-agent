# -*- coding: utf-8 -*-
"""Phase 8-3 Final Gate service."""

from src.foundations.phase8_3_final_gate_contracts import (
    FINAL_GATE_VERSION,
    FINAL_GATE_DOMAINS,
)
from phase8_3_final_gate_store import save_final_gate_evidence
from executive_decision_determinism import decision_fingerprint


def build_final_gate_evidence(domain_results):
    results = {
        str(k): bool(v)
        for k, v in dict(domain_results or {}).items()
    }

    missing = [d for d in FINAL_GATE_DOMAINS if d not in results]
    failed = [d for d in FINAL_GATE_DOMAINS if results.get(d) is not True]

    payload = {
        "version": FINAL_GATE_VERSION,
        "domains": list(FINAL_GATE_DOMAINS),
        "domain_results": {d: results.get(d) is True for d in FINAL_GATE_DOMAINS},
        "missing_domains": missing,
        "failed_domains": failed,
        "phase8_3_pass": not missing and not failed,
        "completion_ready": not missing and not failed,
        "execution_authority": "NONE",
        "approval_authority": "NONE",
        "publishing_authority": "NONE",
        "budget_authority": "NONE",
        "provider_mutation_authority": "NONE",
        "external_delivery": "FORBIDDEN",
        "upstream_mutation_allowed": False,
    }

    fingerprint = decision_fingerprint(payload)
    payload["evidence_id"] = "P83FG-" + fingerprint[:16]
    payload["fingerprint"] = fingerprint
    return payload


def persist_final_gate_evidence(domain_results):
    return save_final_gate_evidence(
        build_final_gate_evidence(domain_results)
    )
