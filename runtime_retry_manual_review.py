def evaluate_manual_review(*,failure_category,repeated_failure,ambiguous_partial,provider_mismatch):
    cat=str(failure_category or "UNKNOWN").upper()
    required=cat in ("INTEGRITY","AUTHORIZATION","POLICY","MANUAL") or bool(repeated_failure) or bool(ambiguous_partial) or bool(provider_mismatch)
    return {"manual_review_required":required}
