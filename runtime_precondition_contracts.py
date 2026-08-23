from copy import deepcopy
def validate_runtime_preconditions(items):
    rows=[deepcopy(x) for x in (items or [])]
    rows.sort(key=lambda x:str(x.get("precondition_id") or x.get("id") or ""))
    return {"preconditions":rows,"preconditions_valid":bool(rows) and all(bool(x.get("valid")) for x in rows)}
