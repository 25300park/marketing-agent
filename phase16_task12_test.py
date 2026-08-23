from operations_console_health import build_system_health_console
r=build_system_health_console(runtime="HEALTHY",agents="HEALTHY",provider="HEALTHY",connectors="HEALTHY",persistence="HEALTHY")
assert r["console_state"]=="READY" and r["health_state"]=="HEALTHY"
print("PHASE16_TASK_12_HEALTH = PASS")