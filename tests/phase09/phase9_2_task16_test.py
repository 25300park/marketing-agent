from src.foundations.executive_dashboard_read_model import build_executive_dashboard_read_model
r=build_executive_dashboard_read_model({"company_health":{"health":"HEALTHY"},"marketing_health":{"health":"WATCH"},"alerts":[],"decisions":[],"advisories":[],"outcomes":[],"corrective":[],"governance":{"pending":0},"evidence_freshness":{"fresh":1}})
assert r["mode"]=="READ_ONLY" and r["summary"]["company_health"]=="HEALTHY"
print("P92_TASK_16_READ_MODEL = PASS")