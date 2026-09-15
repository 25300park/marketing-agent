from production_acceptance_publish_preparation import evaluate_publish_preparation_scenario
r=evaluate_publish_preparation_scenario(preparation_id="pp1",publisher_ready=True,target_bound=True,payload_locked=True,credential_ref_present=True)
assert r["acceptance_state"]=="PASS" and r["preparation_state"]=="PREPARATION_READY"
print("PHASE17_TASK_09_PREPARATION = PASS")