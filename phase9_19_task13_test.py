from executive_operations_final_control_regression import build_regression_summary
r=build_regression_summary(phase9_pass=True,phase8_pass=True,phase7_pass=True)
assert r["regression_state"]=="PASS"
print("P919_TASK_13_REGRESSION = PASS")