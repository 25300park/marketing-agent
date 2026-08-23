from copy import deepcopy
def validate_execution_preconditions(items):
    rows=[deepcopy(x) for x in (items or [])]
    rows.sort(key=lambda x:str(x.get("precondition_id","")))
    return {"preconditions":rows,"preconditions_valid":bool(rows) and all(bool(x.get("satisfied")) for x in rows)}
