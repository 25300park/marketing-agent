def evaluate_runtime_dispatch_eligibility(**checks):
    required=("authorization_valid","work_type_allowed","agent_allowed","parameters_valid","constraints_valid","preconditions_valid","evidence_present","idempotency_present")
    ok=all(bool(checks.get(k)) for k in required)
    return {"dispatch_state":"READY" if ok else "BLOCKED","checks":{k:bool(checks.get(k)) for k in required}}
