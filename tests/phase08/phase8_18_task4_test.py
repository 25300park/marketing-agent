from src.common.executive_corrective_decision_candidate_validation import validate_corrective_candidates
r=validate_corrective_candidates([{"action_id":"ca1","execution_authority":"NONE","requires_human_approval":True}])
assert r["validation_state"]=="VALIDATED" and r["valid_count"]==1
print("EI_8184_CANDIDATE_VALIDATION_GATE_PASS = True")