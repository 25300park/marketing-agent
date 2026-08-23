from executive_policy_adoption_candidate import build_adoption_candidate
r=build_adoption_candidate(proposal_id="p1",review_state="APPROVED_FOR_MANUAL_ADOPTION",adoption_plan={},rollback_plan={},evidence_refs=["b","a","a"])
assert r["execution_mode"]=="MANUAL_ONLY" and r["evidence_refs"]==["a","b"]
print("EI_892_CANDIDATE_GATE_PASS = True")