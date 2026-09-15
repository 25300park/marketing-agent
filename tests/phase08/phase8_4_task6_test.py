from executive_scenario_impact import project_impact
r=project_impact(baseline_kpis=[{"kpi_id":"roas","value":3}],deltas={"roas":1})
assert r[0]["projected"]==4 and r[0]["direction"]=="UP"
print("EI_846_IMPACT_GATE_PASS = True")