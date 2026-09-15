from copy import deepcopy
def snapshot_preconditions(items):
    rows=[deepcopy(x) for x in (items or [])]
    rows.sort(key=lambda x:str(x.get("precondition_id") or x.get("id") or ""))
    valid=bool(rows) and all(bool(x.get("valid",True)) for x in rows)
    return {"preconditions_snapshot":rows,"preconditions_valid":valid,"immutable_snapshot":True}
