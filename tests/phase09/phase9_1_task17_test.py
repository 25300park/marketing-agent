from src.api.executive_console_api import ExecutiveConsoleAPI
api=ExecutiveConsoleAPI({"summary":{"x":1},"navigation":[],"panels":[]})
assert api.get_summary()["ok"] is True
assert not hasattr(api,"post") and not hasattr(api,"execute")
print("P91_TASK_17_READ_ONLY_API = PASS")