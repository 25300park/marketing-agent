from executive_scenario_impact_matrix import build_impact_matrix
r=build_impact_matrix([{"option_id":"o1","impacts":[{"kpi_id":"roas","baseline":2,"projected":3,"direction":"UP"}]}])
assert r[0]["option_id"]=="o1" and r[0]["kpi_id"]=="roas"
print("EI_849_MATRIX_GATE_PASS = True")