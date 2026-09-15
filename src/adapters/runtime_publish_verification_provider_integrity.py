FIELDS=("publish_execution_record_id","publish_idempotency_key","external_resource_id","connector_ref","payload_fingerprint")
def verify_provider_response_integrity(*,expected,**actual):
    exp=dict(expected or {})
    valid=all(bool(actual.get(k)) and str(actual.get(k))==str(exp.get(k)) for k in FIELDS)
    return {"provider_response_integrity_valid":valid}
