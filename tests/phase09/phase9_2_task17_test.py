from src.api.executive_dashboard_api import ExecutiveDashboardAPI
from src.foundations.executive_dashboard_api_contracts import DASHBOARD_API_ROUTES
api=ExecutiveDashboardAPI({"summary":{"company_health":"HEALTHY"},"alerts":[],"decisions":[]})
assert api.get_summary()["ok"] is True and all(m=="GET" for m,_ in DASHBOARD_API_ROUTES)
assert not hasattr(api,"execute") and not hasattr(api,"approve")
print("P92_TASK_17_API = PASS")