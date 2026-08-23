def build_similar_case_view(items):
    rows=[dict(x) for x in (items or [])]
    rows.sort(key=lambda x:(-float(x.get("similarity") or 0),str(x.get("case_id",""))))
    return rows
