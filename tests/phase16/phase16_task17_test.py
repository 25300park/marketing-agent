from src.gates.operations_console_e2e_readiness import evaluate_console_e2e_readiness
r=evaluate_console_e2e_readiness(navigation_ready=True,executive_ready=True,agents_ready=True,campaigns_ready=True,qa_ready=True,ceo_ready=True,publisher_ready=True,runtime_ready=True,connectors_ready=True,incidents_ready=True,health_ready=True,audit_ready=True,security_ready=True,rbac_ready=True,action_boundary_ready=True)
assert r["e2e_readiness_state"]=="READY"
print("PHASE16_TASK_17_E2E_READINESS = PASS")