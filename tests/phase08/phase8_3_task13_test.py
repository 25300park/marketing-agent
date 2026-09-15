# -*- coding: utf-8 -*-
from executive_decision_determinism import (
    canonicalize_decision_payload,
    decision_fingerprint,
)

def require(condition, marker):
    if not condition:
        raise AssertionError(marker)
    print(marker, "= PASS")

print("=== PHASE 8-3 TASK 13 DETERMINISM ===")

payload_a = {
    "scope_id": "CMP-1",
    "scope_type": "CAMPAIGN",
    "signals": [
        {"signal_id": "S1", "state": "POSITIVE"},
        {"signal_id": "S2", "state": "NEGATIVE"},
    ],
    "policy_version": "POLICY/v1",
    "lineage_fingerprint": "abc123",
}

payload_b = {
    "lineage_fingerprint": "abc123",
    "policy_version": "POLICY/v1",
    "signals": [
        {"state": "POSITIVE", "signal_id": "S1"},
        {"state": "NEGATIVE", "signal_id": "S2"},
    ],
    "scope_type": "CAMPAIGN",
    "scope_id": "CMP-1",
}

canon_a = canonicalize_decision_payload(payload_a)
canon_b = canonicalize_decision_payload(payload_b)
require(canon_a == canon_b, "EI_8313_CANONICAL_DICT_ORDER")

fp_a = decision_fingerprint(payload_a)
fp_b = decision_fingerprint(payload_b)
require(fp_a == fp_b, "EI_8313_SAME_INPUT_SAME_HASH")
require(len(fp_a) == 64, "EI_8313_SHA256_LENGTH")

changed = dict(payload_a)
changed["policy_version"] = "POLICY/v2"
require(
    decision_fingerprint(changed) != fp_a,
    "EI_8313_CHANGED_INPUT_CHANGED_HASH",
)

reversed_signals = dict(payload_a)
reversed_signals["signals"] = list(reversed(payload_a["signals"]))
require(
    decision_fingerprint(reversed_signals) != fp_a,
    "EI_8313_LIST_ORDER_SEMANTICS",
)

repeat = [decision_fingerprint(payload_a) for _ in range(5)]
require(len(set(repeat)) == 1, "EI_8313_REPEAT_DETERMINISTIC")

zero_payload = {
    "scope_id": "CMP-0",
    "scope_type": "CAMPAIGN",
    "signals": [{"signal_id": "S0", "value": 0}],
    "policy_version": "POLICY/v1",
    "lineage_fingerprint": "zero",
}
require(
    '"value":0' in canonicalize_decision_payload(zero_payload),
    "EI_8313_ZERO_PRESERVED",
)

print("PHASE8_3_TASK13 = PASS")
