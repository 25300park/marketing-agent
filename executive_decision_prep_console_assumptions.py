def build_assumption_view(items):
    rows=[dict(x) for x in (items or [])]
    rows.sort(key=lambda x:str(x.get("assumption_id","")))
    return rows
