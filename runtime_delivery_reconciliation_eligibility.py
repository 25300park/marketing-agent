def evaluate_reconciliation_eligibility(*,verification_state,verification_record_immutable,external_resource_id):
    state=str(verification_state or "UNKNOWN").upper()
    base=bool(verification_record_immutable) and bool(external_resource_id)
    if base and state=="VERIFIED": rs="READY"
    elif base and state in ("MISMATCH","FAILED","BLOCKED"): rs="ATTENTION_REQUIRED"
    else: rs="BLOCKED"
    return {"reconciliation_state":rs,"eligible_for_auto_closure":rs=="READY"}
