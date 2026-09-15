from operations_console_incidents import build_incident_attention_console
r=build_incident_attention_console([{"incident_id":"i1","severity":"HIGH","state":"OPEN","recovery_state":"RECOVERY_READY"}])
assert r["console_state"]=="READY" and r["direct_recovery_execution_allowed"] is False
print("PHASE16_TASK_11_INCIDENTS = PASS")