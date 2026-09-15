from src.foundations.executive_console_permission_model import evaluate_console_permission
assert evaluate_console_permission(role="CEO",permission="VIEW_GOVERNANCE")["allowed"] is True
assert evaluate_console_permission(role="VIEWER",permission="RECORD_DECISION")["allowed"] is False
print("P91_TASK_05_PERMISSION_MODEL = PASS")