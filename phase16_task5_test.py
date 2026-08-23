from operations_console_campaigns import build_campaign_operations_console
r=build_campaign_operations_console([{"campaign_id":"c1","state":"ACTIVE","owner":"01_CMO"}])
assert r["console_state"]=="READY" and r["direct_state_mutation_allowed"] is False
print("PHASE16_TASK_05_CAMPAIGNS = PASS")