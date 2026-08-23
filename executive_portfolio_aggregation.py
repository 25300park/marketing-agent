from copy import deepcopy
AGGREGATION_VERSION = "EXECUTIVE_PORTFOLIO_AGGREGATION/v1"

def aggregate_portfolio(items):
    rows = deepcopy(items or [])
    rows.sort(key=lambda x:(str(x.get("priority","")),str(x.get("item_id",""))))
    return {
        "items": rows,
        "summary": {
            "total_items": len(rows),
            "critical_items": sum(1 for x in rows if x.get("priority")=="CRITICAL"),
            "high_risk_items": sum(1 for x in rows if x.get("risk_level") in ("HIGH","CRITICAL")),
        },
    }
