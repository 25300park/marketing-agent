from src.orchestration.runtime_result_partial import classify_partial_result
r=classify_partial_result(output_present=True,output_complete=False,evidence_complete=True)
assert r["partial"] is True
print("P108_TASK_13_PARTIAL = PASS")