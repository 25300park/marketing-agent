from src.gates.executive_outcome_console_followup_readiness import build_followup_readiness_view
r=build_followup_readiness_view(readiness="READY",source_state="PHASE8")
assert r["readiness"]=="READY" and r["reclassified"] is False
print("P98_TASK_12_FOLLOWUP_READINESS = PASS")