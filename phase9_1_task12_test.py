from executive_console_alert import build_console_alert
r=build_console_alert(alert_id="a1",severity="CRITICAL",message="Review required",source_ref="x1")
assert r["severity"]=="CRITICAL" and r["acknowledgement_required"] is True
print("P91_TASK_12_ALERT = PASS")