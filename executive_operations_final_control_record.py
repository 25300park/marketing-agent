from copy import deepcopy
def build_phase9_final_record(**kwargs):
    r=deepcopy(kwargs)
    r["record_id"]=str(r.get("record_id"))
    r["readiness_state"]=str(r.get("readiness_state","UNKNOWN")).upper()
    r["evidence_refs"]=sorted(set(r.get("evidence_refs",[]) or []))
    r["immutable"]=True
    r["new_operational_authority"]=False
    r["operational_write_authority"]=False
    return r
