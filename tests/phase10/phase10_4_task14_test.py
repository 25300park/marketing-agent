from src.orchestration.runtime_work_request_readiness import evaluate_work_request_readiness
r=evaluate_work_request_readiness(mapping_valid=True,lineage_present=True,work_type_valid=True,agent_valid=True,service_present=True,parameters_valid=True,constraints_valid=True,preconditions_valid=True,evidence_present=True,gates_bound=True,idempotency_present=True,no_duplicate=True,no_conflict=True)
assert r["request_state"]=="READY"
print("P104_TASK_14_READINESS = PASS")