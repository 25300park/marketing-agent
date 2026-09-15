from src.orchestration.runtime_result_state import classify_result_state
assert classify_result_state(execution_state="SUCCEEDED",output_valid=True,output_complete=True)["result_state"]=="SUCCEEDED"
assert classify_result_state(execution_state="SUCCEEDED",output_valid=True,output_complete=False)["result_state"]=="PARTIAL"
print("P108_TASK_05_STATE = PASS")