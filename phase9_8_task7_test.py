from executive_outcome_console_effectiveness import build_decision_effectiveness_view
r=build_decision_effectiveness_view(effectiveness="PARTIAL",score=.4,source_state="PHASE8")
assert r["effectiveness"]=="PARTIAL" and r["reclassified"] is False
print("P98_TASK_07_EFFECTIVENESS = PASS")