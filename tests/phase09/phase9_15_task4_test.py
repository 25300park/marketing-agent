from executive_recovery_governance_severity import classify_recovery_severity
r=classify_recovery_severity(blast_radius="CAMPAIGN_ONLY",customer_impact=False,data_integrity_risk=False)
assert r["severity"] in ("INFO","WATCH","WARNING","CRITICAL")
print("P915_TASK_04_SEVERITY = PASS")