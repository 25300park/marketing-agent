from copy import deepcopy
def recheck_dependencies(items):
    rows=[deepcopy(x) for x in (items or [])]
    rows.sort(key=lambda x:str(x.get("dependency_id") or x.get("id") or ""))
    ready=all(str(x.get("state") or "").upper()=="SUCCEEDED" for x in rows)
    return {"dependencies":rows,"dependencies_ready":ready}
