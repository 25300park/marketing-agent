import json,hashlib
def _fp(v): return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def validate_dispatch_integrity(*,parameter_snapshot,parameter_candidate,constraint_snapshot,constraint_candidate):
    p=_fp(parameter_snapshot)==_fp(parameter_candidate)
    c=_fp(constraint_snapshot)==_fp(constraint_candidate)
    safe=isinstance(constraint_candidate,dict) and constraint_candidate.get("mock_only") is True and constraint_candidate.get("no_external_delivery") is True
    return {"parameter_lock_valid":p,"constraint_lock_valid":c and safe,"integrity_valid":p and c and safe}
