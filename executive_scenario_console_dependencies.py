def build_dependency_view(items):
    rows=[dict(x) for x in (items or [])]
    rows.sort(key=lambda x:str(x.get("dependency_id","")))
    return rows
