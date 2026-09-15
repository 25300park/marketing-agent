from executive_advisory_console_aggregation import aggregate_advisory_console
r=aggregate_advisory_console([{"advisory_id":"a1","priority":1,"readiness":"READY","risk_state":"WATCH"},{"advisory_id":"a2","priority":2,"readiness":"BLOCKED","risk_state":"CRITICAL"}])
assert r["summary"]["total_advisories"]==2 and r["summary"]["blocked_advisories"]==1
print("P94_TASK_15_AGGREGATION = PASS")