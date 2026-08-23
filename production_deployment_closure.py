from copy import deepcopy
def build_deployment_closure(**kwargs):
    required=("deployment_id","release_id","commit_id","build_id","started_at","completed_at","startup_verified","health_verified","runtime_smoke_verified","connector_verified","security_verified")
    ok=all(kwargs.get(k) for k in required)
    r=deepcopy(kwargs)
    r["audit_refs"]=sorted(set(r.get("audit_refs") or []))
    r["evidence_refs"]=sorted(set(r.get("evidence_refs") or []))
    r["deployment_state"]="DEPLOYED_VERIFIED" if ok else "ATTENTION_REQUIRED"
    r["immutable"]=True
    return r
