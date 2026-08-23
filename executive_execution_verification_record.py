from copy import deepcopy
def build_execution_verification_record(**kwargs):
    r=deepcopy(kwargs)
    r["verification_id"]=str(r.get("verification_id"))
    r["execution_id"]=str(r.get("execution_id"))
    r["verification_state"]=str(r.get("verification_state","UNKNOWN")).upper()
    r["reconciliation_state"]=str(r.get("reconciliation_state","UNKNOWN")).upper()
    r["evidence_refs"]=sorted(set(r.get("evidence_refs",[]) or []))
    r["immutable"]=True
    r["auto_retry_performed"]=False
    r["auto_rollback_performed"]=False
    r["auto_corrective_action_performed"]=False
    return r
