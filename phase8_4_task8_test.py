from executive_scenario_opportunity import project_opportunity
assert project_opportunity(projected_impacts=[{"direction":"UP"}],freshness="FRESH",lineage_status="VALID")["detected"] is True
print("EI_848_OPPORTUNITY_GATE_PASS = True")