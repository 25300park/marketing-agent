from copy import deepcopy
def build_production_baseline_manifest(**kwargs):
    required=("baseline_id","release_id","deployment_id","version","commit_id","build_id","environment","runtime_version","configuration_fingerprint","security_fingerprint","created_at")
    ready=all(kwargs.get(k) for k in required) and str(kwargs.get("environment")).lower()=="production"
    r=deepcopy(kwargs)
    r["connector_inventory"]=tuple(r.get("connector_inventory") or ())
    r["agent_inventory"]=tuple(r.get("agent_inventory") or ())
    r["baseline_state"]="READY" if ready else "BLOCKED"
    r["immutable"]=True
    return r
