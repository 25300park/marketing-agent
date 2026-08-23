def build_campaign_health_summary(campaigns):
    rows=list(campaigns or [])
    return {
        "total_campaigns":len(rows),
        "healthy_campaigns":sum(1 for x in rows if str(x.get("health") or "").upper()=="HEALTHY"),
        "watch_campaigns":sum(1 for x in rows if str(x.get("health") or "").upper()=="WATCH"),
        "warning_campaigns":sum(1 for x in rows if str(x.get("health") or "").upper()=="WARNING"),
        "critical_campaigns":sum(1 for x in rows if str(x.get("health") or "").upper()=="CRITICAL"),
    }
