from production_go_live_baseline import build_production_baseline_manifest
r=build_production_baseline_manifest(baseline_id="base1",release_id="rel1",deployment_id="dep1",version="1.0.0",commit_id="a196948",build_id="build1",environment="production",runtime_version="runtime-v1",configuration_fingerprint="cfg1",security_fingerprint="sec1",connector_inventory=["WORDPRESS","META"],agent_inventory=["01_CMO","09_QA"],created_at="2026-08-24T01:00:00Z")
assert r["baseline_state"]=="READY" and r["immutable"] is True
print("PHASE20_TASK_02_BASELINE = PASS")