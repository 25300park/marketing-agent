from executive_outcome_observation import bind_observation
r=bind_observation(decision_id="d1",kpi_id="roas",value=2.5,observed_at="2026-08-23",source_refs=["b","a"],lineage_status="VALID",freshness="FRESH")
assert r["source_refs"]==["a","b"] and r["lineage_status"]=="VALID"
print("EI_864_OBSERVATION_GATE_PASS = True")