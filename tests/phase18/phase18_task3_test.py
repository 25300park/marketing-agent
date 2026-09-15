from src.models.production_release_build_identity import evaluate_build_identity
r=evaluate_build_identity(commit_id="abc123",artifact_commit_id="abc123",version="1.0.0",build_id="build1")
assert r["identity_state"]=="VALID"
r2=evaluate_build_identity(commit_id="abc123",artifact_commit_id="def999",version="1.0.0",build_id="build1")
assert r2["identity_state"]=="BLOCKED"
print("PHASE18_TASK_03_BUILD_IDENTITY = PASS")