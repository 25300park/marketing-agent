def acknowledge_corrective_constraints(items):
    rows=[{"constraint_id":str(x.get("constraint_id")),"acknowledged":bool(x.get("acknowledged"))} for x in (items or [])]
    rows.sort(key=lambda x:x["constraint_id"])
    return rows
