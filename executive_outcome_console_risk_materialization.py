def build_risk_materialization_view(items):
    rows=[dict(x) for x in (items or [])]
    rows.sort(key=lambda x:str(x.get("risk_id","")))
    return rows
