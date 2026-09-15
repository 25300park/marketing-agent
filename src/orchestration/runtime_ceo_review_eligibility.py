def evaluate_ceo_review_eligibility(**checks):
    if checks.get("ceo_approval_required") is False:
        state="NOT_REQUIRED"
    else:
        qa_state=str(checks.get("qa_state") or "UNKNOWN").upper()
        required=("runtime_result_valid","execution_context_immutable","result_fingerprint_valid","qa_gate_record_immutable","evidence_complete","lineage_complete","no_prior_terminal_decision")
        state="READY" if qa_state in ("PASS","NOT_REQUIRED") and all(bool(checks.get(k)) for k in required) else "BLOCKED"
    return {"ceo_state":state}
