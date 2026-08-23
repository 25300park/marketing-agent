from executive_policy_change_proposal import build_policy_change_proposal
r=build_policy_change_proposal(proposal_id="p1",title="Review threshold",rationale="Repeated issue",proposed_scope="REVIEW_POLICY_ONLY",evidence_refs=["b","a","a"])
assert r["adoption_authority"]=="HUMAN_ONLY" and r["evidence_refs"]==["a","b"]
try:
 build_policy_change_proposal(proposal_id="p2",title="x",rationale="x",proposed_scope="AUTO_APPLY_POLICY",evidence_refs=[]); raise AssertionError()
except ValueError: pass
print("EI_882_PROPOSAL_GATE_PASS = True")