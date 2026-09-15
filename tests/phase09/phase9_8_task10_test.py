from executive_outcome_console_confidence import build_outcome_confidence_view
r=build_outcome_confidence_view(confidence=.87,confidence_state="HIGH")
assert r["confidence"]==.87 and r["mutated"] is False
print("P98_TASK_10_CONFIDENCE = PASS")