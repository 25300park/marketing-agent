def build_rejected_option_view(items):
    rows=[dict(x) for x in (items or [])]
    rows.sort(key=lambda x:str(x.get("option_id","")))
    return rows
