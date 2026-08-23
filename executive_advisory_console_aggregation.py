from copy import deepcopy
def aggregate_advisory_console(advisories):
    rows=[deepcopy(x) for x in (advisories or [])]
    rows.sort(key=lambda x:(int(x.get("priority") or 9999),str(x.get("advisory_id",""))))
    return {
        "advisories":rows,
        "summary":{
            "total_advisories":len(rows),
            "ready_advisories":sum(1 for x in rows if str(x.get("readiness") or "").upper()=="READY"),
            "blocked_advisories":sum(1 for x in rows if str(x.get("readiness") or "").upper()=="BLOCKED"),
            "critical_advisories":sum(1 for x in rows if str(x.get("risk_state") or "").upper()=="CRITICAL"),
        },
        "recommendation_recalculation_performed":False,
        "priority_mutation_performed":False,
        "confidence_mutation_performed":False,
    }
