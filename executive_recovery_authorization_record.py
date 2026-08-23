from copy import deepcopy
def build_recovery_authorization_record(**kwargs):
    r=deepcopy(kwargs)
    r["authorization_id"]=str(r.get("authorization_id"))
    r["case_id"]=str(r.get("case_id"))
    r["selected_path"]=str(r.get("selected_path","UNKNOWN")).upper()
    r["authorization_origin"]=str(r.get("authorization_origin","UNKNOWN")).upper()
    r["authorization_state"]=str(r.get("authorization_state","UNKNOWN")).upper()
    r["evidence_refs"]=sorted(set(r.get("evidence_refs",[]) or []))
    r["immutable"]=True
    r["recovery_executed"]=False
    return r
