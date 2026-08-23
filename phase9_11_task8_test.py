from executive_execution_preparation_lineage import bind_execution_lineage
r=bind_execution_lineage(corrective_decision_id="cd1",original_decision_id="d1",outcome_case_id="o1",corrective_case_id="c1",evidence_refs=["e2","e1"])
assert r["evidence_refs"]==["e1","e2"] and r["immutable_refs"] is True
print("P911_TASK_08_LINEAGE = PASS")