from copy import deepcopy
def build_recovery_preparation_packet(**kwargs):
    required=("incident_id","failure_type","severity","affected_component","recommended_recovery_type","required_authority")
    ready=all(kwargs.get(k) for k in required)
    r=deepcopy(kwargs)
    r["packet_state"]="READY" if ready else "BLOCKED"
    r["human_approval_required"]=True
    r["auto_execution_allowed"]=False
    r["evidence_refs"]=sorted(set(r.get("evidence_refs") or []))
    return r
