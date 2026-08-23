from copy import deepcopy
def confirm_authorization_dependencies(items):
    rows=[deepcopy(x) for x in (items or [])]
    rows.sort(key=lambda x:str(x.get("dependency_id","")))
    return {"dependencies":rows,"dependencies_confirmed":all(bool(x.get("confirmed")) for x in rows),"execution_performed":False}
