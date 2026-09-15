from copy import deepcopy
def build_runtime_work_request_record(**kwargs):
    r=deepcopy(kwargs)
    r["runtime_request_id"]=str(r.get("runtime_request_id"))
    r["request_state"]=str(r.get("request_state","UNKNOWN")).upper()
    r["evidence_refs"]=sorted(set(r.get("evidence_refs",[]) or []))
    r["depends_on"]=sorted(set(r.get("depends_on",[]) or []))
    r["immutable"]=True
    r["dispatch_performed"]=False
    r["external_delivery_performed"]=False
    return r
