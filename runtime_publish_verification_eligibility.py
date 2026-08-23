def evaluate_verification_eligibility(*,execution_state,execution_record_immutable,external_resource_id,connector_ref):
    valid=str(execution_state or "").upper()=="EXECUTED" and bool(execution_record_immutable) and bool(external_resource_id) and bool(connector_ref)
    return {"verification_state":"READY" if valid else "BLOCKED","eligible":valid}
