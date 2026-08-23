from executive_corrective_console_root_cause import build_root_cause_view
r=build_root_cause_view(cause_state="AUDIENCE_MISMATCH",confidence=.82,evidence_refs=["e2","e1"])
assert r["cause_state"]=="AUDIENCE_MISMATCH" and r["evidence_refs"]==["e1","e2"]
print("P99_TASK_04_ROOT_CAUSE = PASS")