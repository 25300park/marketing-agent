from production_deployment_candidate import intake_deployment_candidate
r=intake_deployment_candidate(release_id="rel1",version="1.0.0",commit_id="9c72e89",build_id="build1",environment="production",release_ready=True)
assert r["candidate_state"]=="READY" and r["immutable"] is True
print("PHASE19_TASK_02_CANDIDATE = PASS")