from production_security_role_conflict import detect_cross_role_conflict
r=detect_cross_role_conflict(role="QA",requested_authority="CEO_APPROVE")
assert r["conflict_detected"] is True
r2=detect_cross_role_conflict(role="QA",requested_authority="QA_DECIDE")
assert r2["conflict_detected"] is False
print("PHASE14_TASK_13_ROLE_CONFLICT = PASS")