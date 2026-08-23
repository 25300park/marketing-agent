from executive_execution_verification_expected_actual import build_execution_expected_actual_view
r=build_execution_expected_actual_view(expected={"state":"PAUSED"},actual={"state":"PAUSED"})
assert r["comparison_state"]=="MATCH"
print("P914_TASK_03_EXPECTED_ACTUAL = PASS")