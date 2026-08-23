from production_deployment_request import build_controlled_deployment_request
r=build_controlled_deployment_request(deployment_id="dep1",release_id="rel1",environment="production",candidate_ready=True,authorization_ready=True,environment_ready=True,backup_ready=True,artifact_integrity_valid=True)
assert r["request_state"]=="READY" and r["auto_deploy"] is False
print("PHASE19_TASK_07_REQUEST = PASS")