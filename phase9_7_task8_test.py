from executive_human_decision_console_expected_outcome import bind_expected_outcome
r=bind_expected_outcome(summary="Higher qualified leads",outcome_score=.8,confidence=.9)
assert r["outcome_score"]==.8 and r["confidence"]==.9
print("P97_TASK_08_EXPECTED_OUTCOME = PASS")