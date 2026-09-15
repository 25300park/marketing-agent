import json,hashlib
def _fp(v): return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def validate_constraint_integrity(*,snapshot,candidate):
    a,b=_fp(snapshot),_fp(candidate)
    safe=isinstance(candidate,dict) and candidate.get("mock_only") is True and candidate.get("no_external_delivery") is True
    return {"constraint_integrity_valid":a==b and safe,"snapshot_fingerprint":a,"candidate_fingerprint":b}
