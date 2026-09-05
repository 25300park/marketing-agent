from phase21_audit_evidence import (
    PHASE21_AUDIT_EVIDENCE_VERSION,
    AuditEvidenceStore,
)

def ok(value, marker):
    if not value:
        raise AssertionError(marker)
    print(marker, "= PASS")

print("=== PHASE 21 TASK 9 APPEND-ONLY AUDIT EVIDENCE ===")

ok(
    PHASE21_AUDIT_EVIDENCE_VERSION == "PHASE21_AUDIT_EVIDENCE/v1",
    "P21_9_VERSION",
)

store = AuditEvidenceStore()

event1 = {
    "event_id": "AUD-1",
    "timestamp": "2026-08-27T17:40:00+09:00",
    "event_type": "CANARY_RECEIPT_CREATED",
    "payload": {"receipt_id": "P21R-1", "mode": "CANARY"},
    "evidence_refs": ["EV-AUD-1"],
}

r1 = store.append_audit_evidence(event1)
ok(r1["event_id"] == "AUD-1", "P21_9_EVENT_ID")
ok(r1["previous_fingerprint"] is None, "P21_9_FIRST_PREVIOUS_NONE")
ok(len(r1["fingerprint"]) == 64, "P21_9_FINGERPRINT_SHA256")

event2 = {
    "event_id": "AUD-2",
    "timestamp": "2026-08-27T17:41:00+09:00",
    "event_type": "CANARY_POLICY_EVALUATED",
    "payload": {"allowed": True},
    "evidence_refs": ["EV-AUD-2"],
}

r2 = store.append_audit_evidence(event2)
ok(r2["previous_fingerprint"] == r1["fingerprint"], "P21_9_CHAIN_LINKED")
ok(len(store.list_audit_evidence()) == 2, "P21_9_APPEND_ONLY_COUNT")

verify = store.verify_audit_chain()
ok(verify["valid"] is True, "P21_9_CHAIN_VALID")
ok(verify["event_count"] == 2, "P21_9_CHAIN_COUNT")

# idempotent same event content
r1_repeat = store.append_audit_evidence(event1)
ok(r1_repeat["fingerprint"] == r1["fingerprint"], "P21_9_IDEMPOTENT_SAME_EVENT")
ok(len(store.list_audit_evidence()) == 2, "P21_9_IDEMPOTENT_NO_DUPLICATE")

# conflicting rewrite forbidden
event1_conflict = dict(event1)
event1_conflict["payload"] = {"receipt_id": "P21R-CHANGED"}
try:
    store.append_audit_evidence(event1_conflict)
except ValueError as exc:
    ok("AUDIT_EVENT_CONFLICT" in str(exc), "P21_9_REWRITE_REJECTED")
else:
    raise AssertionError("P21_9_REWRITE_REJECTED")

# copy isolation
listed = store.list_audit_evidence()
listed[0]["payload"]["mode"] = "LIVE"
listed_again = store.list_audit_evidence()
ok(listed_again[0]["payload"]["mode"] == "CANARY", "P21_9_COPY_ISOLATION")

# explicit tamper probe through diagnostic helper
tampered = store._debug_copy_records()
tampered[1]["payload"]["allowed"] = False
tamper_verify = store.verify_audit_chain(records_override=tampered)
ok(tamper_verify["valid"] is False, "P21_9_TAMPER_FAIL_CLOSED")
ok(
    tamper_verify["reason"] == "AUDIT_FINGERPRINT_MISMATCH",
    "P21_9_TAMPER_REASON",
)

# required evidence
try:
    store.append_audit_evidence({
        "event_id": "AUD-3",
        "timestamp": "2026-08-27T17:42:00+09:00",
        "event_type": "MISSING_EVIDENCE",
        "payload": {"x": 1},
        "evidence_refs": [],
    })
except ValueError:
    print("P21_9_EVIDENCE_REQUIRED = PASS")
else:
    raise AssertionError("P21_9_EVIDENCE_REQUIRED")

print("PHASE21_TASK9 = PASS")
