SCOPE_FIELDS=("publish_preparation_id","runtime_result_id","publisher_gate_record_id","publish_target","publish_channel","payload_fingerprint","connector_ref","publish_idempotency_key")
def recheck_execution_scope(*,authorized,execution):
    a=dict(authorized or {}); e=dict(execution or {})
    valid=all(str(a.get(k))==str(e.get(k)) and bool(a.get(k)) for k in SCOPE_FIELDS)
    return {"scope_integrity_valid":valid,"scope_expansion_allowed":False}
