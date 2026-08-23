from copy import deepcopy
def build_role_permission_registry(registry):
    r={str(k).upper():sorted(set(v or [])) for k,v in (registry or {}).items()}
    return {"registry_ready":bool(r),"registry":deepcopy(r),"immutable":True,"mutation_allowed":False}
