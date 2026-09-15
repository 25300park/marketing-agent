from production_secret_startup_gate import evaluate_secret_startup_gate
r=evaluate_secret_startup_gate(required_refs_present=True,environment_match=True,scope_valid=True,not_expired=True,resolver_ready=True,redaction_ready=True)
assert r["startup_secret_state"]=="READY"
print("PHASE13_TASK_12_STARTUP_GATE = PASS")