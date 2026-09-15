from executive_scenario_baseline import build_baseline
r=build_baseline(scenario_id="b1",kpis=[{"kpi_id":"z"},{"kpi_id":"a"}],evidence_refs=["e2","e1"])
assert r["scenario_type"]=="BASELINE" and r["kpis"][0]["kpi_id"]=="a"
print("EI_843_BASELINE_GATE_PASS = True")