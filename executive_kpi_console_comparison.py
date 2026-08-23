def compare_kpi_views(items):
    rows=[dict(x) for x in (items or [])]
    rows.sort(key=lambda x:(-float(x.get("current_value") or 0),str(x.get("metric_id",""))))
    return rows
