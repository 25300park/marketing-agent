def evaluate_publisher_eligibility(**checks):
    if checks.get("publisher_gate_required") is False:
        state="NOT_REQUIRED"
    else:
        qa=str(checks.get("qa_state") or "UNKNOWN").upper()
        ceo=str(checks.get("ceo_state") or "UNKNOWN").upper()
        required=("runtime_result_valid","execution_context_immutable","existing_publisher_structure","publish_target_valid","payload_preview_valid","fingerprints_valid","evidence_complete","no_duplicate")
        state="READY" if qa in ("PASS","NOT_REQUIRED") and ceo in ("APPROVED","NOT_REQUIRED") and all(bool(checks.get(k)) for k in required) else "BLOCKED"
    return {"publisher_state":state}
