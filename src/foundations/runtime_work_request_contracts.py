from copy import deepcopy
def build_runtime_work_request(**kwargs):
    r=deepcopy(kwargs)
    required=("runtime_request_id","source_decision_id","source_authorization_id","work_type","target_agent","parameters","constraints","preconditions","evidence_refs","requested_by","requested_at")
    ready=all(r.get(k) not in (None,"",[]) for k in required)
    r["dispatch_state"]="READY" if ready else "INCOMPLETE"
    r["evidence_refs"]=sorted(set(r.get("evidence_refs",[]) or []))
    r["external_delivery_performed"]=False
    r["immutable"]=True
    return r
