from copy import deepcopy
def build_release_candidate_manifest(**kwargs):
    required=("release_id","version","commit_id","branch","build_id","environment","release_created_at","phase17_acceptance","security_readiness","runtime_readiness","connector_readiness","monitoring_readiness","rollback_readiness")
    ready=all(kwargs.get(k) for k in required)
    forbidden={"secret","password","access_token","refresh_token","api_key","credential_value","authorization","cookie"}
    safe={k:v for k,v in deepcopy(kwargs).items() if str(k).lower() not in forbidden}
    safe["manifest_state"]="READY" if ready else "BLOCKED"
    safe["immutable"]=True
    safe["secret_value_stored"]=False
    return safe
