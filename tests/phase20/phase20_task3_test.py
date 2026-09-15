from src.models.production_go_live_build_identity import evaluate_deployed_build_identity_lock
r=evaluate_deployed_build_identity_lock(release_commit_id="a196948",artifact_commit_id="a196948",deployed_commit_id="a196948",release_build_id="build1",deployed_build_id="build1")
assert r["identity_state"]=="LOCKED"
r2=evaluate_deployed_build_identity_lock(release_commit_id="a196948",artifact_commit_id="bad",deployed_commit_id="a196948",release_build_id="build1",deployed_build_id="build1")
assert r2["identity_state"]=="BLOCKED"
print("PHASE20_TASK_03_BUILD_IDENTITY = PASS")