def build_corrective_constraint_view(items):
    rows=[dict(x) for x in (items or [])]
    rows.sort(key=lambda x:str(x.get("constraint_id","")))
    return rows
