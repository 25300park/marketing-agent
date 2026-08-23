from copy import deepcopy
def build_runtime_operations_read_model(**kwargs):
    r=deepcopy(kwargs)
    r["attention_reasons"]=sorted(set(r.get("attention_reasons",[]) or []))
    r["read_only"]=True
    r["mutation_allowed"]=False
    return r
