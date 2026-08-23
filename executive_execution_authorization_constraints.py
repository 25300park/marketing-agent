from copy import deepcopy
def confirm_authorization_constraints(items):
    rows=[deepcopy(x) for x in (items or [])]
    rows.sort(key=lambda x:str(x.get("constraint_id","")))
    return {"constraints":rows,"constraints_confirmed":all(bool(x.get("confirmed")) for x in rows),"execution_performed":False}
