from executive_dashboard_governance_summary import build_governance_status_summary
r=build_governance_status_summary(pending=2,blocked=1,closure_ready=5,recent_events=3)
assert r["pending"]==2 and r["closure_ready"]==5
print("P92_TASK_13_GOVERNANCE_SUMMARY = PASS")