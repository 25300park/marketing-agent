from executive_advisory_console_detail import build_recommendation_detail_view
r=build_recommendation_detail_view(advisory_id="a1",recommendation="Increase creative testing",readiness="READY",source_ref="s1")
assert r["advisory_id"]=="a1" and r["readiness"]=="READY"
print("P94_TASK_03_DETAIL = PASS")