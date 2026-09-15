from src.orchestration.runtime_publisher_result_intake import intake_runtime_result_for_publisher
r=intake_runtime_result_for_publisher({"runtime_result_id":"res1","result_state":"SUCCEEDED","immutable":True,"result_fingerprint":"rfp"})
assert r["intake_state"]=="VALID"
print("P1012_TASK_02_RESULT_INTAKE = PASS")