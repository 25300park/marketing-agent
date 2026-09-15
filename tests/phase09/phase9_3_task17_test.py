from src.api.executive_kpi_console_api import ExecutiveKPIConsoleAPI
from src.foundations.executive_kpi_console_api_contracts import KPI_CONSOLE_API_ROUTES
api=ExecutiveKPIConsoleAPI({"metrics":[{"metric_id":"m1"}],"summary":{"total_metrics":1}})
assert api.get_metric("m1")["ok"] is True and all(m=="GET" for m,_ in KPI_CONSOLE_API_ROUTES)
assert not hasattr(api,"recalculate") and not hasattr(api,"execute")
print("P93_TASK_17_API = PASS")