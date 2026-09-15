from executive_console_filter import normalize_console_filters
r=normalize_console_filters({"status":["READY","BLOCKED"],"owner":" CEO "})
assert r["owner"]=="CEO" and r["status"]==["BLOCKED","READY"]
print("P91_TASK_09_FILTER = PASS")