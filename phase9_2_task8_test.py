from executive_dashboard_alert_feed import build_critical_alert_feed
r=build_critical_alert_feed([{"alert_id":"a2","severity":"WARNING"},{"alert_id":"a1","severity":"CRITICAL"}])
assert r[0]["alert_id"]=="a1"
print("P92_TASK_08_ALERT_FEED = PASS")