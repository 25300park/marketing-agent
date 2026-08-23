from copy import deepcopy
def build_recovery_closure_record(**kwargs):
    r=deepcopy(kwargs)
    r["closure_id"]=str(r.get("closure_id"))
    r["resolution_state"]=str(r.get("resolution_state","UNKNOWN")).upper()
    r["objective_state"]=str(r.get("objective_state","UNKNOWN")).upper()
    r["residual_risk"]=str(r.get("residual_risk","UNKNOWN")).upper()
    r["executive_decision"]=str(r.get("executive_decision","UNKNOWN")).upper()
    r["evidence_refs"]=sorted(set(r.get("evidence_refs",[]) or []))
    r["closure_version"]=int(r.get("closure_version",1))
    r["immutable"]=True
    r["auto_close_performed"]=False
    r["auto_reopen_performed"]=False
    return r
