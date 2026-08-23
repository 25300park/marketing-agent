SEVERITY_ORDER={"CRITICAL":0,"WARNING":1,"WATCH":2,"INFO":3}
def build_corrective_risk_materialization_view(items):
    rows=[dict(x) for x in (items or [])]
    rows.sort(key=lambda x:(SEVERITY_ORDER.get(str(x.get("severity") or "").upper(),9),str(x.get("risk_id",""))))
    return rows
