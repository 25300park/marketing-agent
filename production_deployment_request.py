from copy import deepcopy
def build_controlled_deployment_request(**kwargs):
    required=("deployment_id","release_id","environment","candidate_ready","authorization_ready","environment_ready","backup_ready","artifact_integrity_valid")
    ok=all(kwargs.get(k) for k in required if k not in ("environment",)) and str(kwargs.get("environment")).lower()=="production"
    r=deepcopy(kwargs)
    r["request_state"]="READY" if ok else "BLOCKED"
    r["auto_deploy"]=False
    r["immutable"]=True
    return r
