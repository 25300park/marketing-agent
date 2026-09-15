from src.ops.production_release_manifest import build_release_candidate_manifest
r=build_release_candidate_manifest(release_id="rel1",version="1.0.0",commit_id="abc123",branch="phase4b-inline",build_id="build1",environment="production",release_created_at="2026-08-24T00:00:00Z",phase17_acceptance="PASS",security_readiness="PASS",runtime_readiness="PASS",connector_readiness="PASS",monitoring_readiness="PASS",rollback_readiness="PASS")
assert r["manifest_state"]=="READY" and r["immutable"] is True and r["secret_value_stored"] is False
print("PHASE18_TASK_02_MANIFEST = PASS")