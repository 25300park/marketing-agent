from executive_console_navigation import build_navigation_registry
r=build_navigation_registry()
assert r[0]["key"]=="dashboard" and all("route" in x for x in r)
print("P91_TASK_06_NAVIGATION = PASS")