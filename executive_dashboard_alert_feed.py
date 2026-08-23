SEVERITY_ORDER={"CRITICAL":0,"WARNING":1,"WATCH":2,"INFO":3}
def build_critical_alert_feed(alerts):
    rows=[dict(x) for x in (alerts or []) if str(x.get("severity") or "").upper() in ("CRITICAL","WARNING","WATCH")]
    rows.sort(key=lambda x:(SEVERITY_ORDER.get(str(x.get("severity") or "").upper(),9),str(x.get("alert_id",""))))
    return rows
