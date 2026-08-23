from copy import deepcopy
def build_production_runtime_configuration(**kwargs):
    r=deepcopy(kwargs)
    valid=(str(r.get("environment") or "").lower()=="production" and str(r.get("runtime_mode") or "").upper()=="CONTROLLED" and r.get("provider_change_allowed") is False and r.get("model_change_allowed") is False and r.get("budget_change_allowed") is False)
    r["configuration_state"]="VALID" if valid else "BLOCKED"
    r["immutable"]=True
    r["mutation_allowed"]=False
    return r
