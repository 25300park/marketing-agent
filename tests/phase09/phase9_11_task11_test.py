from executive_execution_preparation_impact import build_execution_impact_preview
r=build_execution_impact_preview(impact_level="MEDIUM",blast_radius="CAMPAIGN_ONLY",affected_refs=["campaign_001"])
assert r["impact_level"]=="MEDIUM" and r["preview_only"] is True
print("P911_TASK_11_IMPACT = PASS")