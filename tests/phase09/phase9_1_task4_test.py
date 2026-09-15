from src.foundations.executive_console_role_model import get_role_capabilities
r=get_role_capabilities("CEO")
assert "VIEW_DASHBOARD" in r and "EXECUTE_MARKETING" not in r
print("P91_TASK_04_ROLE_MODEL = PASS")