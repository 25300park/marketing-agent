from src.foundations.executive_console_api_contracts import *
assert all(method=="GET" for method,_ in CONSOLE_API_ROUTES)
assert CONSOLE_API_VERSION=="EXECUTIVE_CONSOLE_API/v1"
print("P91_TASK_16_API_CONTRACT = PASS")