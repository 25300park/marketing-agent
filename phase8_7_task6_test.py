from executive_scenario_accuracy import evaluate_scenario_accuracy
r=evaluate_scenario_accuracy(projected_impacts=[{"kpi_id":"roas","projected":4}],actual_impacts=[{"kpi_id":"roas","actual":4}])
assert r["accuracy_score"]==1.0 and r["coverage"]==1
print("EI_876_SCENARIO_ACCURACY_GATE_PASS = True")