from src.orchestration.runtime_controlled_dispatch_timeout import evaluate_dispatch_timeout
assert evaluate_dispatch_timeout(accepted=True,started=True)["timed_out"] is False
assert evaluate_dispatch_timeout(accepted=False,started=False,acceptance_deadline_exceeded=True)["timed_out"] is True
print("P106_TASK_12_TIMEOUT = PASS")