from src.orchestration.runtime_publish_preparation_artifacts import bind_publish_artifacts
r=bind_publish_artifacts(content_artifact_refs=["c2","c1"],media_artifact_refs=["m1"],preview_artifact_refs=["p1"])
assert r["content_artifact_refs"]==["c1","c2"] and r["new_artifact_store_created"] is False
print("P1013_TASK_08_ARTIFACTS = PASS")