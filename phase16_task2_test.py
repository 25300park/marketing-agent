from operations_console_navigation import build_console_navigation
r=build_console_navigation(["EXECUTIVE","AGENTS","CAMPAIGNS","QA","CEO","PUBLISHER","RUNTIME","CONNECTORS","INCIDENTS","HEALTH","AUDIT","SECURITY"])
assert r["navigation_ready"] is True and len(r["sections"])==12
print("PHASE16_TASK_02_NAVIGATION = PASS")