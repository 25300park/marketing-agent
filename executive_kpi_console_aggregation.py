from copy import deepcopy
def aggregate_kpi_console(metrics):
    rows=[deepcopy(x) for x in (metrics or [])]
    rows.sort(key=lambda x:str(x.get("metric_id","")))
    return {
        "metrics":rows,
        "summary":{
            "total_metrics":len(rows),
            "healthy_metrics":sum(1 for x in rows if str(x.get("health") or "").upper()=="HEALTHY"),
            "watch_metrics":sum(1 for x in rows if str(x.get("health") or "").upper()=="WATCH"),
            "warning_metrics":sum(1 for x in rows if str(x.get("health") or "").upper()=="WARNING"),
            "critical_metrics":sum(1 for x in rows if str(x.get("health") or "").upper()=="CRITICAL"),
            "fresh_metrics":sum(1 for x in rows if str(x.get("freshness") or "").upper()=="FRESH"),
            "stale_metrics":sum(1 for x in rows if str(x.get("freshness") or "").upper()=="STALE"),
        },
        "metric_recalculation_performed":False,
        "threshold_mutation_performed":False,
    }
