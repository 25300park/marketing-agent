from copy import deepcopy
def build_recovery_preparation_packet(**kwargs):
    r=deepcopy(kwargs)
    r["preparation_id"]=str(r.get("preparation_id"))
    r["authorization_id"]=str(r.get("authorization_id"))
    r["case_id"]=str(r.get("case_id"))
    r["recovery_type"]=str(r.get("recovery_type","UNKNOWN")).upper()
    r["preparation_state"]=str(r.get("preparation_state","UNKNOWN")).upper()
    r["version"]=int(r.get("version",1))
    r["evidence_refs"]=sorted(set(r.get("evidence_refs",[]) or []))
    r["immutable"]=True
    r["recovery_executed"]=False
    return r
