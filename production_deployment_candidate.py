from copy import deepcopy
def intake_deployment_candidate(**kwargs):
    required=("release_id","version","commit_id","build_id","environment","release_ready")
    ready=all(kwargs.get(k) for k in required[:-1]) and kwargs.get("release_ready") is True and str(kwargs.get("environment")).lower()=="production"
    r=deepcopy(kwargs)
    r["candidate_state"]="READY" if ready else "BLOCKED"
    r["immutable"]=True
    return r
