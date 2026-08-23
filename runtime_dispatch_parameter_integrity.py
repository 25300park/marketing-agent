import json,hashlib
def _fp(v): return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def validate_parameter_integrity(*,snapshot,candidate):
    a,b=_fp(snapshot),_fp(candidate)
    return {"parameter_integrity_valid":a==b,"snapshot_fingerprint":a,"candidate_fingerprint":b}
