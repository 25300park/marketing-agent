from copy import deepcopy
def recheck_retry_dependencies(items):
    rows=[deepcopy(x) for x in (items or [])]
    valid=all(str(x.get("state") or "").upper()=="SUCCEEDED" for x in rows)
    return {"dependencies":rows,"dependencies_valid":valid}
