from copy import deepcopy
def capture_deployment_result(**kwargs):
    required=("deployment_id","release_id","started_at","completed_at","process_started","adapter_success")
    ok=all(kwargs.get(k) for k in required)
    r=deepcopy(kwargs)
    r["result_state"]="CAPTURED" if ok else "BLOCKED"
    r["immutable"]=True
    return r
