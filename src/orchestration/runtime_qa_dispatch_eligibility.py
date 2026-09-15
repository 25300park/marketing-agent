def evaluate_qa_dispatch_eligibility(**checks):
    required=("qa_required","runtime_result_valid","execution_context_immutable","result_fingerprint_valid","qa_agent_exists","qa_service_available","evidence_present","constraints_valid","no_duplicate")
    if checks.get("qa_required") is False:
        state="NOT_REQUIRED"
    elif all(bool(checks.get(k)) for k in required):
        state="READY"
    else:
        state="BLOCKED"
    return {"qa_state":state,"checks":{k:bool(checks.get(k)) for k in required}}
