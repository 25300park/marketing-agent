import hashlib
import json

PHASE22_FINAL_GATE_VERSION = "PHASE22_FINAL_GATE/v1"

REQUIRED_PHASE22_DOMAINS = (
    "CONTRACTS",
    "AUTHORIZATION_WINDOW",
    "CREDENTIAL_BOUNDARY",
    "PROVIDER_BASE",
    "META_FACEBOOK_ADAPTER",
    "META_INSTAGRAM_ADAPTER",
    "WORDPRESS_ADAPTER",
    "PREFLIGHT_RESERVATION",
    "CONTROLLED_ORCHESTRATOR",
    "RETRY_RECONCILIATION",
    "KILL_CIRCUIT",
    "RECEIPT_AUDIT",
    "OPERATIONS_READ_MODEL_API_CONSOLE",
    "EXPLICIT_REAL_CANARY_HARNESS",
    "FACEBOOK_REAL_CANARY",
    "INSTAGRAM_REAL_CANARY",
    "WORDPRESS_REAL_CANARY",
    "ZERO_AI_AUTHORITY",
    "NO_AUTO_LIVE",
    "NO_AUTO_WINDOW_EXTENSION",
    "SECRET_SAFE_EVIDENCE",
    "ZERO_NETWORK_NORMAL_VERIFICATION",
)


def _canonical_fingerprint(payload):
    encoded = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def build_phase22_final_gate_evidence(domains):
    domains = dict(domains or {})
    missing = [name for name in REQUIRED_PHASE22_DOMAINS if name not in domains]
    failed = [name for name in REQUIRED_PHASE22_DOMAINS if domains.get(name) is not True]
    completion_ready = not missing and not failed

    canonical = {
        "version": PHASE22_FINAL_GATE_VERSION,
        "domains": {name: domains.get(name) is True for name in REQUIRED_PHASE22_DOMAINS},
        "completion_ready": completion_ready,
        "human_authorization_required": True,
        "ai_execution_authority": "NONE",
        "automatic_live_enablement": False,
        "automatic_window_extension": False,
        "real_external_delivery_capability": "CANARY_ONLY",
        "credential_leak_detected": False,
    }
    fingerprint = _canonical_fingerprint(canonical)

    return {
        **canonical,
        "missing_domains": missing,
        "failed_domains": failed,
        "fingerprint": fingerprint,
    }
