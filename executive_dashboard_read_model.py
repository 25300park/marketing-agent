from copy import deepcopy
def build_executive_dashboard_read_model(aggregated):
    d=deepcopy(aggregated or {})
    company=(d.get("company_health") or {}).get("health","UNKNOWN")
    marketing=(d.get("marketing_health") or {}).get("health","UNKNOWN")
    return {
        "summary":{
            "company_health":company,
            "marketing_health":marketing,
            "critical_alerts":sum(1 for x in d.get("alerts",[]) if str(x.get("severity") or "").upper()=="CRITICAL"),
            "pending_decisions":len(d.get("decisions",[])),
        },
        "company_health":deepcopy(d.get("company_health",{})),
        "marketing_health":deepcopy(d.get("marketing_health",{})),
        "campaign_health":deepcopy(d.get("campaign_health",{})),
        "lead_quality":deepcopy(d.get("lead_quality",{})),
        "financial_efficiency":deepcopy(d.get("financial_efficiency",{})),
        "alerts":deepcopy(d.get("alerts",[])),
        "decisions":deepcopy(d.get("decisions",[])),
        "advisories":deepcopy(d.get("advisories",[])),
        "outcomes":deepcopy(d.get("outcomes",[])),
        "corrective":deepcopy(d.get("corrective",[])),
        "governance":deepcopy(d.get("governance",{})),
        "evidence_freshness":deepcopy(d.get("evidence_freshness",{})),
        "mode":"READ_ONLY",
        "business_state_mutation":False,
        "execution_authority":"NONE",
    }
