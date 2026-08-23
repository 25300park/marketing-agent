from copy import deepcopy
def recheck_execution_dependencies(items):
    rows=[deepcopy(x) for x in (items or [])]
    rows.sort(key=lambda x:str(x.get("dependency_id","")))
    return {"dependencies":rows,"dependencies_valid":all(bool(x.get("valid")) for x in rows)}
