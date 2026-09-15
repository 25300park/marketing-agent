from src.orchestration.runtime_controlled_dispatch_state import transition_dispatch_state
assert transition_dispatch_state("PENDING","ACCEPTED")["allowed"] is True
assert transition_dispatch_state("SUCCEEDED","RUNNING")["allowed"] is False
print("P106_TASK_15_STATE = PASS")