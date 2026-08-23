from executive_corrective_console_revisit import build_decision_revisit_recommendation_view
r=build_decision_revisit_recommendation_view(recommendation="REVISIT_DECISION",reason="Material variance",source_state="PHASE8")
assert r["recommendation"]=="REVISIT_DECISION" and r["decision_mutation"] is False
print("P99_TASK_10_REVISIT = PASS")