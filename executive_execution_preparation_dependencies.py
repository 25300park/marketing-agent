from copy import deepcopy
def validate_execution_dependencies(items):
    rows=[deepcopy(x) for x in (items or [])]
    rows.sort(key=lambda x:str(x.get("dependency_id","")))
    return {"dependencies":rows,"dependencies_valid":all(bool(x.get("ready")) for x in rows)}
