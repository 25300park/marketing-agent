from copy import deepcopy
def build_recovery_governance_record(**kwargs):
    r=deepcopy(kwargs)
    r["evidence_refs"]=sorted(set(r.get("evidence_refs",[]) or []))
    r["immutable"]=True
    r["auto_retry_performed"]=False
    r["auto_rollback_performed"]=False
    r["auto_recovery_performed"]=False
    r["auto_corrective_action_performed"]=False
    return r
