from src.orchestration.runtime_ceo_normalization import normalize_ceo_decision
r=normalize_ceo_decision({"decision":"approved","decision_origin":"HUMAN_CEO","approver_id":"user1","decision_note":"ok","decision_evidence_refs":["d2","d1"],"decided_at":"t1"})
assert r["normalized"] is True and r["decision"]=="APPROVED"
print("P1011_TASK_12_NORMALIZATION = PASS")