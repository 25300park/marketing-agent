from executive_corrective_decision_console_expected_outcome import bind_corrective_expected_outcome
r=bind_corrective_expected_outcome(summary="Qualified leads +15%",target_value=15,unit="percent",confidence=.85)
assert r["target_value"]==15 and r["read_only"] is True
print("P910_TASK_09_EXPECTED_OUTCOME = PASS")