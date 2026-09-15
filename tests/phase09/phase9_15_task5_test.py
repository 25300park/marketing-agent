from executive_recovery_governance_blast_radius import assess_recovery_blast_radius
r=assess_recovery_blast_radius(affected_refs=["campaign:c1"],external_effect=False)
assert r["blast_radius"]=="CAMPAIGN_ONLY"
print("P915_TASK_05_BLAST_RADIUS = PASS")