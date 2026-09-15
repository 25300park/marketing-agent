def verify_execution_verification_consistency(*,execution,verification):
    e=dict(execution or {}); v=dict(verification or {})
    pairs=(("external_resource_id","external_resource_id"),("payload_fingerprint","expected_payload_fingerprint"),("publish_target","publish_target"),("publish_channel","publish_channel"))
    valid=all(bool(e.get(a)) and str(e.get(a))==str(v.get(b)) for a,b in pairs)
    return {"execution_verification_consistent":valid}
