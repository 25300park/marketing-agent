from executive_decision_prep_console_confidence import build_decision_confidence_view
r=build_decision_confidence_view(confidence=.9,confidence_state="HIGH")
assert r["confidence"]==.9 and r["mutated"] is False
print("P96_TASK_10_CONFIDENCE = PASS")