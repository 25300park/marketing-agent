from copy import deepcopy
def confirm_authorization_preconditions(items):
    rows=[deepcopy(x) for x in (items or [])]
    rows.sort(key=lambda x:str(x.get("precondition_id","")))
    return {"preconditions":rows,"preconditions_confirmed":bool(rows) and all(bool(x.get("confirmed")) for x in rows),"execution_performed":False}
