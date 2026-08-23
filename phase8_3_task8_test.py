from executive_recommendation import build_recommendation
r=build_recommendation(recommendation_id="r1",title="Review",rationale="ROAS down",action_scope="REVIEW_ONLY",evidence_refs=["b","a","a"])
assert r["evidence_refs"]==["a","b"]
try:
 build_recommendation(recommendation_id="r2",title="x",rationale="x",action_scope="EXECUTE_OPTIMIZATION",evidence_refs=[])
 raise AssertionError()
except ValueError: pass
print("EI_838_RECOMMENDATION_GATE_PASS = True")