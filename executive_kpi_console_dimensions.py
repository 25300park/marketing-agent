def build_kpi_dimension_breakdown(items):
    rows=[{"dimension":str(x.get("dimension")),"value":x.get("value")} for x in (items or [])]
    rows.sort(key=lambda x:(x["dimension"],str(x["value"])))
    return rows
