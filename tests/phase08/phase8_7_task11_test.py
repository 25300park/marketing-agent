from executive_governance_policy_candidate import build_policy_candidate
r=build_policy_candidate(candidate_id="c1",title="Review",rationale="Repeated gap",proposed_scope="REVIEW_POLICY_ONLY",evidence_refs=["b","a"])
assert r["decision_authority"]=="HUMAN_ONLY"
try:
 build_policy_candidate(candidate_id="c2",title="x",rationale="x",proposed_scope="CHANGE_BUDGET",evidence_refs=[]); raise AssertionError()
except ValueError: pass
print("EI_8711_POLICY_CANDIDATE_GATE_PASS = True")