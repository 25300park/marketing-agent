from copy import deepcopy
def build_security_request_metadata(**kwargs):
    r=deepcopy(kwargs)
    valid=all(r.get(k) for k in ("identity","role","session_id","request_id","environment","resource_scope"))
    r["metadata_state"]="VALID" if valid else "BLOCKED"
    r["secret_value_stored"]=False
    r["immutable"]=True
    return r
