from src.orchestration.runtime_publish_authorization_normalization import normalize_publish_authorization_decision
r=normalize_publish_authorization_decision({"decision":"authorize","decision_origin":"HUMAN_CEO","approver_id":"u1","approver_role":"CEO","authorization_evidence_refs":["e2","e1"]})
assert r["normalized"] is True and r["decision"]=="AUTHORIZE"
print("P1014_TASK_12_NORMALIZATION = PASS")