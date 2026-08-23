SAFE_KEYS={"credential_ref","credential_type","provider","connector","environment","scope","required","rotation_required","expires_at","availability_state","event_type","reason"}
def build_secret_safe_audit_record(payload):
    p=dict(payload or {})
    out={k:v for k,v in p.items() if str(k).lower() in SAFE_KEYS}
    out["secret_value_stored"]=False
    out["immutable"]=True
    return out
