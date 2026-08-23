from production_deployment_artifact import verify_deployment_artifact_integrity
r=verify_deployment_artifact_integrity(release_commit_id="9c72e89",artifact_commit_id="9c72e89",release_version="1.0.0",artifact_version="1.0.0",release_build_id="build1",artifact_build_id="build1",artifact_hash_present=True)
assert r["artifact_state"]=="VALID"
r2=verify_deployment_artifact_integrity(release_commit_id="9c72e89",artifact_commit_id="bad",release_version="1.0.0",artifact_version="1.0.0",release_build_id="build1",artifact_build_id="build1",artifact_hash_present=True)
assert r2["artifact_state"]=="BLOCKED"
print("PHASE19_TASK_06_ARTIFACT = PASS")