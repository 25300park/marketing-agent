def build_historical_effectiveness_view(items):
    rows=[dict(x) for x in (items or [])]
    rows.sort(key=lambda x:(-float(x.get("effectiveness") or 0),str(x.get("case_id",""))))
    return rows
