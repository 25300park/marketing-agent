from src.gates.executive_decision_prep_console_readiness import build_decision_readiness_view
r=build_decision_readiness_view(readiness="READY_FOR_HUMAN_DECISION",source_state="PHASE8")
assert r["readiness"]=="READY_FOR_HUMAN_DECISION" and r["reclassified"] is False
print("P96_TASK_11_READINESS = PASS")