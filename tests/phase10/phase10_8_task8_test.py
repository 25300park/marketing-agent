from src.orchestration.runtime_result_artifacts import bind_output_artifacts
r=bind_output_artifacts(["a2","a1","a1"])
assert r["output_artifact_refs"]==["a1","a2"] and r["new_artifact_store_created"] is False
print("P108_TASK_08_ARTIFACTS = PASS")