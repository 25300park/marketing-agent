def build_decision_alternative_view(items):
    rows=[dict(x) for x in (items or [])]
    rows.sort(key=lambda x:(int(x.get("display_rank") or 9999),str(x.get("option_id",""))))
    return rows
