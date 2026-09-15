from executive_recovery_closure_signoff import record_executive_signoff
r=record_executive_signoff(decision="CLOSE",signed_by_role="CEO",decision_origin="HUMAN_MANUAL",rationale="verified")
assert r["signoff_state"]=="VALID" and r["auto_decision"] is False
print("P918_TASK_14_SIGNOFF = PASS")