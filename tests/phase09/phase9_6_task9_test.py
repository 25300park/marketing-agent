from executive_decision_prep_console_expected_outcome import build_expected_outcome_view
r=build_expected_outcome_view(summary="Higher qualified leads",outcome_score=.8,confidence=.88)
assert r["outcome_score"]==.8 and r["confidence"]==.88
print("P96_TASK_09_EXPECTED_OUTCOME = PASS")