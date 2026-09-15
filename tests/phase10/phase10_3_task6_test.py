from src.orchestration.runtime_command_task_decomposition import decompose_command
r=decompose_command(command_type="FULL_CAMPAIGN_REQUEST")
assert len(r["tasks"])==4 and r["dispatch_performed"] is False
print("P103_TASK_06_DECOMPOSITION = PASS")