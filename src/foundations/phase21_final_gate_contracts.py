from __future__ import annotations

import hashlib
import json
from typing import Any

PHASE21_FINAL_GATE_VERSION = "PHASE21_FINAL_GATE/v1"

REQUIRED_FINAL_DOMAINS = (
    "LIVE_MODE_CONTRACT",
    "HUMAN_AUTHORIZATION",
    "CHANNEL_ALLOWLIST",
    "PROVIDER_CAPABILITY",
    "CANARY_POLICY",
    "KILL_SWITCH",
    "ROLLBACK_CONTRACT",
    "LIVE_RECEIPT",
    "AUDIT_EVIDENCE",
    "IDEMPOTENCY",
    "RETRY_FAILSAFE",
    "SECRET_BOUNDARY",
    "BUDGET_RATE_SAFETY",
    "LIVE_READINESS",
    "API_READ_ONLY",
    "CONSOLE_READ_ONLY",
    "NO_AUTO_GO_LIVE_REGRESSION",
    "CANARY_E2E_SIMULATION",
    "UPSTREAM_PHASE8_TO_20_REGRESSION",
    "ZERO_NEW_AUTHORITY",
)


def _domain_state(value: Any) -> tuple[bool, bool]:
    if isinstance(value, bool):
        return value, False
    if isinstance(value, dict):
        conflict = value.get("conflict") is True
        if isinstance(value.get("passed"), bool):
            return value["passed"], conflict
        if isinstance(value.get("ok"), bool):
            return value["ok"], conflict
        status = value.get("status")
        if isinstance(status, str):
            return status.upper() in {"PASS", "PASSED", "READY", "COMPLETED"}, conflict
    return False, False


def build_phase21_final_gate_evidence(domain_results: dict) -> dict:
    if not isinstance(domain_results, dict):
        domain_results = {}

    missing_domains = [d for d in REQUIRED_FINAL_DOMAINS if d not in domain_results]
    failed_domains = []
    conflict_domains = []

    normalized = {}
    for domain in REQUIRED_FINAL_DOMAINS:
        if domain not in domain_results:
            continue
        passed, conflict = _domain_state(domain_results[domain])
        normalized[domain] = {"passed": passed, "conflict": conflict}
        if conflict:
            conflict_domains.append(domain)
        elif not passed:
            failed_domains.append(domain)

    phase21_pass = not missing_domains and not failed_domains and not conflict_domains

    base = {
        "version": PHASE21_FINAL_GATE_VERSION,
        "phase21_pass": phase21_pass,
        "completion_ready": phase21_pass,
        "failed_domains": failed_domains,
        "missing_domains": missing_domains,
        "conflict_domains": conflict_domains,
        "execution_authority": "NONE",
        "approval_authority": "HUMAN_ONLY",
        "automatic_live_enablement": False,
        "automatic_external_publish": False,
        "external_delivery_default": "NO_EXTERNAL_DELIVERY",
        "domain_results": normalized,
    }
    canonical = json.dumps(base, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    base["fingerprint"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return base
