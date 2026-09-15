from production_operations_alerts import build_operational_alert
r=build_operational_alert(alert_type="HEALTH_DEGRADED",component="GEMINI",severity="MEDIUM",state="OPEN",incident_required=False)
assert r["alert_state"]=="OPEN" and r["incident_created_automatically"] is False
print("PHASE15_TASK_15_ALERT = PASS")