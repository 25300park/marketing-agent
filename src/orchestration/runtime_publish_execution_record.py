from copy import deepcopy
def build_publish_execution_record(**kwargs):
    r=deepcopy(kwargs)
    r["execution_state"]=str(r.get("execution_state","UNKNOWN")).upper()
    r["immutable"]=True
    r["secret_material_persisted"]=False
    r["mutation_allowed"]=False
    return r
