from production_acceptance_publish_verification import evaluate_publish_verification_scenario
r=evaluate_publish_verification_scenario(verification_id="pv1",execution_present=True,provider_resource_present=True,target_consistent=True,payload_consistent=True)
assert r["acceptance_state"]=="PASS" and r["verification_state"]=="PUBLISH_VERIFIED"
r2=evaluate_publish_verification_scenario(verification_id="pv2",execution_present=True,provider_resource_present=False,target_consistent=True,payload_consistent=True)
assert r2["acceptance_state"]=="PASS" and r2["verification_state"]=="VERIFICATION_FAILED"
print("PHASE17_TASK_12_VERIFICATION = PASS")